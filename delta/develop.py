"""Public development CLI. Run only in a research sandbox when using untrusted code."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

from .baselines import NAMES, Reference
from .frontier import Rules
from .tournament import run_match


def load(path):
    path = path.resolve()
    sys.path.insert(0,str(path.parent))
    spec = importlib.util.spec_from_file_location("development_candidate",path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Strategy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy",type=Path,default=Path("strategy.py"))
    parser.add_argument("--seed",type=int,default=101)
    parser.add_argument("--turns",type=int,default=500)
    parser.add_argument("--scenario",choices=("mixed","rugged","volatile","scarce"),default="mixed")
    parser.add_argument("--opponents",choices=NAMES,nargs=3,default=["greedy","conservative","expansion"])
    parser.add_argument("--replay",type=Path)
    args = parser.parse_args()
    rules = Rules(turns=args.turns,scenario=args.scenario)
    results = run_match(rules,args.seed,["candidate",*args.opponents],
                        lambda name:load(args.strategy) if name=="candidate" else Reference(name),args.replay)
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
