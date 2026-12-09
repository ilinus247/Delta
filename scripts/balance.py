"""Run a repeatable mixed-roster balance matrix without storing full replays."""
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from delta.frontier import Rules
from delta.tournament import run_match, schedule, report

ROSTERS = (
    ("passive","random","adaptive","expansion"),
    ("greedy","conservative","adaptive","expansion"),
    ("biomass","ore","crystals","diversified"),
    ("adaptive","ore","diversified","expansion"),
)

def play(job):
    _,rules,seed,roster = job
    return run_match(rules,seed,roster)

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        output = []
        for roster in ROSTERS:
            rows = list(pool.map(play,schedule(Rules(),range(8700,8708),roster,4)))
            output.append({"roster":roster,"analysis":report(rows),
                           "seat_mean":[sum(row["net_worth"] for m in rows for row in m["rows"]
                                            if row["seat"]==i)/len(rows) for i in range(4)]})
    print(json.dumps(output,indent=2))
