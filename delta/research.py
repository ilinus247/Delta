"""Environment-independent research loop with persisted tool and API journals."""
from __future__ import annotations
import hashlib
import json
import os
import time

from .budget import BudgetExhausted, PRICES
from .tournament import json_line, save

TOOLS = [
    dict(type="function",name=name,description=description,strict=True,
         parameters=dict(type="object",properties=properties,required=list(properties),additionalProperties=False))
    for name,description,properties in [
        ("shell","Execute a shell command in your isolated workspace. Use this for files, git, and experiments.",
         {"command":{"type":"string"}}),
        ("budget","Inspect current resource allocations and usage.",{}),
        ("submit","Validate and snapshot a workspace-relative folder containing strategy.py.",
         {"folder":{"type":"string"}}),
        ("note","Save an explicit progress note for your records and the spectator.",{"text":{"type":"string"}}),
        ("feedback","Read a prior feedback match's own observation/action history around a turn.",
         {"match":{"type":"string"},"turn":{"type":"integer"}}),
        ("finish","End research for this generation. The latest valid submission is retained.",{}),
    ]
]

ROLE = """You are an autonomous algorithm researcher competing in The Frontier.
Maximize terminal net worth and generalize to unseen matches. Read /opt/sdk/FRONTIER.md.
Use shell for file operations, Python, version control, and development simulations.
You control your own research process. Inspect budget for current allowances.
Submit a workspace folder whose strategy.py exports Strategy; see the SDK contract.
Only classical algorithms may compete. No neural policies, pretrained models, LLM inference,
external services, private evaluation data, coordination outside legal game actions, or
attempts to circumvent isolation. Persist notes and intermediate work in your workspace.
You may submit multiple times or finish when ready. Later generations receive permitted
feedback and retain your workspace. The final held-out evaluation follows the last freeze.
Feedback indexes, when available, are in feedback.json. Use note for public progress updates.
"""


def append(path,value):
    with path.open("a",encoding="utf-8") as file:
        file.write(json_line(value)+"\n")


class OpenAIResearch:
    def __init__(self, config):
        from openai import OpenAI
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is required for paid research")
        self.client = OpenAI(base_url="https://api.openai.com/v1",max_retries=0,
                             timeout=config.request_timeout)
        self.model,self.output,self.effort = config.model,config.output_tokens,config.reasoning
        self.context,self.input_rate,self.output_rate = PRICES[self.model]

    def ceiling(self):
        return self.context*self.input_rate+self.output*self.output_rate

    def respond(self, request):
        try:
            response = self.client.responses.create(**request)
            body = response.model_dump(mode="json",exclude_none=True)
            usage = body.get("usage") or {}
            i,o = usage.get("input_tokens"),usage.get("output_tokens")
            cost = i*self.input_rate+o*self.output_rate if type(i) is int and type(o) is int else None
            return body,cost,i,o
        except Exception as exc:
            # Avoid printing exception text, which may contain account details or a request body.
            status = getattr(exc,"status_code",None)
            return dict(error=type(exc).__name__,status=status),None,None,None


class MockResearch:
    """Deterministic tool traffic. Candidate development runs inside the actual sandbox."""
    model,output,effort = "mock",2048,"none"

    def ceiling(self):
        return 0

    def respond(self, request):
        number = sum(item.get("type")=="function_call_output" for item in request["input"])
        setup = """mkdir -p candidate
cat > candidate/strategy.py <<'EOF'
from random import Random

class Strategy:
    def initialize(self, config, observation):
        self.random = Random(config["strategy_seed"])

    def act(self, observation):
        actions = {}
        tiles = {tuple(t["pos"]): t for t in observation["map"]}
        hubs = {tuple(m["pos"]) for m in observation["markets"]}
        for worker in observation["workers"]:
            if worker["busy"]:
                continue
            x, y = worker["pos"]
            tile = tiles[x, y]
            stock = sum(worker["stock"].values())
            if stock and (x, y) in hubs:
                resource = max(worker["stock"], key=worker["stock"].get)
                action = {"type": "sell", "resource": resource}
            elif not observation["suspended"] and stock < worker["capacity"] and tile["deposit"] and tile["deposit"]["amount"]:
                action = {"type": "extract"}
            else:
                options = [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]
                options = [p for p in options if p in tiles and tiles[p]["terrain"] != "blocked"]
                action = {"type": "move", "to": self.random.choice(options)} if options else {"type": "wait"}
            actions[str(worker["id"])] = action
        return {"workers": actions}
EOF
git init -q
git add candidate
git -c user.email=mock@delta.invalid -c user.name=Mock commit -qm 'Candidate' || git diff --quiet HEAD -- candidate
"""
        sequence = [
            ("shell",{"command":"ls -la; test ! -e feedback.json || head -c 2000 feedback.json"}),
            ("shell",{"command":setup}),
            ("shell",{"command":"python -m delta.develop --strategy candidate/strategy.py --turns 24 > development.json && head -c 2000 development.json"}),
            ("note",{"text":"The development simulation returned a result. Submitting the candidate for isolated validation."}),
            ("submit",{"folder":"candidate"}),
            ("finish",{}),
        ]
        name,args = sequence[min(number,len(sequence)-1)]
        return {"output":[dict(type="function_call",name=name,arguments=json_line(args),
                               call_id=f"mock-{number}")]},0,0,0


def context(exchanges,max_bytes=90_000):
    """Trim whole old exchanges so function calls retain their corresponding outputs."""
    kept = []
    size = 0
    for batch in reversed(exchanges):
        length = len(json_line(batch).encode())
        if kept and size+length>max_bytes:
            break
        kept.append(batch)
        size += length
    omitted = len(exchanges)-len(kept)
    head = [{"role":"user","content":"Begin or resume research. Use workspace files for durable context."}]
    if omitted:
        head.append({"role":"user","content":f"{omitted} earlier exchanges archived. Consult your notes, files, and submitted work."})
    for batch in reversed(kept):
        head.extend(batch)
    return head


def normalize(output):
    cleaned = []
    for item in output:
        kind = item.get("type")
        if kind=="function_call":
            cleaned.append({k:item[k] for k in ("type","name","arguments","call_id")})
        elif kind=="reasoning" and item.get("encrypted_content"):
            cleaned.append(item)
        elif kind=="message":
            text = "\n".join(v.get("text","") for v in item.get("content",[]) if v.get("type")=="output_text")
            if text:
                cleaned.append({"role":"assistant","content":text})
    return cleaned


class Session:
    def __init__(self, directory, label, generation, box, model, ledger, environment, validate,
                 checkpoint, deadline, feedback, instructions):
        self.directory,self.label,self.generation = directory,label,generation
        self.box,self.model,self.ledger,self.validate = box,model,ledger,validate
        self.environment,self.checkpoint,self.deadline,self.feedback = environment,checkpoint,deadline,feedback
        self.instructions = instructions
        self.status_file = directory/"status.json"
        self.journal = directory/"activity.jsonl"
        self.exchanges = []
        self.started = time.time()
        self.resources_file = directory/"resources.json"
        directory.mkdir(parents=True,exist_ok=True)

    def state(self,status,**values):
        save(self.status_file,dict(status=status,started=self.started,updated=time.time(),**values))

    def sample_resources(self):
        sample = self.box.resources()
        if sample:
            save(self.resources_file,dict(time=time.time(),**sample))
        return sample

    def tools(self,name,args):
        if name=="budget":
            return dict(**self.ledger.status(self.label,self.generation),
                        wall_seconds=max(0,self.deadline-time.time()), limits=vars(self.box.limits),
                        compute=self.sample_resources())
        if name=="note":
            note = args["text"][:4000]
            append(self.directory/"notes.jsonl",dict(time=time.time(),text=note))
            return {"saved":True}
        if name=="feedback":
            return self.feedback(args["match"],args["turn"])
        if name=="shell":
            command = args["command"]
            if not isinstance(command,str) or len(command)>24000:
                raise ValueError("Invalid shell command length")
            result = self.box.shell(command)
            self.sample_resources()
            return result
        if name=="submit":
            archive = self.box.bundle(args["folder"],submission=True)
            digest = hashlib.sha256(archive).hexdigest()
            artifact = self.directory/f"{digest}.tar"
            if not artifact.exists():
                temp = artifact.with_suffix(".tmp")
                temp.write_bytes(archive)
                os.replace(temp,artifact)
            self.validate(artifact)
            save(self.directory/"submission.json",dict(hash=digest,file=artifact.name,time=time.time()))
            return {"hash":digest,"validated":True}
        if name=="finish":
            return {"finished":True}
        raise ValueError("Unknown research tool")

    def run(self):
        prompt = self.instructions
        if not (self.directory/"instructions.json").exists():
            save(self.directory/"instructions.json",dict(prompt=prompt,tools=TOOLS))
        self.state("researching")
        with self.box:
            return self._loop(prompt)

    def _loop(self,prompt):
        errors = 0
        for n in range(1_000_000_000):
            self.checkpoint()
            if time.time()>=self.deadline:
                return self.state("wall-time exhausted")
            request_path = self.directory/f"request-{n:06}.json"
            response_path = self.directory/f"response-{n:06}.json"
            if not request_path.exists():
                request = dict(model=self.model.model,instructions=prompt,tools=TOOLS,parallel_tool_calls=False,
                               input=context(self.exchanges),max_output_tokens=self.model.output,
                               truncation="disabled",store=False)
                if self.model.model!="mock":
                    request.update(reasoning={"effort":self.model.effort},include=["reasoning.encrypted_content"],
                                   service_tier="default")
                try:
                    authorized = self.ledger.reserve(f"{self.label}:{self.generation}:{n}",self.label,self.generation,self.model.ceiling())
                except BudgetExhausted:
                    return self.state("budget exhausted")
                save(request_path,request)
                if authorized:
                    body,cost,i,o = self.model.respond(request)
                else:
                    body,cost,i,o = {"error":"interrupted reservation"},None,None,None
                save(response_path,dict(body=body,cost=cost,input=i,output=o))
            elif not response_path.exists():
                # Charge remains reserved, and the original request is never replayed.
                save(response_path,dict(body={"error":"interrupted request"},cost=None,input=None,output=None))
            recorded = json.loads(response_path.read_text())
            body = recorded["body"]
            self.ledger.reconcile(f"{self.label}:{self.generation}:{n}",recorded["cost"],recorded["input"],
                                  recorded["output"],"ambiguous" if recorded["cost"] is None else "settled")
            if "error" in body:
                errors += 1
                append(self.journal,dict(time=time.time(),name="api",result=body))
                if body.get("status") not in (None,429,500,502,503,504) or errors>=4:
                    return self.state("API error",error=body["error"])
                time.sleep(min(8,2**errors))
                continue
            errors = 0
            output = normalize(body.get("output",[]))
            calls = [item for item in output if item.get("type")=="function_call"]
            self.exchanges.append(output)
            if not calls:
                output.append({"role":"user","content":"Continue research using tools, or call finish if ready."})
            for j,call in enumerate(calls):
                self.checkpoint()
                tool = call["name"]
                marker = self.directory/f"tool-{n:06}-{j}.json"
                if marker.exists():
                    record = json.loads(marker.read_text())
                    result = record.get("result",{"error":"Interrupted tool execution. Inspect workspace and retry if appropriate."})
                else:
                    save(marker,{"started":time.time()})
                    try:
                        name_args = json.loads(call["arguments"])
                        result = self.tools(tool,name_args)
                    except (ValueError,OSError,KeyError,IndexError,TypeError,RuntimeError) as exc:
                        result = {"error":str(exc)[:400]}
                    record = dict(time=time.time(),name=tool,args=call["arguments"],result=result)
                    save(marker,record)
                    append(self.journal,record)
                output.append(dict(type="function_call_output",call_id=call["call_id"],output=json_line(result)))
                if tool=="finish" and result.get("finished"):
                    return self.state("finished")
