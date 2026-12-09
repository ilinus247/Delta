import tempfile
import unittest
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from hashlib import sha256

from delta.experiment import Config
from delta.tournament import save
from scripts.cross_generation import COMPARISONS, match_jobs, result_path, summarize, variant_sets


class CrossGenerationTests(unittest.TestCase):
    def test_matched_design_and_aggregation(self):
        aliases = {
            f"g{g:02}/agent-{i}":f"source-agent{i}-v{min(g,2) if i==2 else g if i==3 else 1}"
            for i in range(1,5) for g in range(1,4)
        }
        # Real IDs are SHA-256 values. Use full-length distinct prefixes in this fixture.
        aliases = {k:sha256(v.encode()).hexdigest() for k,v in aliases.items()}
        cases = variant_sets(aliases)
        self.assertEqual(len(cases),5)
        plan=dict(config=asdict(Config()),seeds=[1,2],rotations=4,seed_count=2,pilot=True,
                  cases=cases,aliases=aliases,comparisons=COMPARISONS,
                  analysis=dict(resamples=100,seed=3,primary_familywise_alpha=.05))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            layouts=defaultdict(set)
            for index,rotation,case,seed,rules,roster in match_jobs(plan):
                layouts[index,rotation].add(tuple(roster))
                destination=result_path(path,index,rotation,case)
                destination.parent.mkdir(parents=True,exist_ok=True)
                focal=case[:-13]
                generation=max(g for g in (1,2,3) if aliases[f"g{g:02}/{focal}"]==cases[case][focal])
                rows=[dict(name=a,seat=i,rank=1,net_worth=(10*generation if a==focal else 0)+i,
                           execution={"errors":0,"seconds":0}) for i,a in enumerate(roster)]
                save(destination,dict(seed=seed,family=rules.scenario,scenario=index,rotation=rotation,variant=case,
                                      rows=rows,trajectory=[[]]*13,wall_seconds=0))
            self.assertTrue(all(len(layout)==1 for layout in layouts.values()))
            result=summarize(path,plan)
            self.assertEqual(result["matches"],40)
            self.assertEqual([c["difference"] for c in result["contrasts"]],[20,10,10,20])
            destination.unlink()
            with self.assertRaisesRegex(ValueError,"complete"):
                summarize(path,plan)
