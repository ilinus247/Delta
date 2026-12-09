from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from delta.budget import BudgetExhausted, Ledger
from delta.experiment import Config, Experiment, read
from delta.pricing import PRICES
from delta.research import prompt_result
from delta.smoke import CAP
from delta.tournament import save


class PaidPreflightTests(unittest.TestCase):
    def test_cache_write_tier_threshold_and_ordinary_usage(self):
        model = PRICES["gpt-6-luna"]
        usage = dict(input_tokens=272000,output_tokens=100,input_tokens_details={
            "cached_tokens":2000,"cache_write_tokens":4000,
            "cache_write_tokens_details":{"ttl_30m_tokens":4000,"ttl_12h_tokens":0}})
        expected = 266000*100+2000*10+4000*125+100*500
        self.assertEqual(model.charge(usage,True)[0],expected)
        usage["input_tokens"] += 1
        self.assertEqual(model.charge(usage,True)[0],(266001*100+2000*10+4000*125)*2+100*750)
        self.assertLess(model.reserve(4096,False),int(CAP*1e9))
        self.assertGreater(model.reserve(4096,True),int(CAP*1e9))
        with self.assertRaises(ValueError):
            model.charge(usage,False)

    def test_missing_cache_usage_never_reconciles_at_lower_rate(self):
        with self.assertRaises(ValueError):
            PRICES["gpt-6-luna"].charge({"input_tokens":100,"output_tokens":10},True)

    def test_ledger_blocks_later_generation_and_tracks_unsettled(self):
        with TemporaryDirectory() as temp:
            ledger=Ledger(Path(temp)/"budget.sqlite",24,2,0,authorized_generation=1)
            with self.assertRaises(BudgetExhausted):
                ledger.reserve("two","agent-1",2,1)
            ledger.reserve("one","agent-1",1,100000)
            self.assertEqual(ledger.status("agent-1",1)["reserved_or_ambiguous"],.0001)
            ledger.reconcile("one",16000,100,12)
            self.assertEqual(ledger.status("agent-1",1)["settled"],.000016)
            self.assertEqual(ledger.status("agent-1",1)["reserved_or_ambiguous"],0)

    def test_generation_one_cannot_start_generation_two(self):
        with TemporaryDirectory() as temp:
            path=Path(temp)
            save(path/"private-seeds.json",{"feedback":[[1],[2],[3]],"final":[4]})
            exp=Experiment(path,Config(),False,{},authorized_generation=1)
            generations=[]
            with patch("delta.experiment.OpenAIResearch",return_value=object()), \
                 patch.object(exp,"research",side_effect=lambda label,g,model:generations.append(g)), \
                 patch.object(exp,"freeze",return_value={}), \
                 patch.object(exp,"tournament",return_value=([],{})) as tour, \
                 patch.object(exp,"give_feedback"):
                exp.run()
            self.assertEqual(generations,[1,1,1,1])
            self.assertEqual(tour.call_args.args[0],"g01")
            self.assertTrue((path/"generation-01.json").exists())
            self.assertEqual(read(path/"status.json")["status"],"awaiting authorization")
            self.assertEqual(read(path/"status.json")["generation"],2)

    def test_prompt_uses_preview_without_changing_saved_tool_result(self):
        result={"exit":0,"output":"first"+"a"*22000+"last"}
        rendered=prompt_result(result)
        self.assertLess(len(rendered),6000)
        self.assertIn("first",rendered)
        self.assertIn("last",rendered)
        self.assertIn("prompt_truncated",rendered)
        self.assertGreater(len(result["output"]),22000)

    def test_key_file_requires_private_permissions(self):
        from delta.credentials import api_key
        with TemporaryDirectory() as temp, patch.dict("os.environ",{"OPENAI_API_KEY":""}):
            key=Path(temp)/"credential"
            key.write_text("offline-fixture")
            key.chmod(0o644)
            with patch("delta.credentials.key_path",return_value=key):
                with self.assertRaises(RuntimeError):
                    api_key()
                key.chmod(0o600)
                self.assertEqual(api_key(),"offline-fixture")
