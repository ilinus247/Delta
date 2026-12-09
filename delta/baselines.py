"""Reference competitors. They use the same observation protocol as submissions."""
from heapq import heappop, heappush
from random import Random

from .frontier import RESOURCES, distance

NAMES = ("passive","random","greedy","conservative","expansion","biomass","ore","crystals","diversified","adaptive")


class Reference:
    def __init__(self, name="adaptive"):
        if name not in NAMES:
            raise ValueError(name)
        self.name = name

    def initialize(self, config, initial):
        self.random = Random(config["strategy_seed"])
        self.fleet = config["max_workers"]

    def act(self, o):
        if self.name=="passive":
            return {}
        tiles = {tuple(t["pos"]):t for t in o["map"]}
        markets = {tuple(m["pos"]):m for m in o["markets"]}
        deposits = [p for p,t in tiles.items() if t["deposit"] and t["deposit"]["amount"]>0]
        result = {}
        claims = {}
        for w in o["workers"]:
            if w["busy"]:
                continue
            p = tuple(w["pos"])
            stock = sum(w["stock"].values())
            next_tiles = self.neighbors(p,tiles,o["size"])
            if self.name=="random":
                choices = [{"type":"wait"},{"type":"scout"}]+[{"type":"move","to":n} for n in next_tiles]
                if p in deposits and stock<w["capacity"] and not o["suspended"]:
                    choices.append({"type":"extract"})
                if p in markets:
                    choices += [{"type":"sell","resource":r} for r,q in w["stock"].items() if q]
                    if stock<w["capacity"] and o["cash"]>20 and not o["suspended"]:
                        choices.append({"type":"buy","resource":"biomass","quantity":1})
                result[w["id"]] = self.random.choice(choices)
                continue
            best_r = max(RESOURCES,key=lambda r:w["stock"].get(r,0))
            nearest = min(markets,key=lambda m:distance(p,m))
            thresh = min(w["capacity"], 12 if self.name=="conservative" else w["capacity"]-2)
            if stock and (stock>=thresh or (p not in deposits and stock>=8) or o["suspended"] or o["remaining"]<distance(p,nearest)+7):
                if p in markets:
                    result[w["id"]] = {"type":"sell","resource":best_r}
                    continue
                target = max(markets, key=lambda m:markets[m]["bid"][best_r] / (4+distance(p,m)))
            elif o["suspended"]:
                if stock:
                    target = nearest
                else:
                    continue
            else:
                def merit(d):
                    dep = tiles[d]["deposit"]
                    r = dep["kind"]
                    market = min(markets,key=lambda m:distance(d,m))
                    road = distance(p,d)+distance(d,market)
                    value = markets[market]["bid"][r]*{"biomass":1,"ore":.9,"crystals":.65}[r]
                    if self.name=="greedy":
                        return value/(3+distance(p,d))
                    if self.name in RESOURCES:
                        value *= 3 if r==self.name else .6
                    if self.name=="conservative":
                        value *= 1.5 if r=="biomass" else .72
                    if self.name=="diversified":
                        value *= 1.85 if r==RESOURCES[(w["id"]-1)%3] else .7
                    if self.name=="adaptive":
                        value *= min(1,dep["amount"]/20) / (1+max(0,tiles[d]["risk"]))
                    crowd = claims.get(d,0)
                    return value/(5+road+2*crowd)

                target = max(deposits,key=merit) if deposits else None
                if target is not None and (distance(p,target)>8 or tiles[target]["seen"]<o["turn"]-15):
                    target = None
                if target is None:
                    if stock:
                        target = nearest
                        if target==p:
                            result[w["id"]] = {"type":"sell","resource":best_r}
                            continue
                    else:
                        target = min(next_tiles,key=lambda n:
                                     (tiles.get(n,{}).get("seen",-50),self.random.random()),default=p)
                else:
                    claims[target] = claims.get(target,0)+1
                    if target==p:
                        result[w["id"]] = {"type":"extract"}
                        continue
            step = self.path(p,target,tiles,o["size"])
            result[w["id"]] = {"type":"move","to":step} if step else {"type":"scout"}
        action = {"type":"wait"}
        if o["suspended"]:
            worker = next((w for w in o["workers"] if not w["busy"] and not sum(w["stock"].values())),None)
            if worker and len(o["workers"])>1:
                action = {"type":"retire","worker":worker["id"]}
        else:
            count = len(o["workers"])+len(o["hiring"])
            target = 13 if self.name=="expansion" else (6 if self.name=="adaptive" else 4)
            reserve = 350 if self.name=="expansion" else 800
            if self.name!="random" and o["remaining"]>75 and o["cash"]>reserve and count<min(target,self.fleet):
                action = {"type":"hire"}
        return {"workers":result,"org":action}

    @staticmethod
    def neighbors(pos,tiles,size):
        x,y = pos
        return [p for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))
                if 0<=p[0]<size and 0<=p[1]<size and tiles.get(p,{}).get("terrain")!="blocked"]

    def path(self,start,goal,tiles,size):
        if start==goal:
            return None
        seen = {start:0}
        queue = [(distance(start,goal),0,start,start)]
        while queue:
            _,cost,p,first = heappop(queue)
            if p==goal:
                return first
            if seen.get(p)!=cost:
                continue
            for n in self.neighbors(p,tiles,size):
                terrain = tiles.get(n,{}).get("terrain")
                v = cost+(2 if terrain=="rough" else 1 if terrain=="plain" else 1.55)
                if v<seen.get(n,float("inf")):
                    seen[n] = v
                    heappush(queue,(v+distance(n,goal),v,n,n if p==start else first))
        return None
