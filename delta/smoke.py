"""The one-time, separate live API acceptance fixture for the first paid launch."""
import json
import tarfile
import time
from dataclasses import replace

from .budget import Ledger
from .experiment import FrontierEnvironment, read
from .research import OpenAIResearch, Session
from .sandbox import ResearchBox
from .tournament import save

CAP = .25
AUTHORIZATION = "AUTHORIZE SMOKE AND GENERATION 1"
PROMPT = """You are validating a local research harness. This run is separate from the competition.
Use exactly these steps, one tool call per response:
1. Use shell to create smoke/strategy.py. It should define Strategy.initialize(config, observation)
   and Strategy.act(observation), both deterministic, where act returns {}. Also create
   smoke-context.txt with a short unique marker of your choice. Print the marker.
2. In the next response use shell again. Read smoke-context.txt, verify it matches the marker
   previously printed, and run 'python -m delta.develop --strategy smoke/strategy.py --turns 8
   > smoke-development.json'. Print DELTA_SMOKE_VERIFIED if both checks succeed.
3. Call submit with folder smoke to validate locally.
4. Call finish.
Do not run unnecessary calls. You are testing execution, not developing a competitive strategy.
"""


class Smoke:
    def __init__(self, root, config, images):
        self.path = root/"smoke-tests"/"first-api-smoke"
        self.path.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.config = replace(config,model="gpt-6-luna",cache=False,output_tokens=4096,
                              context_bytes=32000,research_seconds=600,max_requests=8,
                              game=replace(config.game,turns=12))
        self.images = images

    def run(self, checkpoint):
        report = self.path/"result.json"
        if (previous := read(report)) and previous.get("passed"):
            return previous
        ledger = Ledger(self.path/"budget.sqlite",CAP,CAP,8,authorized_generation=1)
        session_dir = self.path/"session"
        runtime = FrontierEnvironment()
        session = Session(session_dir,"smoke",1,
                          ResearchBox(self.images["research"],self.config.limits,self.path/"workspace.tar"),
                          OpenAIResearch(self.config),ledger,runtime,
                          lambda artifact:runtime.validate(artifact,self.config,self.images),
                          checkpoint,time.time()+600,lambda *_: {},PROMPT)
        session.run()
        journal = session_dir/"activity.jsonl"
        records = [json.loads(line) for line in journal.read_text().splitlines()] if journal.exists() else []
        shells = [r for r in records if r["name"]=="shell" and r["result"].get("exit")==0]
        verified_artifact = False
        if (workspace := self.path/"workspace.tar").exists():
            try:
                with tarfile.open(workspace,"r:") as archive:
                    marker = archive.extractfile("smoke-context.txt").read(1000).decode().strip()
                    fixture = json.load(archive.extractfile("smoke-development.json"))
                    verified_artifact = (bool(marker) and marker in shells[0]["result"].get("output","")
                                         and len(fixture["rows"])==4 and fixture["rows"][0]["name"]=="candidate")
            except (KeyError,ValueError,IndexError,AttributeError):
                pass
        usage = ledger.status("smoke",1)
        success = (verified_artifact and len(shells)>=2 and any("DELTA_SMOKE_VERIFIED" in r["result"].get("output","")
                   for r in shells[1:]) and (session_dir/"submission.json").exists()
                   and read(session_dir/"status.json",{}).get("status")=="finished"
                   and usage["settled"]>0 and not usage["reserved_or_ambiguous"])
        result = dict(passed=success,time=time.time(),budget=usage,
                      message="Live smoke passed." if success else
                      "Live smoke did not complete all tool, submission and billing checks.")
        save(report,result)
        return result
