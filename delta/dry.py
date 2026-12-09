"""Run the short, fully isolated four-researcher integration fixture."""
import argparse
import fcntl
import os
from pathlib import Path

from .experiment import Config, Experiment, default_data
from .frontier import Rules
from .sandbox import Limits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=default_data())
    args = parser.parse_args()
    os.umask(0o077)
    args.data.mkdir(parents=True,exist_ok=True)
    with (args.data/".controller").open("a") as lease:
        fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        config = Config(game=Rules(size=16,turns=40,clusters=22),limits=Limits(),generations=2,
                        feedback_seeds=1,final_seeds=1,rotations=1,match_parallel=1,research_seconds=180)
        experiment = Experiment.create(args.data.resolve(),config,True,False)
        print(f"Dry experiment {experiment.path.name}",flush=True)
        experiment.run()
        print(experiment.path,flush=True)


if __name__=="__main__":
    main()
