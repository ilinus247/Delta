"""Loopback spectator API and trusted experiment controls."""
from __future__ import annotations
import argparse
import fcntl
import hmac
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import tarfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .baselines import NAMES
from .budget import PRICES
from .experiment import AGENT_ID, EXPERIMENT_ID, MATCH_ID, Config, Experiment, Stopped, default_data, next_generation, read
from .tournament import json_line, save
from .smoke import AUTHORIZATION, Smoke
from .credentials import api_key

WEB = Path(__file__).parent/"web"


class Controller:
    def __init__(self, root):
        self.root = root
        root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.lease = (root/".controller").open("a")
        try:
            fcntl.flock(self.lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            self.lease.close()
            raise RuntimeError("This experiment directory already has a controller") from exc
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.thread = self.experiment = None
        self.smoke_state = None
        self.smoke_stop = threading.Event()

    def active(self):
        return self.thread is not None and self.thread.is_alive()

    def path(self,identifier):
        if not isinstance(identifier,str) or not EXPERIMENT_ID.fullmatch(identifier):
            raise ValueError("Invalid experiment")
        path = self.root/identifier
        if not (path/"config.json").exists():
            raise ValueError("Experiment unavailable")
        return path

    def summary(self,path):
        meta = read(path/"config.json")
        state = read(path/"status.json",{})
        current = self.active() and self.experiment is not None and self.experiment.path==path
        if current and not self.experiment.unpaused.is_set():
            state["status"] = "paused"
        elif not current and state.get("status") in ("ready","research","feedback","final"):
            state["status"] = "interrupted"
        if meta["mode"]=="paid" and state.get("status")!="complete":
            generation = next_generation(path,Config.parse(meta["config"]))
            state["next_generation"] = generation
        return dict(id=path.name,**meta,**state)

    def launch(self,body):
        with self.lock:
            if self.active():
                raise Conflict("An experiment is already active")
            phrase = body.get("authorization")
            if body.get("resume"):
                path = self.path(body["resume"])
                if read(path/"status.json",{}).get("status")=="complete":
                    raise ValueError("Experiment has completed")
                match = re.fullmatch(r"AUTHORIZE GENERATION ([1-9][0-9]?)",phrase or "") if isinstance(phrase,str) else None
                exp = Experiment.restore(path,int(match[1]) if match else None)
            elif body.get("mode")=="paid":
                if phrase!=AUTHORIZATION or not api_key():
                    raise ValueError("Paid research requires explicit authorization and a locally configured OpenAI API key")
                if any(read(p/"config.json",{}).get("mode")=="paid"
                       for p in self.root.iterdir() if p.is_dir()):
                    raise Conflict("A paid experiment exists in this archive. Resume it from the experiment controls.")
                config = Config.parse(body.get("config",{}))
                if (config.model!="gpt-6-luna" or config.game.players!=4 or config.generations!=3
                        or config.agent_budget!=2 or config.global_budget!=24 or config.share_source or not config.final):
                    raise ValueError("First paid run requires four Luna researchers, three generations, $2 each, $24 total, private source and final evaluation")
                from .sandbox import preflight
                smoke = Smoke(self.root,config,preflight())
                self.experiment = None
                self.smoke_stop.clear()
                def smoke_checkpoint():
                    if self.smoke_stop.is_set():
                        raise Stopped("Smoke stopped at checkpoint")
                self.smoke_state = {"status":"running","message":"Running isolated live API smoke test"}
                def start_paid():
                    try:
                        result = smoke.run(smoke_checkpoint)
                        smoke_checkpoint()
                        self.smoke_state = dict(status="passed" if result["passed"] else "failed",**result)
                        if result["passed"]:
                            exp = Experiment.create(self.root,config,False,1)
                            self.experiment = exp
                            if self.smoke_stop.is_set():
                                exp.stopped.set()
                            exp.run()
                    except Exception as exc:
                        self.smoke_state = {"status":"failed","message":str(exc)[:300]}
                self.thread = threading.Thread(target=start_paid,daemon=True,name="paid-preflight")
                self.thread.start()
                return {"smoke":True}
            elif body.get("mode")=="mock":
                exp = Experiment.create(self.root,Config.parse(body.get("config",{})),True,False)
            else:
                raise ValueError("Choose a dry or paid execution mode")
            self.experiment = exp
            self.thread = threading.Thread(target=exp.run,daemon=True,name="experiment")
            self.thread.start()
            return {"id":exp.path.name}

    def control(self,action):
        with self.lock:
            if not self.active():
                raise Conflict("No active research experiment")
            if self.experiment is None:
                if action=="stop":
                    self.smoke_stop.set()
                    return {"action":action}
                raise Conflict("Only stop is available during the live smoke test")
            if action=="pause":
                self.experiment.unpaused.clear()
            elif action=="resume":
                self.experiment.unpaused.set()
            elif action=="stop":
                self.experiment.stopped.set()
                self.experiment.unpaused.set()
            else:
                raise ValueError("Unknown control")
            return {"action":action}

    def comparison(self,body):
        with self.lock:
            if self.active():
                raise Conflict("An experiment or comparison is already active")
            path = self.path(body["id"])
            if read(path/"status.json",{}).get("status")!="complete":
                raise ValueError("Comparisons require a completed experiment")
            # Comparisons never issue API requests, even when the archived run was paid.
            from .sandbox import preflight
            meta = read(path/"config.json")
            images = preflight(meta["images"])
            exp = Experiment(path,Config.parse(meta["config"]),True,images)
            slots = body.get("roster")
            if not isinstance(slots,list) or len(slots)!=exp.config.game.players or any(not isinstance(s,str) for s in slots):
                raise ValueError("Supply one reference or generation/agent per seat")
            if len(set(slots))!=len(slots):
                raise ValueError("Comparison entries must be distinct")
            artifacts = {}
            for slot in slots:
                if slot in NAMES:
                    continue
                if not re.fullmatch(r"g[0-9]{2}/agent-[1-4]",slot):
                    raise ValueError("Invalid comparison slot")
                gen,label = slot.split("/")
                frozen = exp.freeze(int(gen[1:]))
                if label not in frozen:
                    raise ValueError("Frozen strategy is unavailable")
                artifacts[slot] = frozen[label]
            count = body.get("seeds",4)
            if type(count) is not int or not 1<=count<=32:
                raise ValueError("Comparison needs 1 to 32 seeds")
            seeds = [(1<<62)|secrets.randbits(62) for _ in range(count)]
            phase = "comparison-"+secrets.token_hex(4)
            def run():
                try:
                    exp.tournament(phase,seeds,slots,artifacts)
                except Exception as exc:
                    from .tournament import save
                    root = exp.path/"matches"/phase
                    root.mkdir(parents=True,exist_ok=True)
                    save(root/"failure.json",{"error":str(exc)[:400]})
            self.experiment = exp
            self.thread = threading.Thread(target=run,daemon=True,name=phase)
            self.thread.start()
            return {"phase":phase}


class Conflict(ValueError):
    pass


def tail(path,count=12):
    from collections import deque
    if path.exists():
        with path.open(encoding="utf-8") as file:
            rows = deque(file,maxlen=count)
        return [json.loads(line) for line in rows if line.endswith("\n")]
    return []


def activity(path,generation):
    config = read(path/"config.json")["config"]
    ledger = Experiment(path,Config.parse(config),True,{}).ledger
    out = []
    for agent in sorted(path.glob("agent-*")):
        folder = agent/f"g{generation:02}"
        submissions = [f.stem for f in sorted(folder.glob("*.tar")) if re.fullmatch(r"[a-f0-9]{64}",f.stem)]
        workspace = agent/"workspace.tar"
        out.append(dict(name=agent.name,status=read(folder/"status.json",{}),
                        limits=config["limits"],compute=read(folder/"resources.json",{}),budget=ledger.status(agent.name,generation),
                        tools=tail(folder/"activity.jsonl"),
                        telemetry=read(folder/"telemetry.json",{}),
                        experiments=tail(folder/"experiments.jsonl"),
                        notes=tail(folder/"notes.jsonl"), approved=read(folder/"submission.json"),
                        versions=submissions,workspace_bytes=workspace.stat().st_size if workspace.exists() else 0,
                        feedback=read(agent/f"feedback-{generation:02}.json",{})))
    return out


def manifests(path):
    matches = path/"matches"
    phases = []
    for phase in sorted(matches.glob("*")):
        plan = read(phase/"plan.json",[])
        phases.append(dict(id=phase.name,report=read(phase/"report.json"),failure=read(phase/"failure.json"),
                           matches=[dict(id=f"{phase.name}/{x['id']}",roster=x["roster"],
                                         complete=(phase/x["id"]/"result.json").exists(),
                                         available=(phase/x["id"]/"frames.jsonl").exists()) for x in plan]))
    return phases


class Frames:
    def __init__(self):
        self.lock = threading.Lock()
        self.indices = {}

    def read(self,path,turn):
        with self.lock, path.open("rb") as file:
            meta = os.fstat(file.fileno())
            identity = (meta.st_ino,meta.st_dev)
            old,offsets,end = self.indices.get(path,(None,[],0))
            if old!=identity or meta.st_size<end:
                offsets,end = [],0
            file.seek(end)
            for line in file:
                if not line.endswith(b"\n"):
                    break
                offsets.append(end)
                end += len(line)
            if len(self.indices)>=24 and path not in self.indices:
                self.indices.pop(next(iter(self.indices)))
            self.indices[path] = identity,offsets,end
            if not offsets:
                return {"latest":-1}
            index = min(max(0,turn if turn>=0 else len(offsets)-1),len(offsets)-1)
            file.seek(offsets[index])
            state = json.loads(file.readline())
            file.seek(0)
            initial = json.loads(file.readline())
            return dict(latest=len(offsets)-1,frame=state,terrain=initial["terrain"])


def handler(controller):
    frames = Frames()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):
            pass

        def send(self,status,body,content_type="application/json; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type",content_type)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def json(self,value,status=200):
            self.send(status,json_line(value).encode())

        def host(self):
            return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")

        def do_GET(self):
            if not self.host():
                return self.json({"error":"Invalid loopback host"},403)
            route = urlsplit(self.path)
            params = {k:v[0] for k,v in parse_qs(route.query).items()}
            try:
                if route.path in ("/","/app.js","/style.css"):
                    file = WEB/(route.path[1:] or "index.html")
                    return self.send(200,file.read_bytes(),mimetypes.guess_type(file)[0])
                if route.path=="/api":
                    archives = [controller.summary(p) for p in sorted(controller.root.glob("*"))
                                if (p/"config.json").is_file()]
                    return self.json(dict(token=controller.token,archives=sorted(archives,key=lambda x:-x["created"]),
                                          active=controller.experiment.path.name if controller.active() and controller.experiment else None,
                                          smoke=controller.smoke_state or read(controller.root/"smoke-tests"/"first-api-smoke"/"result.json"),
                                          paid_preflight=controller.active() and controller.experiment is None,
                                          defaults=vars_default(),models=list(PRICES),references=NAMES))
                path = controller.path(params.get("id"))
                if route.path=="/api/details":
                    generation = int(params.get("generation","1"))
                    if not 1<=generation<=30:
                        raise ValueError("Invalid generation")
                    return self.json(dict(experiment=controller.summary(path),phases=manifests(path),
                                          agents=activity(path,generation)))
                if route.path in ("/api/frame","/api/chart"):
                    match = params.get("match","")
                    if not MATCH_ID.fullmatch(match):
                        raise ValueError("Invalid match")
                    file = path/"matches"/match/"frames.jsonl"
                    if route.path=="/api/frame":
                        return self.json(frames.read(file,int(params.get("turn","-1"))))
                    points = []
                    trajectory = file.with_name("trajectory.jsonl")
                    metadata = read(file.parent/"match.json",{})
                    if trajectory.exists():
                        with trajectory.open("rb") as stream:
                            points = [json.loads(line) for line in stream if line.endswith(b"\n")]
                        return self.json(dict(points=points,roster=metadata.get("roster",[])))
                    with file.open("rb") as stream:
                        for line in stream:
                            if not line.endswith(b"\n"):
                                break
                            s = json.loads(line)
                            events = [dict(kind=e["kind"],turn=s["turn"]) for e in s["events"]
                                      if e["kind"] in ("shock","regime","suspended","built","contested","recovered")]
                            points.append(dict(turn=s["turn"],events=events,
                                               worth=[round(x["net_worth"],2) for x in s["scores"]],
                                               cash=[round(x["cash"],2) for x in s["scores"]]))
                    return self.json(dict(points=points,roster=metadata.get("roster",[])))
                if route.path in ("/api/source","/api/workspace"):
                    agent,digest = params.get("agent",""),params.get("hash","")
                    generation = int(params.get("generation","1"))
                    if not AGENT_ID.fullmatch(agent) or not 1<=generation<=30:
                        raise ValueError("Invalid artifact")
                    folder = path/agent/f"g{generation:02}"
                    if route.path=="/api/source":
                        if not re.fullmatch(r"[a-f0-9]{64}",digest):
                            raise ValueError("Invalid candidate hash")
                        artifact = folder/f"{digest}.tar"
                    else:
                        artifact = folder/"workspace.tar"
                        if not artifact.exists() and not (folder/"done.json").exists():
                            artifact = folder.parent/"workspace.tar"
                    with tarfile.open(artifact) as archive:
                        files = [m.name for m in archive if m.isfile() and ".git" not in m.name.split("/")]
                        name = params.get("file","strategy.py" if route.path=="/api/source" else files[0] if files else "")
                        if name not in files:
                            raise ValueError("File unavailable")
                        source = archive.extractfile(name).read(65536).decode(errors="replace")
                    return self.json(dict(files=files,source=source,file=name))
                self.json({"error":"Route unavailable"},404)
            except (ValueError,TypeError,KeyError,FileNotFoundError) as exc:
                self.json({"error":str(exc)[:300]},400)

        def do_POST(self):
            origin = self.headers.get("Origin")
            if (not self.host() or origin and origin!=f"http://{self.headers['Host']}"
                    or not hmac.compare_digest(self.headers.get("X-Delta-Token",""),controller.token)):
                return self.json({"error":"Invalid local authorization"},403)
            try:
                size = int(self.headers.get("Content-Length","0"))
                if not 0<size<=65536:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body,dict):
                    raise ValueError("Expected JSON object")
                if self.path=="/api/launch":
                    return self.json(controller.launch(body),201)
                if self.path=="/api/control":
                    return self.json(controller.control(body.get("action")))
                if self.path=="/api/comparison":
                    return self.json(controller.comparison(body),201)
                self.json({"error":"Route unavailable"},404)
            except Conflict as exc:
                self.json({"error":str(exc)},409)
            except (ValueError,TypeError,RuntimeError,OSError) as exc:
                self.json({"error":str(exc)[:500]},400)
    return Handler


def vars_default():
    from dataclasses import asdict
    return asdict(Config())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--data",type=Path,default=default_data())
    args = parser.parse_args()
    os.umask(0o077)
    controller = Controller(args.data.resolve())
    server = ThreadingHTTPServer(("127.0.0.1",args.port),handler(controller))
    print(f"Project Delta · http://127.0.0.1:{server.server_port}",flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        if controller.active():
            controller.control("stop")
            controller.thread.join()
    finally:
        server.server_close()
        controller.lease.close()


if __name__=="__main__":
    main()
