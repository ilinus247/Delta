from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
from threading import Thread
import unittest

from delta.budget import BudgetExhausted, Ledger
from delta.experiment import Config, FrontierEnvironment
from delta.frontier import Rules
from delta.research import MockResearch, Session, context
from delta.sandbox import canonical_archive
from delta.server import Controller, Frames, handler
from delta.tournament import report, run_match, schedule


def archive(entries):
    handle = io.BytesIO()
    with tarfile.open(fileobj=handle,mode="w") as tar:
        for name,payload in entries:
            info=tarfile.TarInfo(name)
            info.size=len(payload)
            tar.addfile(info,io.BytesIO(payload))
    return handle.getvalue()


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)

    def test_tar_rejects_escapes_and_duplicates(self):
        for path in ("../strategy.py","/strategy.py","x/../../strategy.py"):
            with self.assertRaises(ValueError):
                canonical_archive(archive([(path,b"")]),20000,True)
        with self.assertRaises(ValueError):
            canonical_archive(archive([("strategy.py",b""),("./strategy.py",b"")]),20000,True)
        self.assertEqual(canonical_archive(archive([("./strategy.py",b"abc")]),20000,True),
                         canonical_archive(archive([("strategy.py",b"abc")]),20000,True))

    def test_reservations_are_atomic_and_ambiguous_outcomes_count(self):
        ledger=Ledger(self.path/"l.sqlite",1,1,0)
        def try_reserve(i):
            try:
                return ledger.reserve(str(i),"same",1,200_000_000)
            except BudgetExhausted:
                return False
        with ThreadPoolExecutor(max_workers=16) as pool:
            self.assertEqual(sum(pool.map(try_reserve,range(30))),5)
        self.assertEqual(ledger.status("same",1)["remaining"],0)
        self.assertFalse(next(try_reserve(i) for i in range(30) if ledger_row(ledger,str(i))))
        key=next(str(i) for i in range(30) if ledger_row(ledger,str(i)))
        ledger.reconcile(key,None,None,None,"ambiguous")
        self.assertEqual(ledger.status()["global_used"],1)

    def test_counterbalancing_cluster_intervals_and_replay(self):
        rules=Rules(size=16,turns=14)
        roster=["greedy","expansion","biomass","adaptive"]
        jobs=list(schedule(rules,[7,8],roster,4))
        for label in roster:
            self.assertEqual(sorted(job[3].index(label) for job in jobs[:4]),[0,1,2,3])
        matches=[run_match(rule,seed,order) for _,rule,seed,order in jobs]
        analysis=report(matches)
        self.assertEqual(analysis["seeds"],2)
        self.assertEqual(analysis["matches"],8)
        self.assertTrue(all(pair["seeds"]==2 for pair in analysis["pairs"]))
        original=[]
        recorded=self.path/"match"
        run_match(rules,9,roster,destination=recorded,spectator=original.append)
        cursor=Frames()
        for i, expected in enumerate(original):
            replay=cursor.read(recorded/"frames.jsonl",i)
            self.assertEqual(replay["frame"],json.loads(json.dumps(expected)))
        self.assertEqual(cursor.read(recorded/"frames.jsonl",-1)["latest"],rules.turns)

    def test_crash_reserved_key_cannot_issue_again(self):
        ledger=Ledger(self.path/"ledger.sqlite",1,1,0)
        self.assertTrue(ledger.reserve("one","agent",1,1000))
        self.assertFalse(Ledger(self.path/"ledger.sqlite",1,1,0).reserve("one","agent",1,1000))

    def test_context_prunes_only_complete_batches(self):
        past=[[{"type":"function_call","call_id":"i"},
               {"type":"function_call_output","call_id":"i","output":"x"*200}]]
        recent=[{"type":"function_call","call_id":"j"},{"type":"function_call_output","call_id":"j","output":"ok"}]
        trimmed=context(past+[recent],150)
        self.assertEqual(trimmed[-2:],recent)
        self.assertIn("1 earlier",trimmed[1]["content"])

    def test_backend_static_security_config_and_replay(self):
        from delta.tournament import save
        path=self.path/"a012345678901234"
        path.mkdir()
        config=Config(game=Rules(size=16,turns=8))
        save(path/"config.json",dict(config=asdict(config),mode="mock",images={},environment="frontier-1.0",created=1))
        save(path/"status.json",dict(status="complete"))
        run_match(config.game,9,["greedy","expansion","biomass","adaptive"],destination=path/"matches/g01/s000-r0")
        control=Controller(self.path)
        self.addCleanup(control.lease.close)
        http=ThreadingHTTPServer(("127.0.0.1",0),handler(control))
        self.addCleanup(http.server_close)
        worker=Thread(target=http.serve_forever,daemon=True)
        worker.start()
        self.addCleanup(http.shutdown)
        conn=HTTPConnection("127.0.0.1",http.server_port,timeout=3)
        self.addCleanup(conn.close)
        def request(method,route,body=None,headers=None):
            conn.request(method,route,body,headers or {})
            r=conn.getresponse()
            return r.status,r.read()
        code,body=request("GET","/")
        self.assertEqual(code,200)
        self.assertIn(b"Project Delta",body)
        token=json.loads(request("GET","/api")[1])["token"]
        self.assertEqual(request("GET","/api",headers={"Host":"external.example"})[0],403)
        self.assertEqual(request("POST","/api/launch","{}")[0],403)
        headers={"X-Delta-Token":token}
        self.assertEqual(request("POST","/api/launch",'{"mode":"paid"}',headers)[0],400)
        self.assertEqual(request("POST","/api/launch",'{"mode":"mock","config":{"game":{"size":0}}}',headers)[0],400)
        url=f"/api/frame?id={path.name}&match=g01/s000-r0&turn=4"
        self.assertEqual(json.loads(request("GET",url)[1])["frame"]["turn"],4)
        self.assertEqual(request("GET",f"/api/frame?id={path.name}&match=../../private-seeds.json")[0],400)


def ledger_row(ledger,key):
    with ledger.db() as db:
        return db.execute("SELECT 1 FROM requests WHERE key=?",(key,)).fetchone()
