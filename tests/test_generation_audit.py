from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from delta.budget import Ledger
from delta.tournament import save
from scripts.audit_generation import verify


class GenerationAuditTests(unittest.TestCase):
    def test_frozen_files_match_live_plan_and_future_requests_are_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            save(path/"config.json",{"config":{"model":"gpt-6-luna","reasoning":"high",
                                              "rotations":2,"agent_budget":2,"cache":True}})
            budget = Ledger(path/"budget.sqlite",24,2,0)
            frozen = path/"freeze-01"
            frozen.mkdir()
            manifest = {}
            for agent in ("agent-1","agent-2"):
                folder = path/agent/"g01"
                folder.mkdir(parents=True)
                save(folder/"instructions.json",{"prompt":"Fixture"})
                source = agent.encode()
                (frozen/f"{agent}.tar").write_bytes(source)
                manifest[agent] = {"hash":sha256(source).hexdigest()}
            save(frozen/"manifest.json",manifest)
            stage = path/"matches"/"g01"
            jobs = []
            for i,roster in enumerate((list(manifest),list(reversed(manifest)))):
                identifier = f"s000-r{i}"
                job = {"id":identifier,"seed":7,"roster":roster,"rules":{"turns":1}}
                jobs.append(job)
                match = stage/identifier
                match.mkdir(parents=True)
                save(match/"result.json",{"seed":job["seed"],"rows":[{"name":a,"seat":i} for i,a in enumerate(roster)]})
                (match/"trajectory.jsonl").write_text('{"turn":0}\n{"turn":1}\n')
                for seat in range(len(roster)):
                    (match/f"seat-{seat}.jsonl.gz").write_bytes(b"fixture")
            save(stage/"plan.json",jobs)
            save(stage/"report.json",{"matches":2})
            self.assertEqual(verify(path,1,8)["independent_scenarios"],1)
            (frozen/"agent-1.tar").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"hash"):
                verify(path,1,8)
            (frozen/"agent-1.tar").write_bytes(b"agent-1")
            budget.reserve("future","agent-1",2,100)
            with self.assertRaisesRegex(ValueError,"beyond"):
                verify(path,1,8)
