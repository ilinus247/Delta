"""Docker isolation. All model-authored commands run inside the Docker daemon."""
from __future__ import annotations
import base64
import io
import json
import os
import selectors
import shutil
import subprocess
import tarfile
import time
import uuid
from dataclasses import dataclass, replace
from pathlib import PurePosixPath

MAX_BUNDLE = 8*1024*1024
MAX_WORKSPACE = 176*1024*1024
MAX_FILES = 12000


def canonical_archive(raw: bytes, limit: int, submission=False) -> bytes:
    """Accept regular files and directories, with no links, special files or traversal."""
    if len(raw)>limit:
        raise ValueError("Archive exceeds quota")
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as source:
        files = {}
        count = 0
        for member in source:
            count += 1
            p = PurePosixPath(member.name)
            if (count>MAX_FILES or p.is_absolute() or ".." in p.parts or len(member.name)>512
                    or not (member.isdir() or member.isfile()) or member.issparse()):
                raise ValueError("Unsafe archive member or too many entries")
            if p == PurePosixPath("."):
                if not member.isdir():
                    raise ValueError("Invalid archive root")
                continue
            if submission and (".git" in p.parts or "__pycache__" in p.parts):
                continue
            key = p.as_posix()
            if key in files:
                raise ValueError("Duplicate archive path")
            files[key] = member
        if submission and ("strategy.py" not in files or not files["strategy.py"].isfile()):
            raise ValueError("Submission needs a root strategy.py")
        output = io.BytesIO()
        with tarfile.open(fileobj=output,mode="w") as dest:
            for name,member in sorted(files.items()):
                info = tarfile.TarInfo(name)
                info.size = member.size
                info.type = tarfile.DIRTYPE if member.isdir() else tarfile.REGTYPE
                info.mode = 0o700 if member.isdir() or member.mode&0o100 else 0o600
                dest.addfile(info,source.extractfile(member) if member.isfile() else None)
        return output.getvalue()


@dataclass(frozen=True)
class Limits:
    cpus: float = 1
    memory_mb: int = 1024
    processes: int = 48
    disk_mb: int = 160
    command_seconds: int = 600
    initialize_seconds: int = 10
    decision_seconds: float = .35
    strategy_memory_mb: int = 512

    def __post_init__(self):
        for key,(low,high) in {"cpus":(.1,16),"memory_mb":(128,16384),"processes":(8,256),
                               "disk_mb":(8,160),"command_seconds":(1,1800),
                               "initialize_seconds":(1,60),"decision_seconds":(.05,10),"strategy_memory_mb":(128,4096)}.items():
            value = getattr(self,key)
            if type(value) not in (int,float) or not low<=value<=high:
                raise ValueError(f"Invalid sandbox limit {key}")
            if key not in ("cpus","decision_seconds") and type(value) is not int:
                raise ValueError(f"Sandbox limit {key} must be integral")


def docker(args, **kwargs):
    return subprocess.run(["docker",*args],check=True,timeout=15,**kwargs)


def preflight(pinned=None):
    if not shutil.which("docker"):
        raise RuntimeError("Docker executable missing. Install and start a Linux Docker runtime.")
    try:
        info = docker(["info","--format","{{.OSType}}"],capture_output=True,text=True)
        if info.stdout.strip() != "linux":
            raise RuntimeError("Project Delta requires Linux Docker containers")
        images = {}
        for kind in ("research","strategy"):
            reference = pinned[kind] if pinned else f"project-delta-{kind}:local"
            raw = docker(["image","inspect",reference,"--format","{{.Id}}"],
                         capture_output=True,text=True).stdout.strip()
            if not raw.startswith("sha256:"):
                raise RuntimeError("Docker did not return an immutable image ID")
            images[kind] = raw
        return images
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
        raise RuntimeError("Docker daemon or images unavailable. Start Docker and run ./launch build.") from exc


def container_args(name,image,limits,research):
    args = ["run","--rm","--pull=never","--name",name,"--network","none","--read-only",
            "--user","65532:65532","--ipc","none","--init","--cap-drop","ALL","--security-opt","no-new-privileges",
            "--pids-limit",str(limits.processes),"--cpus",str(limits.cpus),
            "--memory",f"{limits.memory_mb}m","--memory-swap",f"{limits.memory_mb}m",
            "--log-driver","none","--ulimit","nofile=128:128","--ulimit","core=0:0",
            "--tmpfs","/tmp:rw,nosuid,nodev,noexec,size=8m,mode=1777"]
    if research:
        args += ["--tmpfs",f"/work:rw,nosuid,nodev,size={limits.disk_mb}m,uid=65532,gid=65532,mode=0700","-d"]
    else:
        args += ["-i"]
    return args+[image]


def remove(name):
    try:
        docker(["rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except (OSError,subprocess.SubprocessError):
        pass


def capture(command, data=None, timeout=15, limit=16384):
    """Drain bounded output without retaining attacker-controlled amounts of data."""
    p = subprocess.Popen(command,stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    kept = bytearray()
    total = 0
    deadline = time.monotonic()+timeout
    view = memoryview(data) if data is not None else None
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(p.stdout,selectors.EVENT_READ)
            if view is not None and len(view):
                os.set_blocking(p.stdin.fileno(),False)
                sel.register(p.stdin,selectors.EVENT_WRITE)
            elif p.stdin:
                p.stdin.close()
            while sel.get_map():
                ready = sel.select(max(0,deadline-time.monotonic()))
                if not ready or time.monotonic()>=deadline:
                    raise TimeoutError("Sandbox command timed out")
                for key,event in ready:
                    if event==selectors.EVENT_WRITE:
                        try:
                            length = os.write(key.fd,view[:65536])
                        except BrokenPipeError:
                            length = len(view)
                        view = view[length:]
                        if not len(view):
                            sel.unregister(key.fileobj)
                            key.fileobj.close()
                    else:
                        chunk = os.read(key.fd,65536)
                        if not chunk:
                            sel.unregister(key.fileobj)
                        total += len(chunk)
                        kept.extend(chunk[:max(0,limit-len(kept))])
        code = p.wait(timeout=max(0,deadline-time.monotonic()))
        return code,bytes(kept),total>limit
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        for file in (p.stdin,p.stdout):
            if file:
                file.close()


class ResearchBox:
    def __init__(self, image, limits, snapshot):
        self.image,self.limits,self.snapshot = image,limits,snapshot
        self.name = None

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def close(self):
        if self.name:
            remove(self.name)
            self.name = None

    def start(self):
        self.name = "delta-research-"+uuid.uuid4().hex
        try:
            docker(container_args(self.name,self.image,self.limits,True),capture_output=True)
            if self.snapshot.exists():
                raw = canonical_archive(self.snapshot.read_bytes(),MAX_WORKSPACE)
                self._tar_in(raw)
        except BaseException:
            self.close()
            raise

    def _tar_in(self,raw):
        code,output,_ = capture(["docker","exec","-i",self.name,"tar","-xf","-","--no-same-owner","-C","/work"],raw)
        if code:
            raise RuntimeError(output.decode(errors="replace")[:200])

    def put_trusted(self,relative,data):
        if not self.name:
            self.start()
        output = io.BytesIO()
        with tarfile.open(fileobj=output,mode="w") as archive:
            info = tarfile.TarInfo(relative)
            info.size = len(data)
            info.mode = 0o600
            archive.addfile(info,io.BytesIO(data))
        # A prior model may have made this pathname a symlink. Remove it first.
        code,_,_ = capture(["docker","exec",self.name,"rm","-f","--",f"/work/{relative}"])
        if code:
            raise RuntimeError("Cannot replace researcher feedback file")
        self._tar_in(output.getvalue())
        self.checkpoint()

    def bundle(self,path=".", submission=False):
        if not self.name:
            self.start()
        p = PurePosixPath(path)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError("Submission folder must be workspace relative")
        limit = MAX_BUNDLE if submission else MAX_WORKSPACE
        code,raw,truncated = capture(["docker","exec",self.name,"tar","-cf","-","-C",f"/work/{p}","."],
                                    timeout=self.limits.command_seconds,limit=limit)
        if code or truncated:
            raise ValueError("Unable to archive workspace or size limit exceeded")
        return canonical_archive(raw,limit,submission)

    def checkpoint(self):
        raw = self.bundle()
        temporary = self.snapshot.with_suffix(".tmp")
        temporary.write_bytes(raw)
        os.replace(temporary,self.snapshot)

    def resources(self):
        if not self.name:
            return {}
        try:
            code,out,_ = capture(["docker","exec",self.name,"sh","-c",
                                  "sed -n 's/^usage_usec /cpu_usec /p' /sys/fs/cgroup/cpu.stat; "
                                  "printf 'memory_bytes '; cat /sys/fs/cgroup/memory.current; "
                                  "printf 'pids '; cat /sys/fs/cgroup/pids.current"],
                                 timeout=4,limit=1024)
            return {k:int(v) for line in out.decode().splitlines()
                    if len(fields := line.split())==2 and (k := fields[0]) in ("cpu_usec","memory_bytes","pids")
                    and (v := fields[1]).isdigit()} if not code else {}
        except (OSError,subprocess.SubprocessError,ValueError):
            return {}

    def shell(self, command):
        if not self.name:
            self.start()
        try:
            code,out,truncated = capture(["docker","exec",self.name,"/bin/sh","-c",command],
                                         timeout=self.limits.command_seconds)
            self.checkpoint()
            return {"exit":code,"output":out.decode(errors="replace"),"truncated":truncated}
        except (TimeoutError,subprocess.SubprocessError,ValueError,OSError) as exc:
            self.close()
            return {"error":str(exc),"workspace":"Restored last checkpoint on next command"}


class ContainerStrategy:
    def __init__(self,image,limits,artifact):
        self.image,self.limits,self.artifact = image,limits,artifact
        self.name = "delta-player-"+uuid.uuid4().hex
        self.process = None
        self.buffer = b""

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def close(self):
        if self.process:
            remove(self.name)
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def initialize(self, config, initial):
        code = canonical_archive(self.artifact.read_bytes(),MAX_BUNDLE,True)
        self.process = subprocess.Popen(["docker",*container_args(self.name,self.image,replace(self.limits,memory_mb=self.limits.strategy_memory_mb),False)],
                                        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                        bufsize=0)
        os.set_blocking(self.process.stdin.fileno(),False)
        self.request(dict(method="initialize",code=base64.b64encode(code).decode(),
                          config=config,observation=initial), self.limits.initialize_seconds)

    def act(self, observation):
        return self.request(dict(method="act",observation=observation),self.limits.decision_seconds)

    def request(self, data, seconds):
        if self.process is None:
            raise RuntimeError("Strategy process unavailable")
        deadline = time.monotonic()+seconds
        pending = memoryview((json.dumps(data,separators=(",",":"))+"\n").encode())
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(self.process.stdin,selectors.EVENT_WRITE)
                sel.register(self.process.stdout,selectors.EVENT_READ)
                while pending or b"\n" not in self.buffer:
                    ready = sel.select(max(0,deadline-time.monotonic()))
                    if not ready or time.monotonic()>=deadline:
                        raise TimeoutError("Strategy decision deadline exceeded")
                    for key,mask in ready:
                        if mask==selectors.EVENT_WRITE:
                            pending = pending[os.write(key.fd,pending[:65536]):]
                            if not pending:
                                sel.unregister(key.fileobj)
                        else:
                            chunk = os.read(key.fd,65536)
                            if not chunk:
                                raise RuntimeError("Strategy exited")
                            self.buffer += chunk
                            if len(self.buffer)>70000:
                                raise ValueError("Strategy response exceeds protocol size")
            line,self.buffer = self.buffer.split(b"\n",1)
            reply = json.loads(line)
            if not isinstance(reply,dict) or reply.get("ok") is not True or not isinstance(reply.get("result"),dict):
                message = reply.get("error","malformed response") if isinstance(reply,dict) else "malformed response"
                raise ValueError(f"Strategy response: {str(message)[:200]}")
            return reply["result"]
        except RecursionError as exc:
            self.close()
            raise ValueError("Strategy response exceeds protocol depth") from exc
        except (OSError,ValueError,RuntimeError):
            self.close()
            raise
