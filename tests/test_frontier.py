import itertools
import random
import unittest
from collections import deque
from dataclasses import replace

from delta.frontier import Asset, Deposit, Frontier, Rules, allocate, distance, neighborhood


class FrontierTests(unittest.TestCase):
    def setUp(self):
        self.game = Frontier(Rules(turns=90),77)
        self.a,self.b,*_ = self.game.workers.values()
        self.c = next(w for w in self.game.workers.values() if w.org==1)

    def step(self, *pairs, org=None):
        actions = {}
        for w,action in pairs:
            actions.setdefault(w.org,{}).setdefault("workers",{})[str(w.id)] = action
        for pid,a in (org or {}).items():
            actions.setdefault(pid,{})["org"] = a
        self.game.step(actions)

    def test_connected_deterministic_generation(self):
        for seed in range(20):
            rules = Rules(scenario="rugged",size=12)
            first,second = Frontier(rules,seed),Frontier(rules,seed)
            self.assertEqual(first.snapshot(True),second.snapshot(True))
            self.assertGreater(len(first.deposits),3)
            origin = first.orgs[0].hq
            todo,seen = deque([origin]),{origin}
            while todo:
                p = todo.popleft()
                for q in neighborhood(p,1,rules.size):
                    if q not in seen and first.terrain[q]!="blocked":
                        seen.add(q)
                        todo.append(q)
            self.assertTrue(set(first.hub_at)<=seen)
            self.assertTrue(all(o.hq in seen for o in first.orgs))

    def test_allocate_exact_and_permutation_invariant(self):
        rng = random.Random(17)
        for n in range(2,50):
            input_ = {i:rng.randrange(24) for i in range(n)}
            for limit in (0,1,10,100,1000):
                got = allocate(input_,limit,11)
                self.assertEqual(got,allocate(dict(reversed(list(input_.items()))),limit,11))
                self.assertEqual(sum(got.values()),min(limit,sum(input_.values())))
                self.assertTrue(all(0<=got[k]<=input_[k] for k in input_))

    def test_rough_and_invalid_movement(self):
        x,y = self.a.pos
        p = x+1,y
        self.game.terrain[p] = "rough"
        self.game.traversable.add(p)
        self.step((self.a,{"type":"move","to":[x+1,y+1]}))
        self.assertEqual(self.a.pos,(x,y))
        self.assertEqual(self.game.orgs[0].stats["invalid_actions"],1)
        self.step((self.a,{"type":"move","to":p}))
        self.assertEqual(self.a.pos,(x,y))
        self.assertEqual(self.a.target,p)
        self.step()
        self.assertEqual(self.a.pos,p)
        self.assertIsNone(self.a.target)

    def test_contested_finite_and_empty_renewable(self):
        p = self.a.pos
        self.b.pos = self.c.pos = p
        ore = self.game.deposits[p] = Deposit("ore",80,5)
        others = self.a,self.b,self.c
        self.step(*[(w,{"type":"extract"}) for w in others])
        self.assertEqual(sum(w.stock["ore"] for w in others),5)
        self.assertEqual(ore.amount,0)
        self.assertTrue(any(e["kind"]=="contested" for e in self.game.events))
        biomass=self.game.deposits[p]=Deposit("biomass",100,0)
        self.step()
        self.assertGreater(biomass.amount,0)
        for _ in range(10):
            self.step()
        self.assertGreater(biomass.amount,1)

    def test_cargo_and_transfer(self):
        self.a.stock["ore"]=9
        self.b.stock["biomass"]=19
        self.step((self.a,{"type":"transfer","other":self.b.id,"resource":"ore","quantity":9}))
        self.assertEqual(self.b.stock["ore"],1)
        self.assertEqual(self.a.stock["ore"],8)
        self.step((self.a,{"type":"transfer","other":"hq","resource":"ore","quantity":4}))
        self.assertEqual(self.game.orgs[0].stock["ore"],4)
        self.assertEqual(self.a.stock["ore"],4)

    def test_bids_inventory_impact_and_cash_commitment(self):
        g = self.game
        a,b = self.a,self.b
        a.pos=b.pos=g.markets[0].pos
        self.assertGreater(g.quote(0,"ore","buy"),g.quote(0,"ore","sell"))
        initial = g.quote(0,"ore","sell")
        a.stock["ore"]=20
        self.step((a,{"type":"sell","resource":"ore"}))
        txn = g.orgs[0].transactions[-1]
        self.assertEqual(txn["quantity"],20)
        self.assertAlmostEqual(txn["price"],initial*(1-.18*20/46),places=4)
        self.assertLess(g.quote(0,"ore","sell"),initial)
        g.orgs[0].cash = 21
        self.step((a,{"type":"buy","resource":"ore"}),(b,{"type":"buy","resource":"crystals"}))
        self.assertGreaterEqual(g.orgs[0].cash,0)
        g.markets[0].stock["ore"]=153.7
        a.stock["ore"]=10
        b.stock.clear()
        b.stock["ore"]=10
        self.step((a,{"type":"sell","resource":"ore"}),(b,{"type":"sell","resource":"ore"}))
        self.assertEqual(a.stock["ore"]+b.stock["ore"],19)

    def test_liquidation_is_non_mutating_and_freight_matters(self):
        g = self.game
        a,c = self.a,self.c
        a.pos=c.pos=g.markets[0].pos
        a.stock["ore"]=20
        c.stock["ore"]=20
        g.markets[0].stock["ore"]=145
        before=g.markets[0].stock.copy()
        scores=g.scores()
        self.assertEqual(scores[0]["inventory"],scores[1]["inventory"])
        self.assertEqual(g.markets[0].stock,before)
        self.assertEqual(a.stock["ore"],20)
        self.assertGreater(scores[0]["inventory"],0)
        self.assertLess(scores[0]["inventory"],g.quote(0,"ore","sell")*5)

    def test_upgrade_build_cost_upkeep_repair(self):
        g=self.game
        self.step(org={0:{"type":"upgrade","worker":self.a.id,"upgrade":"cargo"}})
        self.assertEqual(g.capacity(self.a),30)
        self.assertAlmostEqual(g.orgs[0].cash,932)
        p=next(p for p in sorted(g.traversable) if p not in g.hub_at and p not in {o.hq for o in g.orgs})
        self.a.pos=p
        self.step(org={0:{"type":"construct","kind":"road","pos":p}})
        asset=next(iter(g.assets.values()))
        self.assertEqual(asset.work,3)
        for _ in range(3):
            self.step((self.a,{"type":"build","asset":asset.id}))
        self.assertEqual(asset.work,0)
        self.assertAlmostEqual(g.orgs[0].cash,839.85)
        asset.health=.5
        self.step((self.a,{"type":"repair","asset":asset.id}))
        self.assertAlmostEqual(asset.health,.72)
        self.assertAlmostEqual(g.orgs[0].cash,824.70)

    def test_trade_is_atomic_and_funds_are_checked(self):
        g=self.game
        self.c.pos=self.a.pos
        self.a.stock["ore"]=8
        self.step(org={0:{"type":"offer","peer":1,"pos":self.a.pos,"give":{"ore":5},"take":{"cash":20}}})
        offer=next(iter(g.offers))
        self.assertNotIn(offer,[x["id"] for x in g.observation(2)["offers"]])
        g.orgs[1].cash=0
        self.step(org={1:{"type":"accept","offer":offer,"worker":self.c.id}})
        self.assertEqual(self.a.stock["ore"],8)
        self.assertEqual(self.c.stock["ore"],0)
        g.orgs[1].cash=50
        self.step(org={1:{"type":"accept","offer":offer,"worker":self.c.id}})
        self.assertEqual(self.a.stock["ore"],3)
        self.assertEqual(self.c.stock["ore"],5)
        self.assertNotIn(offer,g.offers)

    def test_suspension_and_retirement_recovers(self):
        g=self.game
        g.orgs[0].cash=0
        self.step()
        self.assertTrue(g.orgs[0].suspended)
        self.assertEqual(g.orgs[0].obligations,3)
        self.step(org={0:{"type":"retire","worker":self.a.id}})
        self.assertFalse(g.orgs[0].suspended)
        self.assertNotIn(self.a.id,g.workers)
        self.assertGreater(g.orgs[0].cash,40)

    def test_partial_observability_and_staleness(self):
        g=self.game
        self.a.pos=(15,15)
        hidden = (15,15)
        g.deposits[hidden]=Deposit("ore",80,80)
        seen=g.observation(0)
        self.assertNotIn("regime",seen)
        self.assertNotIn(hidden,{tuple(t["pos"]) for t in g.observation(1)["map"]})
        self.a.pos=g.orgs[0].hq
        g.deposits[hidden].amount=40
        self.step()
        tile=next(t for t in g.observation(0)["map"] if tuple(t["pos"])==hidden)
        self.assertEqual(tile["seen"],0)
        self.assertEqual(tile["deposit"]["amount"],80)

    def test_exogenous_streams_under_different_actions(self):
        a,b = Frontier(Rules(turns=400),7),Frontier(Rules(turns=400),7)
        for _ in range(400):
            a.step({0:{"org":{"type":"hire"}}})
            b.step({})
            self.assertEqual(a.weather,b.weather)
            self.assertEqual(a.regime,b.regime)
            self.assertEqual(a.shocks,b.shocks)
        self.assertTrue(any(abs(w)>.02 for w in a.weather))

    def test_fuzz_json_actions_and_ordered_settlement(self):
        g=self.game
        alt=Frontier(g.rules,g.seed)
        malformed=[None,True,0,{},[],[[]],"",{"type":[]},{"type":"offer","give":[]}]
        for i in range(80):
            data={0:{"workers":{"0":malformed[i%9],str(self.a.id):{"type":"move","to":malformed[i%9]}},
                     "org":malformed[i%9]},1:{"org":{"type":"hire"}}}
            g.step(data)
            alt.step(dict(reversed(list(data.items()))))
            self.assertEqual(g.snapshot(),alt.snapshot())
            self.assertTrue(all(o.cash>=0 for o in g.orgs))


if __name__=="__main__":
    unittest.main()
