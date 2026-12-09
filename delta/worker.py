"""Container-side JSON Lines protocol. No trusted environment code is installed here."""
import base64
import contextlib
import importlib.util
import io
import json
import sys
import tarfile
from pathlib import Path


def main():
    strategy = None
    destination = Path("/tmp/submission")
    for line in sys.stdin.buffer:
        try:
            message = json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                if message["method"]=="initialize":
                    destination.mkdir()
                    raw = base64.b64decode(message["code"],validate=True)
                    with tarfile.open(fileobj=io.BytesIO(raw)) as bundle:
                        bundle.extractall(destination,filter="data")
                    sys.path.insert(0,str(destination))
                    spec = importlib.util.spec_from_file_location("entrypoint",destination/"strategy.py")
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    strategy = module.Strategy()
                    strategy.initialize(message["config"],message["observation"])
                    result = {}
                else:
                    result = strategy.act(message["observation"])
                    if not isinstance(result,dict):
                        raise ValueError("Action packet must be an object")
            payload = json.dumps({"ok":True,"result":result},allow_nan=False)
            if len(payload)>65536:
                raise ValueError("Action packet is too large")
        except Exception as exc:
            payload = json.dumps({"ok":False,"error":f"{type(exc).__name__}: {str(exc)[:200]}"})
        print(payload,flush=True)


if __name__=="__main__":
    main()
