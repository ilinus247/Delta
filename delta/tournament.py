"""Match runner, replay artifacts, scenario counterbalancing, and statistics."""
from __future__ import annotations
import gzip
import json
import os
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from contextlib import ExitStack
from dataclasses import asdict, replace
from itertools import combinations

from .frontier import Frontier, Rules, VERSION, stream
from .baselines import Reference

FAMILIES = ("mixed","rugged","volatile","scarce")


def json_line(value):
    return json.dumps(value,separators=(",",":"),allow_nan=False)


def save(path, obj):
    path = Path(path)
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json_line(obj)+"\n", encoding="utf-8")
    os.replace(tmp,path)


def run_match(rules, seed, roster, factory=None, destination=None, spectator=None, checkpoint=None):
    factory = factory or (lambda name: Reference(name))
    game = Frontier(rules,seed)
    stats = [{"errors":0,"calls":0,"seconds":0.} for _ in roster]
    transitions, shift_changes = [], [[] for _ in roster]
    with ExitStack() as stack:
        frames, trajectory, histories = None, None, []
        if destination:
            destination = Path(destination)
            destination.mkdir(parents=True,exist_ok=True)
            frames = stack.enter_context((destination/"frames.jsonl").open("w",buffering=1,encoding="utf-8"))
            trajectory = stack.enter_context((destination/"trajectory.jsonl").open("w",buffering=1,encoding="utf-8"))
            for i in range(len(roster)):
                file = gzip.open(destination/f"seat-{i}.jsonl.gz","wt",encoding="utf-8",compresslevel=1)
                histories.append(stack.enter_context(file))
            save(destination/"match.json",dict(seed=seed,rules=asdict(rules),version=VERSION,roster=roster))
        def frame(initial=False):
            if frames or spectator:
                state = game.snapshot(initial)
                if frames:
                    frames.write(json_line(state)+"\n")
                    trajectory.write(json_line(dict(turn=state["turn"],
                        worth=[round(x["net_worth"],2) for x in state["scores"]],
                        cash=[round(x["cash"],2) for x in state["scores"]],
                        inventory=[round(x["inventory"],2) for x in state["scores"]],
                        fleet=[sum(w["org"]==i for w in state["workers"]) for i in range(len(roster))],
                        revenue=[round(x["stats"].get("revenue",0),2) for x in state["organizations"]],
                        cost=[round(sum(x["stats"].get(k,0) for k in ("operating_cost","movement_cost","repairs")),2)
                              for x in state["organizations"]],
                        events=[dict(kind=e["kind"],turn=state["turn"]) for e in state["events"]
                                if e["kind"] in ("shock","regime","suspended","built","contested","recovered")]))+"\n")
                if spectator:
                    spectator(state)
        frame(True)
        players = []
        for i,label in enumerate(roster):
            try:
                player = factory(label)
                if hasattr(player,"__enter__"):
                    player = stack.enter_context(player)
                player.initialize(dict(asdict(rules),version=VERSION,
                                       strategy_seed=stream(seed,f"policy:{label}").getrandbits(32)),
                                  game.observation(i))
                players.append(player)
            except (RuntimeError, ValueError, OSError, TimeoutError) as error:
                stats[i]["errors"] += 1
                stats[i]["last_error"] = str(error)[:250]
                players.append(None)
        for turn in range(rules.turns):
            if checkpoint:
                checkpoint()
            observations = [game.observation(i) for i in range(len(roster))]
            actions = {}
            for i,player in enumerate(players):
                if player is not None and stats[i]["errors"]<3:
                    start = perf_counter()
                    try:
                        result = player.act(observations[i])
                        if not isinstance(result,dict):
                            raise ValueError("Action packet must be an object")
                        actions[i] = result
                    except (RuntimeError, ValueError, OSError, TimeoutError) as error:
                        stats[i]["errors"] += 1
                        stats[i]["last_error"] = str(error)[:250]
                    finally:
                        stats[i]["calls"] += 1
                        stats[i]["seconds"] += perf_counter()-start
            game.step(actions)
            for when,before in transitions[:]:
                if turn-when>=10:
                    for i,o in enumerate(game.orgs):
                        shift_changes[i].append(o.cash-before[i])
                    transitions.remove((when,before))
            if any(e["kind"]=="regime" for e in game.events):
                transitions.append((turn,[o.cash for o in game.orgs]))
            if histories:
                for i,history in enumerate(histories):
                    history.write(json_line(dict(observation=observations[i],action=actions.get(i,{}),
                                                 events=[e for e in game.events if e["org"]==i and e["kind"]!="trade"]))+"\n")
            frame()
        scores = game.scores()
        results = []
        for i,label in enumerate(roster):
            worth = scores[i]["net_worth"]
            peers = [s["net_worth"] for s in scores]
            rank = 1+sum(v>worth for v in peers)+(sum(v==worth for v in peers)-1)/2
            changes = shift_changes[i]
            results.append(dict(name=label,seat=i,rank=rank,first=worth==max(peers),**scores[i],
                                metrics=dict(game.orgs[i].stats), suspended=game.orgs[i].suspended,
                                execution=stats[i],post_regime_cash_change=mean(changes) if changes else None))
        result = dict(seed=seed,family=rules.scenario,rows=results)
        if destination:
            save(destination/"result.json",result)
        return result


def schedule(rules, seeds, roster, rotations):
    if len(roster)!=rules.players or len(set(roster))!=len(roster) or not 1<=rotations<=rules.players:
        raise ValueError("Invalid roster or rotations")
    for i,seed in enumerate(seeds):
        family = replace(rules,scenario=FAMILIES[i%len(FAMILIES)])
        base = list(roster)
        stream(seed,"roster").shuffle(base)
        for j in range(rotations):
            yield f"s{i:03}-r{j}",family,seed,base[j:]+base[:j]


def interval(values, key):
    if len(values)<2:
        return None
    rng = stream(719,key)
    estimates = sorted(mean(rng.choices(values,k=len(values))) for _ in range(1200))
    return [estimates[30],estimates[1169]]


def report(matches):
    grouped = {}
    for match in matches:
        grouped.setdefault(match["seed"],[]).append(match)
    names = sorted({r["name"] for m in matches for r in m["rows"]})
    summary = []
    for name in names:
        rows = [r for m in matches for r in m["rows"] if r["name"]==name]
        worth = sorted(r["net_worth"] for r in rows)
        means = [mean(values) for ms in grouped.values()
                 if (values := [r["net_worth"] for m in ms for r in m["rows"] if r["name"]==name])]
        families = {f:mean(vals) for f in FAMILIES if
                    (vals := [r["net_worth"] for m in matches if m["family"]==f
                              for r in m["rows"] if r["name"]==name])}
        metric_keys = sorted({k for r in rows for k in r["metrics"]})
        summary.append(dict(name=name, mean=mean(means), median=median(worth),
                            rank=mean(r["rank"] for r in rows), first=mean(r["first"] for r in rows),
                            lower_tail=worth[int((len(worth)-1)*.1)], worst=worth[0],
                            suspended=mean(r["suspended"] for r in rows), confidence=interval(means,name),
                            families=families, metrics={k:mean(r["metrics"].get(k,0) for r in rows) for k in metric_keys},
                            extraction_per_worker_turn=sum(
                                sum(v for k,v in r["metrics"].items() if k.startswith("extracted_"))
                                for r in rows)/max(1,sum(r["metrics"].get("worker_turns",0) for r in rows)),
                            post_regime_cash_change=mean(shifts) if (shifts := [
                                r["post_regime_cash_change"] for r in rows if r.get("post_regime_cash_change") is not None]) else None,
                            execution_errors=sum(r["execution"]["errors"] for r in rows),
                            decision_seconds=mean(r["execution"]["seconds"] for r in rows)))
    pairs = []
    for a,b in combinations(names,2):
        by_seed = []
        for ms in grouped.values():
            diffs = []
            for m in ms:
                lookup = {r["name"]:r["net_worth"] for r in m["rows"]}
                if a in lookup and b in lookup:
                    diffs.append(lookup[a]-lookup[b])
            if diffs:
                by_seed.append(diffs)
        if by_seed:
            values = [mean(d) for d in by_seed]
            diffs = [d for ds in by_seed for d in ds]
            pairs.append(dict(a=a,b=b,seeds=len(values),difference=mean(values),
                              win=mean(v>0 for v in diffs),tie=mean(v==0 for v in diffs),
                              confidence=interval(values,a+b)))
    return dict(matches=len(matches),seeds=len(grouped),ranking=sorted(summary,key=lambda r:(-r["mean"],r["name"])),pairs=pairs)
