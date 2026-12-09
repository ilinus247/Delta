"""Trusted experiment lifecycle and pluggable environment boundary."""
from __future__ import annotations
import gzip
import sys
import hashlib
import json
import os
import re
import secrets
import shutil
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Protocol

from .baselines import NAMES, Reference
from .budget import Ledger, PRICES
from .frontier import Frontier, Rules, VERSION
from .research import MockResearch, OpenAIResearch, ROLE, Session
from .credentials import api_key
from .sandbox import ContainerStrategy, Limits, ResearchBox, preflight
from .tournament import report, run_match, save, schedule, json_line

EXPERIMENT_ID = re.compile(r"[a-f0-9]{16}")
MATCH_ID = re.compile(r"(g[0-9]{2}|final|comparison-[a-f0-9]{8})/s[0-9]{3}-r[0-3]")
AGENT_ID = re.compile(r"agent-[1-4]")


def default_data():
    if sys.platform=="darwin":
        return Path.home()/"Library"/"Application Support"/"Project Delta"
    return Path(os.environ.get("XDG_STATE_HOME",Path.home()/".local"/"state"))/"project-delta"


def read(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


@dataclass(frozen=True)
class Config:
    game: Rules = field(default_factory=Rules)
    limits: Limits = field(default_factory=Limits)
    generations: int = 3
    feedback_seeds: int = 12
    final_seeds: int = 32
    rotations: int = 4
    final: bool = True
    share_source: bool = False
    agent_budget: float = 2
    global_budget: float = 24
    model: str = "gpt-6-luna"
    reasoning: str = "high"
    request_timeout: int = 90
    output_tokens: int = 8000
    context_bytes: int = 240000
    cache: bool = True
    max_requests: int = 0
    research_seconds: int = 14400
    research_parallel: int = 4
    match_parallel: int = 2

    def __post_init__(self):
        for name,(low,high) in {
            "generations":(1,30),"feedback_seeds":(1,300),"final_seeds":(1,300),
            "rotations":(1,self.game.players),"request_timeout":(5,600),"output_tokens":(128,128000),"context_bytes":(16000,600000),
            "max_requests":(0,10000),"research_seconds":(5,86400),"research_parallel":(1,4),
            "match_parallel":(1,8),
        }.items():
            v = getattr(self,name)
            if type(v) is not int or not low<=v<=high:
                raise ValueError(f"Invalid experiment parameter {name}")
        for name in ("agent_budget","global_budget"):
            v = getattr(self,name)
            if type(v) not in (int,float) or not 0<v<=10000:
                raise ValueError(f"Invalid experiment parameter {name}")
        if (self.model not in PRICES or self.reasoning not in ("none","low","medium","high","xhigh","max")
                or type(self.cache) is not bool or type(self.final) is not bool or type(self.share_source) is not bool):
            raise ValueError("Invalid model, reasoning, final or source-sharing setting")

    @classmethod
    def parse(cls,data):
        data = dict(data)
        game = Rules(**data.pop("game",{}))
        limits = Limits(**data.pop("limits",{}))
        data.setdefault("rotations",game.players)
        return cls(game=game,limits=limits,**data)


class Environment(Protocol):
    version: str
    instructions: str

    def validate(self, artifact, config, images): ...
    def tournament(self, rules, seeds, roster, rotations): ...
    def evaluate(self, rules, seed, roster, players, destination, checkpoint): ...
    def summarize(self, matches): ...


class FrontierEnvironment:
    version = VERSION
    instructions = ROLE

    @staticmethod
    def validate(artifact,config,images):
        game = Frontier(replace(config.game,turns=12),211)
        with ContainerStrategy(images["strategy"],config.limits,artifact) as player:
            player.initialize(dict(asdict(game.rules),version=VERSION,strategy_seed=17),game.observation(0))
            for _ in range(12):
                before = game.orgs[0].stats["invalid_actions"]
                game.step({0:player.act(game.observation(0))})
                if game.orgs[0].stats["invalid_actions"]>before:
                    raise ValueError("Validation rejected an illegal or malformed development action")

    tournament = staticmethod(schedule)

    @staticmethod
    def evaluate(rules,seed,roster,players,destination,checkpoint):
        return run_match(rules,seed,roster,players,destination,checkpoint=checkpoint)

    summarize = staticmethod(report)


def next_generation(path,config):
    return next((g for g in range(1,config.generations+1)
                 if not (path/f"generation-{g:02}.json").exists()),config.generations+1)


class Stopped(RuntimeError):
    pass


class Experiment:
    def __init__(self,path,config,mock,images,environment=None,authorized_generation=None):
        self.path,self.config,self.mock,self.images = path,config,mock,images
        self.environment = environment or FrontierEnvironment()
        self.stopped = threading.Event()
        self.unpaused = threading.Event()
        self.unpaused.set()
        self.names = [f"agent-{i+1}" for i in range(config.game.players)]
        self.authorized_generation = authorized_generation
        self.ledger = Ledger(path/"budget.sqlite",config.global_budget,config.agent_budget,config.max_requests,authorized_generation,config.game.players)

    @classmethod
    def create(cls,root,config,mock,authorized):
        if not mock and (authorized!=1 or not api_key()):
            raise ValueError("Paid research requires explicit authorization and OPENAI_API_KEY")
        images = preflight()
        identifier = uuid.uuid4().hex[:16]
        path = root/identifier
        path.mkdir(mode=0o700,parents=True)
        exp = cls(path,config,mock,images,authorized_generation=None if mock else 1)
        from .sandbox import docker
        for kind,image in images.items():
            metadata = docker(["run","--rm","--pull=never","--network","none","--read-only",
                               "--entrypoint","cat",image,"/opt/dependencies.txt"],capture_output=True,text=True)
            (path/f"{kind}-dependencies.txt").write_text(metadata.stdout)
        used = set()
        def bank(count):
            out = []
            while len(out)<count:
                seed = (1<<63)|secrets.randbits(63)
                if seed not in used:
                    out.append(seed)
                    used.add(seed)
            return out
        save(path/"private-seeds.json",dict(feedback=[bank(config.feedback_seeds) for _ in range(config.generations)],
                                           final=bank(config.final_seeds)))
        exp.state("ready")
        save(path/"config.json",dict(config=asdict(config),mode="mock" if mock else "paid",
                                    environment=exp.environment.version,images=images,created=time.time(),
                                    generation_gate=not mock))
        return exp

    @classmethod
    def restore(cls,path,authorized):
        meta = read(path/"config.json")
        if not meta:
            raise ValueError("Experiment not found")
        config = Config.parse(meta["config"])
        target = next_generation(path,config)
        if meta["mode"]=="paid" and target<=config.generations and (authorized!=target or not api_key()):
            raise ValueError(f"Resuming paid research requires explicit authorization for generation {target} and credentials")
        if meta["environment"]!=VERSION:
            raise ValueError("Use the archived environment version for this experiment")
        images = preflight(meta["images"])
        return cls(path,config,meta["mode"]=="mock",images,authorized_generation=authorized if meta["mode"]=="paid" else None)

    def checkpoint(self):
        while not self.unpaused.wait(.2):
            if self.stopped.is_set():
                raise Stopped("Stopped at checkpoint")
        if self.stopped.is_set():
            raise Stopped("Stopped at checkpoint")

    def state(self,status,**details):
        save(self.path/"status.json",dict(status=status,time=time.time(),**details))

    def directory(self,label,generation):
        return self.path/label/f"g{generation:02}"

    def feedback(self,label,generation,identifier,turn):
        if generation<=1 or type(turn) is not int or turn<0 or not isinstance(identifier,str):
            raise ValueError("Feedback requires a prior feedback match and nonnegative turn")
        if not MATCH_ID.fullmatch(identifier) or not identifier.startswith(f"g{generation-1:02}/"):
            raise ValueError("Only the preceding feedback tournament is available")
        match = self.path/"matches"/identifier
        result = read(match/"result.json")
        if result is None:
            raise ValueError("Feedback match unavailable")
        seat = next(r["seat"] for r in result["rows"] if r["name"]==label)
        with gzip.open(match/f"seat-{seat}.jsonl.gz","rt") as src:
            for i,line in enumerate(src):
                if i==turn:
                    return json.loads(line)
        raise ValueError("Turn is outside this match")

    def research(self,label,generation,model):
        self.checkpoint()
        directory = self.directory(label,generation)
        directory.mkdir(parents=True,exist_ok=True)
        if read(directory/"done.json"):
            return
        budget = read(directory/"wall.json")
        if not budget:
            budget = {"deadline":time.time()+self.config.research_seconds}
            save(directory/"wall.json",budget)
        workspace = directory.parent/"workspace.tar"
        with ResearchBox(self.images["research"],self.config.limits,workspace) as box:
            feedback = read(directory.parent/f"feedback-{generation-1:02}.json",{})
            if feedback and not (directory/"feedback-delivered.json").exists():
                box.put_trusted("feedback.json",json_line(feedback).encode())
                save(directory/"feedback-delivered.json",{"time":time.time()})
            shared = directory.parent/f"shared-{generation-1:02}.tar"
            if self.config.share_source and shared.exists() and not (directory/"shared-delivered.json").exists():
                box.put_trusted("shared-submissions.tar",shared.read_bytes())
                save(directory/"shared-delivered.json",{"time":time.time()})
            session = Session(directory,label,generation,box,model,self.ledger,self.environment,
                              lambda code:self.environment.validate(code,self.config,self.images),
                              self.checkpoint,budget["deadline"],
                              lambda match,turn:self.feedback(label,generation,match,turn),
                              self.environment.instructions+"\nExperiment game rules and resource settings: "
                              +json_line(dict(rules=asdict(self.config.game),limits=asdict(self.config.limits),
                                              api_budget=self.config.agent_budget,wall_seconds=self.config.research_seconds)))
            session.run()
        if workspace.exists():
            shutil.copyfile(workspace,directory/"workspace.tar")
        save(directory/"done.json",{"time":time.time()})

    def freeze(self,generation):
        destination = self.path/f"freeze-{generation:02}"
        destination.mkdir(exist_ok=True)
        manifest = read(destination/"manifest.json")
        if not manifest:
            manifest = {}
            for label in self.names:
                for old in range(generation,0,-1):
                    directory = self.directory(label,old)
                    entry = read(directory/"submission.json")
                    if entry:
                        source = directory/entry["file"]
                        target = destination/f"{label}.tar"
                        if hashlib.sha256(source.read_bytes()).hexdigest()!=entry["hash"]:
                            raise RuntimeError(f"Submission hash mismatch for {label}")
                        shutil.copyfile(source,target)
                        manifest[label] = dict(hash=entry["hash"],generation=old)
                        break
                else:
                    raise RuntimeError(f"{label} has no validated submission")
            save(destination/"manifest.json",manifest)
        for label,entry in manifest.items():
            if hashlib.sha256((destination/f"{label}.tar").read_bytes()).hexdigest()!=entry["hash"]:
                raise RuntimeError(f"Frozen submission hash mismatch for {label}")
        return {label:destination/f"{label}.tar" for label in manifest}

    def tournament(self,phase,seeds,roster,artifacts):
        root = self.path/"matches"/phase
        root.mkdir(parents=True,exist_ok=True)
        jobs = list(self.environment.tournament(self.config.game,seeds,roster,self.config.rotations))
        plan = [dict(id=name,seed=seed,roster=members,rules=asdict(rules)) for name,rules,seed,members in jobs]
        existing = read(root/"plan.json")
        if existing and existing!=plan:
            raise RuntimeError("Tournament plan mismatch")
        save(root/"plan.json",plan)

        def factory(label):
            if label in artifacts:
                return ContainerStrategy(self.images["strategy"],self.config.limits,artifacts[label])
            return Reference(label)

        def play(job):
            name,rules,seed,members = job
            match = root/name
            self.checkpoint()
            result = read(match/"result.json")
            if result is not None:
                return result
            return self.environment.evaluate(rules,seed,members,factory,match,self.checkpoint)

        with ThreadPoolExecutor(max_workers=self.config.match_parallel) as pool:
            matches = list(pool.map(play,jobs))
        summary = self.environment.summarize(matches)
        summary["scheduled"] = len(jobs)
        save(root/"report.json",summary)
        return list(zip(jobs,matches)),summary

    def give_feedback(self,generation,matches,summary,artifacts):
        for label in self.names:
            rows = []
            for (match,_,_,_),outcome in matches:
                row = next(r for r in outcome["rows"] if r["name"]==label)
                row = {k:v for k,v in row.items() if k!="post_regime_cash_change"}
                rows.append(dict(match=f"g{generation:02}/{match}",family=outcome["family"],
                                 own=row,ranks={r["name"]:r["rank"] for r in outcome["rows"]}))
            dest = self.directory(label,generation).parent
            save(dest/f"feedback-{generation:02}.json",dict(matches=rows,aggregate=[
                {k:v for k,v in r.items() if k in ("name","mean","rank","first","lower_tail")}
                for r in summary["ranking"]]))
            if self.config.share_source:
                shared = dest/f"shared-{generation:02}.tar"
                import tarfile
                with tarfile.open(shared,"w") as archive:
                    for peer,artifact in artifacts.items():
                        if peer!=label:
                            archive.add(artifact,arcname=f"{peer}.tar")
                # Shared artifacts are delivered separately from the fitness data.

    def run(self):
        try:
            c = self.config
            bank = read(self.path/"private-seeds.json")
            if not bank:
                raise RuntimeError("Private seed bank is missing")
            model = None
            for generation in range(1,c.generations+1):
                self.checkpoint()
                marker = self.path/f"generation-{generation:02}.json"
                if marker.exists():
                    continue
                if not self.mock and self.authorized_generation!=generation:
                    self.state("awaiting authorization",generation=generation)
                    return
                if model is None:
                    model = MockResearch() if self.mock else OpenAIResearch(c)
                self.state("research",generation=generation)
                with ThreadPoolExecutor(max_workers=c.research_parallel) as pool:
                    list(pool.map(lambda label:self.research(label,generation,model),self.names))
                artifacts = self.freeze(generation)
                self.state("feedback",generation=generation)
                matches,summary = self.tournament(f"g{generation:02}",bank["feedback"][generation-1],self.names,artifacts)
                self.give_feedback(generation,matches,summary,artifacts)
                save(marker,{"completed":time.time()})
            if c.final and not (self.path/"final.json").exists():
                self.checkpoint()
                artifacts = self.freeze(c.generations)
                self.state("final",generation=c.generations)
                _,summary = self.tournament("final",bank["final"],self.names,artifacts)
                save(self.path/"final.json",summary)
            self.state("complete",generation=c.generations)
        except Stopped:
            self.state("stopped")
        except Exception as exc:
            self.state("failed",error=f"{type(exc).__name__}: {str(exc)[:500]}")
            raise
