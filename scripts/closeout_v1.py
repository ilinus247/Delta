"""Regenerate the final analysis and publishable matched comparisons for Delta V1."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import json
from statistics import mean

from audit_generation import ledger, verify
from cross_generation import ARCHIVE_ID, identify, match_jobs, summarize
from generate_generation_report import (
    AGENTS, collect_matches, digest, figures, lines, numbers, study, table,
)
from delta.experiment import default_data, read
from delta.tournament import report

START = "<!-- BEGIN GENERATED RESULTS -->"
END = "<!-- END GENERATED RESULTS -->"


def update(path, text):
    current = path.read_text()
    if current.count(START)!=1 or current.count(END)!=1 or current.index(START)>=current.index(END):
        raise ValueError(f"Invalid generated results markers: {path}")
    a,b = current.index(START),current.index(END)+len(END)
    path.write_text(current[:a]+f"{START}\n\n{text}\n\n{END}"+current[b:])


def final_matches(archive):
    stage = archive/"matches"/"final"
    plan = read(stage/"plan.json")
    official = read(stage/"report.json")
    if read(archive/"status.json")["status"]!="complete" or not official or not plan:
        raise ValueError("The held-out evaluation is incomplete")
    # The final has closed. Only the trusted report process reads the sealed bank.
    bank = read(archive/"private-seeds.json")
    seeds = set(bank["final"])
    if len(seeds)!=32 or seeds.intersection(seed for group in bank["feedback"] for seed in group):
        raise ValueError("Final and feedback seed banks are not independent as scheduled")
    if len(plan)!=128 or {j["seed"] for j in plan}!=seeds or len({j["id"] for j in plan})!=128:
        raise ValueError("Final match plan does not match sealed bank")
    seats = defaultdict(list)
    paths, outcomes = [], []
    for j in plan:
        d = stage/j["id"]
        outcome = read(d/"result.json")
        if (outcome["seed"]!=j["seed"] or outcome["family"]!=j["rules"]["scenario"]
                or [r["name"] for r in outcome["rows"]]!=j["roster"]):
            raise ValueError("A final result diverges from the sealed plan")
        turns = [s["turn"] for s in lines(d/"trajectory.jsonl")]
        if turns!=list(range(j["rules"]["turns"]+1)):
            raise ValueError("Incomplete final trajectory")
        if any((d/f"seat-{i}.jsonl.gz").stat().st_size==0 for i in range(4)):
            raise ValueError("Empty observation history in final")
        seats[j["seed"]].append(j["roster"])
        paths.append(d/"result.json")
        outcomes.append(outcome)
    if any(len(v)!=4 or any(len({m.index(a) for m in v})!=4 for a in AGENTS) for v in seats.values()):
        raise ValueError("Final seat rotations are incomplete")
    if report(outcomes)!={k:v for k,v in official.items() if k!="scheduled"} or official!=read(archive/"final.json"):
        raise ValueError("Final ranking does not reconcile")
    return paths,outcomes,official


def evidence(archive):
    failures = []
    execution_seconds = 0
    for stage in ("g01","g02","g03","final"):
        for file in sorted((archive/"matches"/stage).glob("*/result.json")):
            for r in read(file)["rows"]:
                execution_seconds += r["execution"]["seconds"]
                event = r["execution"]
                if event["errors"]:
                    failures.append([stage,file.parent.name,r["name"],event["errors"],event["calls"],
                                     event.get("last_error"),f'{r["net_worth"]:.0f}'])
    return failures,execution_seconds


def final_report(archive,output):
    paths,outcomes,official = final_matches(archive)
    sources, aliases, bundles = identify(archive)
    rows = ledger(archive/"budget.sqlite")
    for generation in range(1,4):
        verify(archive,generation,8,allow_later=True)
    agents = {}
    for a in AGENTS:
        studies = [study(archive/a/f"g{g:02}",
                         [r for r in rows if r["agent"]==a and r["generation"]==g],
                         [s["agents"][a]["resources"] for s in lines(archive/f"control-monitor-g{g:02}.jsonl")])
                   for g in range(1,4)]
        totals = Counter()
        tools = Counter()
        for s in studies:
            totals.update({k:v for k,v in s.items() if isinstance(v,(int,float))})
            tools.update(s["tool_calls"])
        agents[a] = dict(totals, tool_calls=dict(tools), stop=f'{sum(s["stop"]=="finished" for s in studies)}/3 finished',
                         peak_sample_mib=max(s["peak_sample_mib"] for s in studies))
    by_agent,by_seed,trajectory,events,markets,sales,flags = collect_matches(paths,outcomes)
    smoke_root = archive.parent/"smoke-tests"/"first-api-smoke"
    smoke = read(smoke_root/"session/telemetry.json")
    failures,execution_seconds = evidence(archive)
    manifest = dict(generation=3,scope="held-out final", archive_id=archive.name,
                    environment=read(archive/"config.json")["environment"],
                    images=read(archive/"config.json")["images"],
                    final_plan_sha256=digest(archive/"matches/final/plan.json"),
                    final_report_sha256=digest(archive/"matches/final/report.json"),
                    completion_utc=datetime.fromtimestamp(read(archive/"status.json")["time"],timezone.utc).isoformat(),
                    local_archive_refs=dict(plan="matches/final/plan.json",reports="matches/final/",
                                            frozen="freeze-03/",ledger="budget.sqlite"),
                    submission_source_digests=aliases,frozen_bundle_digests=bundles,
                    independent_scenarios=32,rotations=4,matches=128,
                    smoke={"settled_nano_usd": sum(r["cost"] for r in ledger(smoke_root/"budget.sqlite"))})
    data = (official,by_agent,by_seed,trajectory,agents,events,markets,sales,flags,manifest,smoke)
    figures(data,output/"figures")
    manifest["figure_sha256"] = {p.name:digest(p) for p in sorted((output/"figures").iterdir())}
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    totals = []
    for g in (1,2,3):
        requests = [r for r in rows if r["generation"]==g]
        metrics = [read(archive/a/f"g{g:02}/resources.json",{}) for a in AGENTS]
        totals.append([g,len(requests),f'${sum(r["cost"] for r in requests)/1e9:.9f}',
                       f'{sum(r.get("cpu_usec",0) for r in metrics)/1e6:,.1f}'])
    text = numbers(data)+ "\n\n"+table(["Generation","Calls","USD settled","Recorded research CPU s"],totals)
    text += ("\n\nResearch rows in this final chapter sum each agent’s three sessions. Candidate and result-file counts "
             "sum snapshot counts and can count retained files again. CPU excludes the separate smoke and cannot recover unsampled work. "
             f"Across all four tournaments the evaluator recorded {execution_seconds:,.1f} cumulative seconds of decision-call wall time. Parallel calls and socket overhead make this distinct from CPU or elapsed experiment time.")
    text += "\n\n### Recorded execution failures\n\n"+table(
        ["Stage","Match label","Agent","Errors","Decision calls","Last diagnostic","Net worth"],failures)
    update(output/"REPORT.md",text)


def cross_report(study_dir,output):
    plan = read(study_dir/"plan.json")
    if plan["pilot"] or plan["seed_count"]!=16:
        raise ValueError("A pilot or off-protocol study cannot be published as V1 evidence")
    aggregation = summarize(study_dir,plan)
    if aggregation!=read(study_dir/"summary.json"):
        raise ValueError("Comparison summary does not reconcile with the private records")
    import matplotlib as mpl
    mpl.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter
    plots = output/"figures"
    plots.mkdir(exist_ok=True)
    matplotlib_color = "#0072B2"
    fig, ax = plt.subplots(figsize=(9.0,4.1), layout="constrained")
    comparisons = aggregation["contrasts"]
    names = []
    rows = []
    def bounds(x):
        return " to ".join(f"{n:,.0f}" for n in x)
    for i,c in enumerate(comparisons):
        tier = "primary" if c["primary"] else "exploratory"
        name = f'{c["agent"].replace("agent-","Agent ")} · G{c["before"]} → G{c["after"]}'
        names.append(name)
        lo,hi=c["simultaneous"]
        estimate=c["difference"]
        ax.hlines(i,lo,hi,color="#8897A6",linewidth=3)
        ax.scatter(estimate,i,color=matplotlib_color,zorder=5)
        ax.hlines(i,*c["confidence"],color=matplotlib_color,linewidth=1.8)
        if not c["primary"]:
            evidence = "Exploratory"
        elif lo>0:
            evidence = "Positive"
        elif hi<0:
            evidence = "Negative"
        else:
            evidence = "Inconclusive"
        rows.append([name,tier,f'{estimate:,.0f}',bounds(c["confidence"]),bounds(c["simultaneous"]) if c["primary"] else "—",
                     f'{c["wins"]}/{aggregation["scenarios"]}',f'{c["mean_rank_change"]:+.2f}',
                     " → ".join(map(str,c["negative_matches"])),evidence])
    ax.axvline(0,ls="--",color="#324359")
    ax.set(yticks=range(len(names)),yticklabels=names,
           xlabel="Later minus earlier terminal net worth (credits)",title="Frozen revisions on paired fresh scenarios")
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.invert_yaxis()
    ax.spines[["top","right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x",alpha=.25)
    mpl.rcParams["svg.hashsalt"]="delta-v1-matched"
    for ext in ("png","svg"):
        path=plots/f"matched-effects.{ext}"
        fig.savefig(path,dpi=300,metadata={"Date":None} if ext=="svg" else {"Software":"Project Delta"})
        if ext=="svg":
            path.write_bytes(b"\n".join(line.rstrip() for line in path.read_bytes().splitlines())+b"\n")
    plt.close(fig)
    text = (f'{aggregation["matches"]} matches completed, across {aggregation["scenarios"]} independent fresh scenarios. '
            f'The evaluator recorded {sum(aggregation["errors"].values())} strategy execution errors. '
            f'Cumulative match wall time was {aggregation["wall_seconds"]/3600:.2f} hours and timed strategy decision calls '
            f'accounted for {aggregation["decision_seconds"]/3600:.2f} hours. Concurrent work is summed here.\n\n')
    text += table(["Contrast","Role","Mean difference","95% interval","Adjusted interval","Positive scenarios",
                   "Mean rank change","Negative before → after","Evidence"],rows)
    text += "\n\n![Paired effects](figures/matched-effects.png)\n\nBlue lines are 95% intervals. Gray extensions show the adjusted primary intervals. [SVG](figures/matched-effects.svg)"
    update(output/"REPORT.md",text)
    manifest = dict(matches=aggregation["matches"],independent_scenarios=aggregation["scenarios"],
                    rotations=aggregation["rotations"],plan_sha256=digest(study_dir/"plan.json"),
                    local_references={"plan":"plan.json","results":"matches/","summary":"summary.json","sources":"strategies/"},
                    source_aliases=plan["aliases"],frozen_bundles=plan["frozen_bundles"],
                    study_summary_sha256=digest(study_dir/"summary.json"),
                    figure_sha256={p.name:digest(p) for p in sorted(plots.iterdir())})
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,default=default_data()/ARCHIVE_ID)
    parser.add_argument("--comparison",type=Path)
    args=parser.parse_args()
    if args.comparison:
        cross_report(args.comparison,Path("research/cross-generation"))
    else:
        final_report(args.archive,Path("research/final"))


if __name__=="__main__":
    main()
