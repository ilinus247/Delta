"""Evaluate frozen Project Delta V1 policies without calling a model."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean, median
from threading import Event
import ast
import fcntl
import io
import os
import secrets
import signal
import tarfile
import time

from delta.experiment import Config, Stopped, default_data, read
from delta.frontier import VERSION, stream
from delta.sandbox import ContainerStrategy, preflight
from delta.tournament import FAMILIES, run_match, save

ARCHIVE_ID = "7df540b8ea394d96"
# These probe policy changes rather than comparisons between different developers.
COMPARISONS = (
    ("agent-2", 1, 2, True),
    ("agent-3", 1, 2, True),
    ("agent-3", 2, 3, True),
    ("agent-3", 1, 3, False),
)
FAMILIAR_IMPORTS = {"math", "heapq"}


def digest(content):
    return sha256(content).hexdigest()


def entrypoint(file, expected):
    raw = file.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"Frozen bundle hash mismatch: {file.name}")
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        entry = tar.extractfile("strategy.py").read()
    # The V1 frozen policies were reviewed as standalone. Fail closed if future
    # bundles introduce imports, dynamic loading, or external dependencies.
    for node in ast.walk(ast.parse(entry)):
        if isinstance(node, ast.ImportFrom) and (node.level or node.module not in FAMILIAR_IMPORTS):
            raise ValueError("Strategy imports code outside the reviewed standard library")
        if isinstance(node, ast.Import) and any(n.name not in FAMILIAR_IMPORTS for n in node.names):
            raise ValueError("Strategy imports code outside the reviewed standard library")
        if isinstance(node, ast.Name) and node.id in {
            "open","eval","exec","compile","__import__","globals","locals","getattr","vars","breakpoint",
        }:
            raise ValueError("Standalone strategy check failed")
    return entry


def identify(archive):
    sources, aliases, bundles = {}, {}, {}
    for generation in range(1, 4):
        directory = archive/f"freeze-{generation:02}"
        for name, record in sorted(read(directory/"manifest.json").items()):
            source = entrypoint(directory/f"{name}.tar",record["hash"])
            identifier = digest(source)
            sources[identifier] = source
            key = f"g{generation:02}/{name}"
            aliases[key] = identifier
            bundles[key] = record["hash"]
    return sources, aliases, bundles


def normalized_bundle(source, path):
    if path.exists():
        if entrypoint(path,digest(path.read_bytes())) != source:
            raise ValueError("Archived evaluation entry point differs from its frozen source")
        with tarfile.open(path) as tar:
            if tar.getnames() != ["strategy.py"]:
                raise ValueError("Expected a source-only evaluation bundle")
        return
    temporary = path.with_suffix(".tmp")
    with tarfile.open(temporary,"w") as tar:
        member = tarfile.TarInfo("strategy.py")
        member.size = len(source)
        member.mode = 0o600
        tar.addfile(member,io.BytesIO(source))
    os.replace(temporary,path)


def variant_sets(aliases):
    cases = {}
    for name, before, after, _ in COMPARISONS:
        for generation in (before, after):
            experiment = f"g{generation:02}/{name}"
            slots = {f"agent-{i}":aliases[experiment if f"agent-{i}"==name else f"g03/agent-{i}"]
                     for i in range(1,5)}
            cases[f"{name}-{slots[name][:12]}"] = slots
    return cases


def plan_for(archive, output, seeds_count, *, pilot=False):
    meta = read(archive/"config.json")
    if read(archive/"status.json")["status"] != "complete" or meta["environment"]!=VERSION:
        raise ValueError("A complete run in the original environment is required")
    if output.is_relative_to(archive):
        raise ValueError("Keep new evaluation output outside the historical archive")
    sources, aliases, bundles = identify(archive)
    cases = variant_sets(aliases)
    known = {job["seed"] for phase in ("g01","g02","g03","final")
             for job in read(archive/"matches"/phase/"plan.json")}
    old = read(output/"plan.json")
    spec = dict(version=1, environment=VERSION, images=meta["images"], config=meta["config"],
                aliases=aliases, frozen_bundles=bundles, cases=cases, pilot=pilot,
                seed_count=seeds_count, rotations=4,
                comparisons=[list(v) for v in COMPARISONS],
                analysis=dict(resamples=20_000, seed=86711, primary_familywise_alpha=.05))
    if old:
        if any(old.get(k)!=v for k,v in spec.items()) or len(set(old["seeds"]))!=seeds_count or known.intersection(old["seeds"]):
            raise ValueError("The existing plan differs from the requested experiment")
        plan = old
    else:
        bank = set()
        while len(bank)<seeds_count:
            seed = secrets.randbits(63)
            if seed not in known:
                bank.add(seed)
        plan = dict(spec,seeds=sorted(bank))
        save(output/"plan.json",plan)
    frozen = output/"strategies"
    frozen.mkdir(exist_ok=True)
    for key, source in sources.items():
        normalized_bundle(source,frozen/f"{key}.tar")
    return plan


def match_jobs(plan):
    rules = Config.parse(plan["config"]).game
    if plan["pilot"]:
        rules = replace(rules,turns=12)
    for index, seed in enumerate(plan["seeds"]):
        family = FAMILIES[index%len(FAMILIES)]
        roster = [f"agent-{i}" for i in range(1,5)]
        stream(seed,"delta-v1-independent-layout").shuffle(roster)
        for rotation in range(plan["rotations"]):
            seats = roster[rotation:]+roster[:rotation]
            for variant in sorted(plan["cases"]):
                yield index, rotation, variant, seed, replace(rules,scenario=family), seats


class ObservedStrategy(ContainerStrategy):
    def __init__(self,image,limits,artifact,events,agent):
        super().__init__(image,limits,artifact)
        self.events,self.agent = events,agent

    def initialize(self,config,initial):
        try:
            super().initialize(config,initial)
        except (RuntimeError, ValueError, OSError) as error:
            self.events.append(dict(agent=self.agent,stage="initialize",kind=type(error).__name__,message=str(error)[:250]))
            raise

    def act(self,observation):
        try:
            return super().act(observation)
        except (RuntimeError, ValueError, OSError) as error:
            self.events.append(dict(agent=self.agent,stage="decision",turn=observation["turn"],
                                    kind=type(error).__name__,message=str(error)[:250]))
            raise


def result_path(output,index,rotation,variant):
    return output/"matches"/f"s{index:03}-r{rotation}"/f"{variant}.json"


def evaluate(output,plan,jobs):
    images = preflight(plan["images"])
    limits = Config.parse(plan["config"]).limits
    scheduled = list(match_jobs(plan))
    stopped = Event()
    def checkpoint():
        if stopped.is_set():
            raise Stopped("Stopped at a checkpoint")

    def run(job):
        checkpoint()
        index,rotation,variant,seed,rules,roster = job
        destination = result_path(output,index,rotation,variant)
        if destination.exists():
            return
        dest_folder = destination.parent
        dest_folder.mkdir(parents=True,exist_ok=True)
        events,trajectory = [],[]
        def factory(agent):
            path = output/"strategies"/f'{plan["cases"][variant][agent]}.tar'
            return ObservedStrategy(images["strategy"],limits,path,events,agent)
        def frame(state):
            trajectory.append([round(s["net_worth"],4) for s in state["scores"]])
        started = time.monotonic()
        result = run_match(rules,seed,roster,factory,spectator=frame,checkpoint=checkpoint)
        save(destination,dict(result,scenario=index,rotation=rotation,variant=variant,
                              execution_events=events,trajectory=trajectory,wall_seconds=time.monotonic()-started))

    def stop(*_):
        stopped.set()

    signals = {sig:signal.signal(sig,stop) for sig in (signal.SIGINT,signal.SIGTERM)}
    try:
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for n,_ in enumerate(pool.map(run,scheduled),1):
                if n%8==0 or n==len(scheduled):
                    print(f"{n}/{len(scheduled)} scheduled matches persisted",flush=True)
    except Stopped:
        print("Stopped. Rerun the same command to continue the sealed plan.",flush=True)
        return False
    finally:
        for sig, handler in signals.items():
            signal.signal(sig,handler)
    return True


def interval(values,alpha,analysis):
    rng = Random(analysis["seed"])
    samples = sorted(mean(rng.choices(values,k=len(values))) for _ in range(analysis["resamples"]))
    last = len(samples)-1
    return [samples[round(last*alpha/2)],samples[round(last*(1-alpha/2))]]


def summarize(output,plan):
    results = {}
    cases = Counter()
    failures = Counter()
    for index,rotation,variant,seed,rules,roster in match_jobs(plan):
        records = read(result_path(output,index,rotation,variant))
        if not records:
            raise ValueError("Run the complete sealed study before summarizing")
        if ((records["scenario"],records["rotation"],records["variant"],records["seed"],records["family"])
                != (index,rotation,variant,seed,rules.scenario)
                or [row["name"] for row in records["rows"]]!=roster
                or len(records["trajectory"])!=rules.turns+1):
            raise ValueError("Match result differs from its sealed plan")
        results[index,rotation,variant] = records
        cases[variant]+=1
        for row in records["rows"]:
            failures[row["name"]]+=row["execution"]["errors"]
    comparisons = []
    for name,before,after,primary in plan["comparisons"]:
        keys = [f'{name}-{plan["aliases"][f"g{g:02}/{name}"][:12]}' for g in (before,after)]
        a,b,deltas,rank_changes,negative = [],[],[],[],[0,0]
        for index in range(plan["seed_count"]):
            paired = []
            for rotation in range(plan["rotations"]):
                pair = [next(row for row in results[index,rotation,k]["rows"] if row["name"]==name) for k in keys]
                for i,row in enumerate(pair):
                    negative[i]+=row["net_worth"]<0
                x,y = pair
                assert x["seat"]==y["seat"]
                a.append(x["net_worth"])
                b.append(y["net_worth"])
                paired.append(b[-1]-a[-1])
                rank_changes.append(y["rank"]-x["rank"])
            deltas.append(mean(paired))
        alpha = plan["analysis"]["primary_familywise_alpha"]
        family_alpha = alpha/sum(c[3] for c in plan["comparisons"]) if primary else alpha
        comparisons.append(dict(agent=name,before=before,after=after,primary=primary,
                                mean_before=mean(a),mean_after=mean(b),difference=mean(deltas),
                                median_scenario_difference=median(deltas),mean_rank_change=mean(rank_changes),
                                wins=sum(d>0 for d in deltas),ties=sum(d==0 for d in deltas),
                                negative_matches=negative,confidence=interval(deltas,alpha,plan["analysis"]),
                                simultaneous=interval(deltas,family_alpha,plan["analysis"]),
                                scenario_differences=deltas))
    return dict(scenarios=plan["seed_count"], matches=len(results), rotations=plan["rotations"],
                policy_implementations=len(set(plan["aliases"].values())), treatments=len(cases),
                errors=dict(failures),wall_seconds=sum(r["wall_seconds"] for r in results.values()),
                decision_seconds=sum(row["execution"]["seconds"] for r in results.values() for row in r["rows"]),
                contrasts=comparisons)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=default_data()/ARCHIVE_ID)
    parser.add_argument("--output", type=Path, default=default_data()/f"{ARCHIVE_ID}-v1-closeout")
    parser.add_argument("--jobs",type=int,choices=range(1,5),default=2)
    parser.add_argument("--scenarios",type=int,default=16)
    parser.add_argument("--pilot",action="store_true",help="Run 12-turn integration fixtures in a distinct output directory")
    args = parser.parse_args()
    if args.scenarios<1 or (not args.pilot and (args.scenarios!=16 or args.jobs!=2)):
        parser.error("The registered V1 study uses 16 scenarios and two concurrent matches")
    os.umask(0o077)
    archive,output = args.archive.resolve(),args.output.resolve()
    if output.is_relative_to(archive):
        parser.error("Keep new evaluation output outside the historical archive")
    output.mkdir(parents=True,exist_ok=True)
    with (output/".evaluation.lock").open("a") as lease:
        try:
            fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            parser.exit(1,"Another process owns this evaluation's lock.\n")
        plan = plan_for(archive,output,args.scenarios,pilot=args.pilot)
        if evaluate(output,plan,args.jobs):
            save(output/"summary.json",summarize(output,plan))
            print(f"Complete. Private study artifacts: {output}",flush=True)
        else:
            raise SystemExit(130)


if __name__=="__main__":
    main()
