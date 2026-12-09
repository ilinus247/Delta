"""Read-only Project Delta ledger and tournament audit. Output excludes seeds and code."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sqlite3
import time

from delta.experiment import read
from delta.pricing import PRICES

UNIT = 1_000_000_000


def ledger(path):
    connection = sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    connection.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in connection.execute("SELECT * FROM requests")]
    finally:
        connection.close()


def statuses(path,generation):
    stage = path/"matches"/f"g{generation:02}"
    result = read(path/"status.json",{})
    files = list(stage.glob("*/result.json"))
    agents = {}
    rows = ledger(path/"budget.sqlite")
    for actor in sorted(path.glob("agent-*")):
        folder = actor/f"g{generation:02}"
        records = [r for r in rows if r["agent"]==actor.name and r["generation"]==generation]
        status = read(folder/"status.json",{})
        agents[actor.name] = dict(status=status.get("status","pending"),tool=status.get("tool"),
            elapsed=max(0,status["updated"]-status["started"]) if "started" in status else None,
            settled=sum(r["cost"] for r in records if r["state"]=="settled")/UNIT,
            held=sum(r["cost"] for r in records if r["state"]!="settled")/UNIT,
            requests=len(records),telemetry=read(folder/"telemetry.json",{}),
            resources=read(folder/"resources.json",{}),submitted=(folder/"submission.json").exists())
    return dict(time=time.time(),status=result.get("status"),next_generation=result.get("generation"),
                agents=agents,completed_matches=len(files),scheduled_matches=len(read(stage/"plan.json",[])),
                settled=sum(r["cost"] for r in rows if r["state"]=="settled")/UNIT,
                booked=sum(r["cost"] for r in rows)/UNIT)


def verify(path,generation,research_cap,*,allow_later=False):
    stage = path/"matches"/f"g{generation:02}"
    meta = read(path/"config.json")["config"]
    rows = ledger(path/"budget.sqlite")
    approved = [r for r in rows if r["generation"]==generation]
    if not allow_later and any(r["generation"]>generation for r in rows):
        raise ValueError("API ledger contains requests beyond the audited generation")
    if sum(r["cost"] for r in approved)>round(research_cap*UNIT):
        raise ValueError("Booked generation cost exceeds authorized cap")
    freeze = path/f"freeze-{generation:02}"
    hashes = read(freeze/"manifest.json")
    plan = read(stage/"plan.json")
    stats = read(stage/"report.json")
    if not hashes or not plan or not stats or stats["matches"]!=len(plan):
        raise ValueError("Missing verified submissions or incomplete report")
    by_scenario = defaultdict(list)
    for job in plan:
        folder = stage/job["id"]
        outcome = read(folder/"result.json")
        turns = job["rules"]["turns"]
        actual = sorted(outcome["rows"],key=lambda r:r["seat"])
        if outcome["seed"]!=job["seed"] or [r["name"] for r in actual]!=job["roster"]:
            raise ValueError("Recorded match identity differs from the plan")
        with (folder/"trajectory.jsonl").open() as trace:
            frame_count = 0
            for line in trace:
                if json.loads(line)["turn"]!=frame_count:
                    raise ValueError("Match trajectory has a missing or reordered frame")
                frame_count += 1
            if frame_count!=turns+1:
                raise ValueError("Match trajectory is incomplete")
        if any((folder/f"seat-{seat}.jsonl.gz").stat().st_size==0 for seat in range(len(actual))):
            raise ValueError("Missing observation history")
        by_scenario[job["seed"]].append(job["roster"])
    for rosters in by_scenario.values():
        for name in hashes:
            seats = [roster.index(name) for roster in rosters]
            if len(seats)!=meta["rotations"] or len(set(seats))!=len(seats):
                raise ValueError("Repeated starting seat within a scenario")
    instruction_hashes = set()
    for agent,manifest in hashes.items():
        if hashlib.sha256((freeze/f"{agent}.tar").read_bytes()).hexdigest()!=manifest["hash"]:
            raise ValueError("Submission hash differs from the freeze manifest")
        actor = path/agent/f"g{generation:02}"
        instruction_hashes.add(hashlib.sha256((actor/"instructions.json").read_bytes()).hexdigest())
        charged = [r for r in approved if r["agent"]==agent]
        if sum(r["cost"] for r in charged)>round(meta["agent_budget"]*UNIT):
            raise ValueError("Seat exceeded its spending cap")
        for row in charged:
            index=int(row["key"].rsplit(":",1)[1])
            request=read(actor/f"request-{index:06}.json")
            recorded=read(actor/f"response-{index:06}.json")
            if request["model"]!=meta["model"] or request["reasoning"]["effort"]!=meta["reasoning"]:
                raise ValueError("Model configuration diverged between researchers")
            if row["state"]=="settled":
                body = recorded["body"]
                provider_model = body.get("model","")
                if provider_model!=meta["model"] and not provider_model.startswith(meta["model"]+"-"):
                    raise ValueError("Provider reported an unexpected model")
                usage = body["usage"]
                amount,i,o=PRICES[meta["model"]].charge(usage,meta["cache"])
                if (amount,i,o)!=(row["cost"],row["input"],row["output"]):
                    raise ValueError("Usage does not reconcile to the ledger")
    if len(instruction_hashes)!=1:
        raise ValueError("Researcher instructions or tools differ")
    smoke = path.parent/"smoke-tests"/"first-api-smoke"
    if generation==1 and (smoke/"budget.sqlite").exists():
        smoke_records = ledger(smoke/"budget.sqlite")
        if (not read(smoke/"result.json",{}).get("passed")
                or sum(r["cost"] for r in smoke_records)>250_000_000):
            raise ValueError("Smoke acceptance or its separate cap failed verification")
    return {"audited_generation":generation,"matches":len(plan),"independent_scenarios":len(by_scenario),
            "submissions":len(hashes),"api_requests":len(approved)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--generation",type=int,default=1)
    parser.add_argument("--watch",type=float)
    parser.add_argument("--signal-log",type=Path)
    parser.add_argument("--verify",action="store_true")
    parser.add_argument("--research-cap",type=float,default=8)
    args=parser.parse_args()
    path=args.archive.resolve()
    while True:
        view=statuses(path,args.generation)
        line=json.dumps(view,separators=(",",":"))
        if args.signal_log:
            with args.signal_log.open("a") as output:
                output.write(line+"\n")
        print(line,flush=True)
        if not args.watch or view["status"] in ("complete","awaiting authorization","stopped","failed"):
            break
        time.sleep(max(1,args.watch))
    if args.verify:
        print(json.dumps(verify(path,args.generation,args.research_cap)),flush=True)


if __name__=="__main__":
    main()
