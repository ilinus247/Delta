"""Trusted implementation of The Frontier. Strategies consume copies of JSON data."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from hashlib import sha256
from math import exp, floor
from random import Random

VERSION = "frontier-1.0"
RESOURCES = ("biomass", "ore", "crystals")
REFERENCE = dict(zip(RESOURCES, (4, 9, 20)))
REGIMES = ((1, 1.6, 1.2), (.9, .6, .5), (1.8, .9, .8), (1, 1.3, 2), (1, .9, .9))
UPGRADES = ("cargo", "extraction", "mobility", "vision")
BUILDINGS = {
    "outpost": (180, 5, .5, 60),
    "facility": (250, 8, 1, 0),
    "road": (80, 3, .15, 0),
    "warehouse": (120, 4, .3, 100),
    "post": (350, 10, 1.5, 0),
}
Pos = tuple[int, int]


def stream(seed: int, name: str) -> Random:
    return Random(int.from_bytes(sha256(f"{seed}:{name}".encode()).digest()))


def clamp(value, low, high):
    return min(high, max(low, value))


@lru_cache(maxsize=16384)
def neighborhood(p: Pos, radius: int, size: int) -> tuple[Pos, ...]:
    x, y = p
    return tuple(
        (a, b)
        for a in range(max(0, x-radius), min(size, x+radius+1))
        for b in range(max(0, y-radius), min(size, y+radius+1))
        if abs(a-x) + abs(b-y) <= radius
    )


def distance(a: Pos, b: Pos) -> int:
    return abs(a[0]-b[0]) + abs(a[1]-b[1])


def allocate(requests: dict[int, int], available: int, seed: int) -> dict[int, int]:
    """Largest remainder, with a deterministic random tie-break over sorted identifiers."""
    total = sum(requests.values())
    if total <= available:
        return requests.copy()
    shares = {k: v*available//total for k, v in requests.items()}
    order = sorted(requests)
    Random(seed).shuffle(order)
    order.sort(key=lambda k: requests[k]*available % total, reverse=True)
    for k in order[:available-sum(shares.values())]:
        shares[k] += 1
    return shares


@dataclass(frozen=True)
class Rules:
    size: int = 32
    players: int = 4
    turns: int = 500
    cash: int = 1000
    workers: int = 3
    max_workers: int = 20
    cargo: int = 20
    hubs: int = 5
    clusters: int = 40
    worker_vision: int = 4
    hq_vision: int = 6
    upkeep: float = 1
    overhead: float = .1
    overhead_threshold: int = 5
    hire_cost: int = 150
    hire_turns: int = 4
    extraction: int = 4
    movement_turns: int = 1
    scenario: str = "mixed"

    def __post_init__(self):
        bounds = {
            "size": (12, 80), "players": (2, 4), "turns": (1, 3000), "cash": (0, 1000000),
            "workers": (1, 30), "max_workers": (1, 30), "cargo": (1, 100),
            "hubs": (1, 16), "clusters": (3, 300), "worker_vision": (1, 12),
            "hq_vision": (1, 14), "overhead_threshold": (1, 30), "hire_cost": (1, 10000),
            "hire_turns": (1, 100), "extraction": (1, 20), "movement_turns": (1, 10),
        }
        for name, (low, high) in bounds.items():
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"Invalid rule {name}")
        for name in ("upkeep", "overhead"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not 0 <= value <= 100:
                raise ValueError(f"Invalid rule {name}")
        if self.workers > self.max_workers or self.scenario not in {"mixed", "rugged", "volatile", "scarce"}:
            raise ValueError("Invalid fleet or scenario")


@dataclass
class Deposit:
    kind: str
    capacity: int
    amount: float


@dataclass
class Worker:
    id: int
    org: int
    pos: Pos
    stock: Counter = field(default_factory=Counter)
    equipment: Counter = field(default_factory=Counter)
    due: int = 0
    target: Pos | None = None
    scout_until: int = 0
    wear: float = 0
    last_action: str = "wait"


@dataclass
class Asset:
    id: int
    org: int
    pos: Pos
    kind: str
    work: int
    health: float = 1
    stock: Counter = field(default_factory=Counter)


@dataclass
class Market:
    pos: Pos
    stock: dict = field(default_factory=lambda: dict.fromkeys(RESOURCES, 80.0))
    demand: dict = field(default_factory=lambda: dict.fromkeys(RESOURCES, 1.0))
    pressure: dict = field(default_factory=lambda: dict.fromkeys(RESOURCES, 0.0))
    bias: dict = field(default_factory=dict)


@dataclass
class Organization:
    hq: Pos
    cash: float
    stock: Counter = field(default_factory=Counter)
    suspended: bool = False
    intel_until: int = 0
    obligations: float = 0
    hiring: list = field(default_factory=list)
    stats: Counter = field(default_factory=Counter)
    transactions: deque = field(default_factory=lambda: deque(maxlen=80))


class Frontier:
    def __init__(self, rules: Rules, seed: int):
        self.rules, self.seed, self.turn = rules, seed, 0
        self.rng = {name: stream(seed, name) for name in
                    ("terrain", "deposits", "weather", "discovery", "market", "regime", "shock")}
        self.events = []
        self.workers: dict[int, Worker] = {}
        self.assets: dict[int, Asset] = {}
        self.offers: dict[int, dict] = {}
        self.ids = 0
        self.regime = self.rng["regime"].randrange(len(REGIMES))
        self.weather = [0.0]*16
        self.shocks: list[dict] = []
        self.memory = [{} for _ in range(rules.players)]
        self.market_memory = [{} for _ in range(rules.players)]
        self.observation_cache = {}
        self._generate()

    def _id(self):
        self.ids += 1
        return self.ids

    def _generate(self):
        n, rng = self.rules.size, self.rng["terrain"]
        hqs = [(3, 3), (n-4, n-4), (3, n-4), (n-4, 3)][:self.rules.players]
        cells = [(x, y) for x in range(n) for y in range(n)]
        rugged = self.rules.scenario == "rugged"
        self.terrain = {}
        for pos in cells:
            roll = rng.random()
            self.terrain[pos] = "blocked" if roll < (.17 if rugged else .11) else (
                "rough" if roll < (.53 if rugged else .32) else "plain")
        # Keep a connected backbone with multiple paths and remove disconnected islands.
        for pos in cells:
            x, y = pos
            if x in (3, n//2, n-4) or y in (3, n//2, n-4):
                if self.terrain[pos] == "blocked":
                    self.terrain[pos] = "rough"
        self.traversable = set(hqs)
        queue = deque(hqs)
        while queue:
            for p in neighborhood(queue.popleft(), 1, n):
                if p not in self.traversable and self.terrain[p] != "blocked":
                    self.traversable.add(p)
                    queue.append(p)
        for p in self.terrain.keys() - self.traversable:
            self.terrain[p] = "blocked"
        candidates = sorted(self.traversable-set(hqs))
        hubs = []
        for origin in hqs + [(n//2, n//2)]:
            options = [p for p in neighborhood(origin, 3, n) if p in candidates and distance(p, origin) >= 2]
            if options:
                hubs.append(rng.choice(options))
                candidates.remove(hubs[-1])
            if len(hubs) == self.rules.hubs:
                break
        hubs += rng.sample(candidates, self.rules.hubs-len(hubs))
        self.markets = [
            Market(p, bias={r: self.rng["market"].uniform(.76, 1.28) for r in RESOURCES})
            for p in hubs
        ]
        self.hub_at = {m.pos: i for i, m in enumerate(self.markets)}
        self.orgs = [Organization(p, float(self.rules.cash)) for p in hqs]
        for org, pos in enumerate(hqs):
            for _ in range(self.rules.workers):
                worker = Worker(self._id(), org, pos)
                self.workers[worker.id] = worker
        self.deposits: dict[Pos, Deposit] = {}
        rng = self.rng["deposits"]
        candidates = sorted(self.traversable-set(hqs)-set(hubs))
        for i in range(self.rules.clusters):
            if i < len(hqs)*2:
                origin = hqs[i % len(hqs)]
                nearby = [p for p in neighborhood(origin, 5, n) if p in candidates and p not in self.deposits]
                kind = "biomass" if i < len(hqs) else "ore"
            else:
                nearby = candidates
                kind = rng.choices(RESOURCES, weights=(.53, .34, .13))[0]
            if not nearby:
                continue
            center = rng.choice(nearby)
            patches = [center]+rng.sample(list(neighborhood(center, 2, n)), 3)
            for p in patches[:rng.randint(1, 4)]:
                if p in self.deposits or p not in candidates:
                    continue
                capacity = rng.randint(*dict(zip(RESOURCES, ((100,250),(80,180),(25,75))))[kind])
                if self.rules.scenario == "scarce":
                    capacity = max(1, int(capacity*.62))
                self.deposits[p] = Deposit(kind, capacity, float(capacity))

    def event(self, kind, org=None, **fields):
        self.events.append(dict(turn=self.turn, kind=kind, org=org, **fields))

    def region(self, p):
        return 4*(p[1]*4//self.rules.size)+p[0]*4//self.rules.size

    def risk(self, p):
        return clamp(self.weather[self.region(p)] + sum(
            s["strength"] for s in self.shocks if s["type"] in ("storm", "disruption")
            and distance(p, s["pos"]) <= s["radius"]
        ), -.25, 1.5)

    def market_link(self, p, org=None):
        if p in self.hub_at:
            return self.hub_at[p], False
        for asset in self.assets.values():
            if asset.pos == p and asset.kind == "post" and asset.work == 0 and asset.health >= .4:
                return self.nearest_market(p), True
        return None

    def nearest_market(self, p):
        return min(range(len(self.markets)), key=lambda i: distance(p, self.markets[i].pos))

    def quote(self, i, resource, side, post=False):
        m = self.markets[i]
        inventory = exp(clamp(-.72*(m.stock[resource]/80-1), -.9, .65))
        mid = REFERENCE[resource]*clamp(m.demand[resource]*inventory*exp(m.pressure[resource]), .23, 3.7)
        return mid*((1.12 if post else 1.065) if side == "buy" else (.83 if post else .91))

    def capacity(self, worker):
        return self.rules.cargo + (0, 10, 16)[worker.equipment["cargo"]]

    def worker_view(self, w):
        return dict(id=w.id, pos=w.pos, stock=dict(w.stock), capacity=self.capacity(w),
                    equipment=dict(w.equipment), busy=max(0, w.due-self.turn),
                    activity="move" if w.target is not None else w.last_action,
                    destination=w.target, wear=round(w.wear, 3), scout_until=w.scout_until)

    def asset_view(self, a):
        return dict(id=a.id, org=a.org, pos=a.pos, kind=a.kind, work=a.work,
                    stock=dict(a.stock), health=round(a.health, 3), capacity=BUILDINGS[a.kind][3])

    def _market_view(self, i, detailed):
        m = self.markets[i]
        return dict(id=i, pos=m.pos, turn=self.turn,
                    bid={r: round(self.quote(i,r,"sell"), 3) for r in RESOURCES},
                    ask={r: round(self.quote(i,r,"buy"), 3) for r in RESOURCES},
                    inventory={r: int(m.stock[r]) for r in RESOURCES} if detailed else None)

    def observation(self, org):
        if org in self.observation_cache:
            return self.observation_cache[org]
        o, rules = self.orgs[org], self.rules
        workers = [w for w in self.workers.values() if w.org == org]
        assets = [a for a in self.assets.values() if a.org == org]
        visible = set(neighborhood(o.hq, rules.hq_vision, rules.size))
        precise = set()
        for w in workers:
            scan = w.scout_until > self.turn
            tiles = neighborhood(w.pos, rules.worker_vision + w.equipment["vision"] + 3*scan, rules.size)
            visible.update(tiles)
            if scan:
                precise.update(tiles)
        for a in assets:
            if a.kind == "outpost" and not a.work and a.health >= .4:
                visible.update(neighborhood(a.pos, 5, rules.size))
        memory = self.memory[org]
        for p in sorted(visible):
            d = self.deposits.get(p)
            memory[p] = dict(pos=p, terrain=self.terrain[p], seen=self.turn,
                             deposit=None if d is None else dict(
                                 kind=d.kind, amount=int(d.amount) if p in precise else 5*round(d.amount/5),
                                 capacity=d.capacity if p in precise else None),
                             risk=round(self.risk(p), 2 if p in precise else 1))
        markets = self.market_memory[org]
        for i, m in enumerate(self.markets):
            if i not in markets or m.pos in visible or o.intel_until > self.turn:
                markets[i] = self._market_view(i, m.pos in precise or o.intel_until > self.turn)
        result = dict(turn=self.turn, remaining=rules.turns-self.turn,
                      size=rules.size, org=org, hq=o.hq, cash=round(o.cash, 5),
                      hq_stock=dict(o.stock), suspended=o.suspended, obligations=round(o.obligations, 5),
                      workers=[self.worker_view(w) for w in workers], hiring=list(o.hiring),
                      assets=[self.asset_view(a) for a in assets],
                      opponents=[dict(id=w.id, org=w.org, pos=w.pos, activity="move" if w.target else w.last_action)
                                 for w in self.workers.values() if w.org != org and w.pos in visible],
                      visible_assets=[dict(id=a.id, org=a.org, pos=a.pos, kind=a.kind, work=a.work)
                                      for a in self.assets.values() if a.org != org and a.pos in visible],
                      map=list(memory.values()), markets=list(markets.values()),
                      offers=[dict(id=k, **v) for k,v in self.offers.items() if org in (v["org"],v["peer"])],
                      transactions=list(o.transactions))
        self.observation_cache[org] = result
        return result

    def charge(self, org, amount):
        o = self.orgs[org]
        if o.cash < amount:
            return False
        o.cash -= amount
        return True

    def _stock(self, org, identifier, pos):
        if identifier == "hq" and self.orgs[org].hq == pos:
            return self.orgs[org].stock, 80
        if type(identifier) is int:
            a = self.assets.get(identifier)
            if a and a.org == org and a.pos == pos and not a.work and BUILDINGS[a.kind][3]:
                return a.stock, BUILDINGS[a.kind][3]
            w = self.workers.get(identifier)
            if w and w.org == org and w.pos == pos and w.target is None and w.due <= self.turn:
                return w.stock, self.capacity(w)
        return None

    @staticmethod
    def _pos(value):
        if isinstance(value, (tuple, list)) and len(value) == 2 and all(type(x) is int for x in value):
            return tuple(value)
        return None

    @staticmethod
    def _quantity(value, limit=1000):
        return min(value, limit) if type(value) is int and value > 0 else 0

    @staticmethod
    def _resource(value):
        return isinstance(value, str) and value in RESOURCES

    def _org_action(self, org, a, starts):
        kind, o = a.get("type"), self.orgs[org]
        worker_id = a.get("worker")
        w = self.workers.get(worker_id) if type(worker_id) is int else None
        if kind == "hire" and not o.suspended:
            location = self._pos(a.get("pos",o.hq))
            eligible = location==o.hq or self._outpost(org,location)
            if eligible and sum(w.org == org for w in self.workers.values())+len(o.hiring) < self.rules.max_workers:
                if self.charge(org, self.rules.hire_cost):
                    o.hiring.append(dict(due=self.turn+self.rules.hire_turns,pos=location))
                    o.stats["investment"] += self.rules.hire_cost
                    self.event("hire", org)
                    return True
        elif kind == "retire" and w and w.org == org and w.target is None:
            if not sum(w.stock.values()):
                del self.workers[w.id]
                o.cash += self.rules.hire_cost*.32
                self.event("retire", org, pos=w.pos)
                return True
        elif kind == "upgrade" and not o.suspended and w and w.org == org and w.target is None:
            upgrade = a.get("upgrade")
            if (w.pos == o.hq or self._outpost(org,w.pos)) and upgrade in UPGRADES and w.equipment[upgrade] < 2:
                cost = 65+60*w.equipment[upgrade]
                if self.charge(org,cost):
                    w.equipment[upgrade] += 1
                    o.stats["investment"] += cost
                    return True
        elif kind == "construct" and not o.suspended:
            p, building = self._pos(a.get("pos")), a.get("kind")
            if (p in self.traversable and p not in self.hub_at and p not in {x.hq for x in self.orgs}
                    and isinstance(building,str) and building in BUILDINGS
                    and any(w.org == org and w.pos == p and w.target is None for w in self.workers.values())
                    and not any(x.pos == p for x in self.assets.values())):
                starts[p].append((org, building))
                return True
        elif kind == "liquidate":
            asset_id = a.get("asset")
            x = self.assets.get(asset_id) if type(asset_id) is int else None
            if x and x.org == org and not sum(x.stock.values()):
                o.cash += self._salvage(x)
                del self.assets[x.id]
                self.event("liquidate", org, pos=x.pos)
                return True
        elif kind == "intel" and self.charge(org, 12):
            o.intel_until = self.turn+9
            return True
        elif kind == "offer":
            peer, p = a.get("peer"), self._pos(a.get("pos"))
            give, take = a.get("give"), a.get("take")
            ttl = self._quantity(a.get("ttl",10),30)
            if (type(peer) is int and 0 <= peer < self.rules.players and peer != org
                    and p in self.traversable and ttl and self._bundle(give) and self._bundle(take)
                    and not set(give) & set(take)
                    and (set(give)|set(take)) != {"cash"}
                    and sum(v["org"] == org for v in self.offers.values()) < 12):
                self.offers[self._id()] = dict(org=org, peer=peer, pos=p, give=give.copy(),
                                               take=take.copy(), expires=self.turn+ttl)
                return True
        elif kind in ("accept", "reject"):
            offer_id = a.get("offer")
            offer = self.offers.get(offer_id) if type(offer_id) is int else None
            if offer and offer["peer"] == org and offer["expires"] >= self.turn:
                if kind == "reject":
                    del self.offers[offer_id]
                else:
                    return self._settle_offer(offer_id, a.get("worker"))
                return True
        return kind == "wait"

    @classmethod
    def _bundle(cls, bundle):
        return isinstance(bundle, dict) and bool(bundle) and all(
            (r == "cash" or cls._resource(r)) and cls._quantity(q) > 0 and cls._quantity(q) == q
            for r,q in bundle.items()
        )

    def _settle_offer(self, offer_id, target):
        v = self.offers[offer_id]
        p, left, right = v["pos"], v["org"], v["peer"]
        if type(target) is not int:
            return False
        b = self.workers.get(target)
        if not b or b.org != right or b.pos != p or b.target is not None:
            return False
        for a in self.workers.values():
            if a.org != left or a.pos != p or a.target is not None:
                continue
            pairs = [(a,b,v["give"],v["take"]), (b,a,v["take"],v["give"])]
            if any(
                any((self.orgs[s.org].cash if r == "cash" else s.stock[r]) < q for r,q in out.items())
                or sum(s.stock.values()) + sum(q for r,q in inc.items() if r != "cash")
                - sum(q for r,q in out.items() if r != "cash") > self.capacity(s)
                for s,_,out,inc in pairs
            ):
                continue
            for s,t,out,_ in pairs:
                for r,q in out.items():
                    if r == "cash":
                        self.orgs[s.org].cash -= q
                        self.orgs[t.org].cash += q
                    else:
                        s.stock[r] -= q
                        t.stock[r] += q
            del self.offers[offer_id]
            self.event("trade", left, peer=right, pos=p)
            for party in (left,right):
                self.orgs[party].transactions.append(dict(turn=self.turn, type="trade", offer=offer_id,
                                                           give=v["give"] if party==left else v["take"],
                                                           take=v["take"] if party==left else v["give"]))
            return True
        return False

    def _outpost(self, org, p):
        return any(a.org == org and a.pos == p and a.kind == "outpost" and not a.work and a.health >= .4
                   for a in self.assets.values())

    @staticmethod
    def _salvage(a):
        cost, labor, _, _ = BUILDINGS[a.kind]
        return cost*.28*a.health*(1-a.work/labor)

    def _priority(self, identifiers, name):
        ids = sorted(identifiers)
        stream(self.seed, f"{name}:{self.turn}").shuffle(ids)
        return ids

    def _move(self, actions):
        arrivals = Counter()
        for w in self.workers.values():
            arrivals[w.target if w.target is not None else w.pos] += 1
        for identifier,a in actions.items():
            w = self.workers[identifier]
            p = self._pos(a.get("to"))
            if a.get("type") == "move" and p in self.traversable and distance(p,w.pos) == 1:
                arrivals[p] += 1
        roads = {a.pos:a for a in self.assets.values() if a.kind=="road" and not a.work and a.health>=.4}
        for identifier in self._priority(actions,"movement"):
            a,w = actions[identifier],self.workers[identifier]
            if a.get("type") != "move":
                continue
            p = self._pos(a.get("to"))
            if p not in self.traversable or distance(p,w.pos) != 1:
                self.invalid(w.org)
                continue
            risk = max(0,self.risk(p))
            road = roads.get(p)
            toll = .22 if road and road.org != w.org else 0
            rough = self.terrain[p] == "rough"
            congestion = max(0,arrivals[p]-3)
            cost = (.14 if road else .25+.18*rough) + .11*congestion + .35*risk + toll
            o = self.orgs[w.org]
            # A suspended fleet may relocate to recover liquidity, at a deferred cost.
            if not self.charge(w.org,cost):
                if not o.suspended or toll:
                    self.invalid(w.org)
                    continue
                o.obligations += cost
            o.stats["movement_cost"] += cost
            if toll:
                self.orgs[road.org].cash += toll
                self.orgs[road.org].stats["toll_revenue"] += toll
            if road:
                o.stats["road_uses"] += 1
            delay = self.rules.movement_turns + int(rough and not road and not w.equipment["mobility"])
            delay += int(risk > (.68+.17*w.equipment["mobility"])) + int(congestion>=5)
            w.target,w.due = p,self.turn+delay
            w.wear = min(1,w.wear+.002*risk)

    def _extract(self, actions):
        groups = defaultdict(dict)
        facilities = [a for a in self.assets.values() if a.kind=="facility" and not a.work and a.health>=.4]
        for identifier,a in actions.items():
            if a.get("type") != "extract":
                continue
            w = self.workers[identifier]
            d = self.deposits.get(w.pos)
            if not d or self.orgs[w.org].suspended:
                self.invalid(w.org)
                continue
            difficulty = {"biomass":1, "ore":.94, "crystals":.65}[d.kind]
            if d.kind == "biomass":
                difficulty *= .52+.48*d.amount/d.capacity
            facility = any(x.org == w.org and distance(x.pos,w.pos)<=2 for x in facilities)
            power = (self.rules.extraction+1.55*w.equipment["extraction"]+.8*facility) * difficulty
            capacity = max(1,floor(power*clamp(1-.42*self.risk(w.pos)-.35*w.wear,.30,1.15)+.5))
            q = min(capacity,self.capacity(w)-sum(w.stock.values()))
            if q > 0:
                groups[w.pos][identifier] = q
                w.wear = min(1,w.wear+.0017)
        for p,requests in sorted(groups.items()):
            d = self.deposits[p]
            available = min(int(d.amount), max(1,self.rules.extraction*(2 if d.kind=="crystals" else 3)))
            allocated = allocate(requests,available,stream(self.seed,f"extract:{self.turn}:{p}").getrandbits(64))
            if len({self.workers[i].org for i in requests}) > 1:
                for org in {self.workers[i].org for i in requests}:
                    self.orgs[org].stats["contested_extractions"] += 1
                self.event("contested",pos=p,resource=d.kind,quantity=sum(allocated.values()))
            for identifier,q in allocated.items():
                w = self.workers[identifier]
                w.stock[d.kind] += q
                d.amount -= q
                self.orgs[w.org].stats[f"extracted_{d.kind}"] += q

    def _transfers(self, actions):
        # Inventory received in this phase cannot be forwarded in the same turn.
        outgoing = {}
        for i in actions:
            w = self.workers[i]
            outgoing[i] = w.stock.copy()
        for i in self._priority(actions,"transfer"):
            a,w = actions[i],self.workers[i]
            if a.get("type") != "transfer":
                continue
            other = self._stock(w.org,a.get("other"),w.pos)
            r, q = a.get("resource"), self._quantity(a.get("quantity",100))
            if not other or other[0] is w.stock or not self._resource(r) or not q:
                self.invalid(w.org)
                continue
            stock,cap = other
            if a.get("direction","give") == "take":
                if type(a.get("other")) is int and a["other"] in outgoing:
                    q = min(q, outgoing[a["other"]][r])
                q = min(q, stock[r], self.capacity(w)-sum(w.stock.values()))
                if type(a.get("other")) is int and a["other"] in outgoing:
                    outgoing[a["other"]][r] -= q
                stock[r] -= q
                w.stock[r] += q
            elif a.get("direction","give") == "give":
                q = min(q, outgoing[i][r], w.stock[r], cap-sum(stock.values()))
                outgoing[i][r] -= q
                stock[r] += q
                w.stock[r] -= q
            else:
                self.invalid(w.org)

    def _markets(self, actions):
        groups = defaultdict(dict)
        execution = {}
        cash_needed = Counter()
        for i,a in actions.items():
            side = a.get("type")
            if side not in ("buy","sell"):
                continue
            w,r = self.workers[i],a.get("resource")
            link = self.market_link(w.pos,w.org)
            q = self._quantity(a.get("quantity",100))
            if link is None or not self._resource(r) or not q or (side=="buy" and self.orgs[w.org].suspended):
                self.invalid(w.org)
                continue
            hub,post = link
            q = min(q, w.stock[r] if side=="sell" else self.capacity(w)-sum(w.stock.values()))
            q = min(q, 8 if post else 100)
            quote = self.quote(hub,r,side,post)
            groups[hub,r,side][i] = q
            execution[i] = quote
            if side=="buy":
                cash_needed[w.org] += q*quote*1.18
        budget_scale = {org:min(1,self.orgs[org].cash/cost) for org,cost in cash_needed.items() if cost}
        for (hub,r,side),requests in sorted(groups.items()):
            m = self.markets[hub]
            if side=="buy":
                requests = {
                    i:floor(q*budget_scale.get(self.workers[i].org,0)) for i,q in requests.items()
                }
            capacity = max(0,min(46 if side=="sell" else 34,
                                 int(155-m.stock[r]) if side=="sell" else int(m.stock[r])))
            amounts = allocate(requests,capacity,stream(self.seed,f"market:{self.turn}:{hub}:{r}:{side}").getrandbits(64))
            volume = sum(amounts.values())
            for i,q in amounts.items():
                if not q:
                    continue
                w = self.workers[i]
                o = self.orgs[w.org]
                direction = 1 if side=="sell" else -1
                price = execution[i]*(1-direction*.18*volume/max(1,capacity))
                w.stock[r] -= direction*q
                o.cash += direction*q*price
                o.stats["revenue" if direction==1 else "purchases"] += q*price
                o.stats["market_units"] += q
                transaction = dict(turn=self.turn, side=side, market=hub, resource=r, quantity=q,
                                   price=round(price,5), worker=i, pos=w.pos)
                o.transactions.append(transaction)
                self.event("market",w.org,**{k:v for k,v in transaction.items() if k!="turn"})
            m.pressure[r] = clamp(m.pressure[r] + (.0018*volume if side=="buy" else -.0018*volume), -.25,.25)
        # Both sides clear against the opening book. Apply net inventory changes afterward.
        for e in self.events:
            if e["kind"] == "market":
                self.markets[e["market"]].stock[e["resource"]] += e["quantity"]*(1 if e["side"]=="sell" else -1)

    def _labor(self, actions):
        for i in self._priority(actions,"labor"):
            a,w = actions[i],self.workers[i]
            kind = a.get("type")
            if kind=="scout":
                w.scout_until = self.turn+4
            elif kind in ("build","repair"):
                identifier = a.get("asset")
                asset = self.assets.get(identifier) if type(identifier) is int else None
                if self.orgs[w.org].suspended:
                    self.invalid(w.org)
                elif kind=="repair" and identifier is None and (
                    w.pos==self.orgs[w.org].hq or self._outpost(w.org,w.pos)
                ) and w.wear>0 and self.charge(w.org,8):
                    w.wear = max(0,w.wear-.4)
                    self.orgs[w.org].stats["repairs"] += 8
                elif asset and asset.org==w.org and asset.pos==w.pos:
                    if kind=="build" and asset.work:
                        asset.work -= 1
                        if not asset.work:
                            self.event("built",w.org,pos=w.pos,asset=asset.kind)
                    elif kind=="repair" and not asset.work and asset.health<1 and self.charge(w.org,12):
                        asset.health = min(1,asset.health+.22)
                        self.orgs[w.org].stats["repairs"] += 12
                    else:
                        self.invalid(w.org)
                else:
                    self.invalid(w.org)

    def invalid(self, org):
        self.orgs[org].stats["invalid_actions"] += 1

    def _upkeep(self):
        for org,o in enumerate(self.orgs):
            fleet = [w for w in self.workers.values() if w.org==org]
            active = len(fleet)
            rate = .2 if o.suspended else 1
            upkeep = rate*(active*self.rules.upkeep
                           + self.rules.overhead*max(0,active-self.rules.overhead_threshold)**2
                           + sum(BUILDINGS[a.kind][2] for a in self.assets.values()
                                 if a.org==org and not a.work))
            o.stats["peak_fleet"] = max(o.stats["peak_fleet"],active)
            o.stats["worker_turns"] += active
            payment = min(o.cash,upkeep+o.obligations)
            o.cash -= payment
            o.stats["operating_cost"] += payment
            o.obligations = max(0,o.obligations+upkeep-payment)
            suspended = o.obligations > .00001 or (o.suspended and o.cash < max(3,upkeep*2))
            if suspended != o.suspended:
                self.event("suspended" if suspended else "recovered",org)
            o.suspended = suspended
            o.stats["suspended_turns"] += int(suspended)
            for hire in o.hiring[:]:
                if hire["due"] <= self.turn+1:
                    location = hire["pos"] if self._outpost(org,hire["pos"]) else o.hq
                    w = Worker(self._id(),org,location)
                    self.workers[w.id] = w
                    o.hiring.remove(hire)

    def _dynamics(self):
        rng = self.rng["regime"]
        volatile = self.rules.scenario=="volatile"
        if rng.random() < 1/(37 if volatile else 60):
            self.regime = rng.choice([i for i in range(len(REGIMES)) if i!=self.regime])
            self.event("regime", regime=self.regime)
        weather = self.rng["weather"]
        prior = self.weather[:]
        common = weather.gauss(0,.035)
        for i in range(16):
            adjacent = [j for j in (i-4,i+4,i-1,i+1) if 0<=j<16
                        and abs(j//4-i//4)+abs(j%4-i%4)==1]
            self.weather[i] = clamp(.86*prior[i]+.085*sum(prior[j] for j in adjacent)/len(adjacent)
                                    +common+weather.gauss(0,.045),-.25,.65)
        self.shocks = [s for s in self.shocks if s["until"]>self.turn]
        rng = self.rng["shock"]
        if rng.random()<(.085 if volatile else .047):
            kind = rng.choice(("storm","disruption","shortage","demand"))
            pos = (rng.randrange(self.rules.size),rng.randrange(self.rules.size))
            shock = dict(type=kind,pos=pos,radius=rng.randint(4,10),strength=rng.uniform(.24,.95),
                         until=self.turn+rng.randint(4,16),resource=rng.choice(RESOURCES))
            self.shocks.append(shock)
            self.event("shock",**shock)
            if kind=="storm":
                for a in self.assets.values():
                    if distance(a.pos,pos)<=shock["radius"]:
                        a.health = max(.1,a.health-.4*shock["strength"])
        rng = self.rng["discovery"]
        if rng.random()<.027:
            p = (rng.randrange(self.rules.size),rng.randrange(self.rules.size))
            if p in self.traversable and p not in self.deposits and p not in self.hub_at:
                capacity = rng.randint(20,55)
                self.deposits[p] = Deposit("crystals",capacity,float(capacity))
                self.event("discovery",pos=p,resource="crystals")
        for p,d in self.deposits.items():
            if d.kind=="biomass":
                growth = .075*d.amount*(1-d.amount/d.capacity)+.16
                d.amount = min(d.capacity,d.amount+growth*clamp(1-.52*self.risk(p),.15,1.2))
        rng = self.rng["market"]
        stocks = [m.stock.copy() for m in self.markets]
        for i,m in enumerate(self.markets):
            for ri,r in enumerate(RESOURCES):
                exogenous = REGIMES[self.regime][ri]*m.bias[r]
                shock_stock = 0
                for s in self.shocks:
                    if distance(s["pos"],m.pos)<=s["radius"] and s["resource"]==r:
                        if s["type"]=="demand":
                            exogenous *= 1+s["strength"]
                        elif s["type"]=="shortage":
                            shock_stock += s["strength"]*3
                demand = .88*m.demand[r]+.12*exogenous+rng.gauss(0,(.018,.031,.066)[ri])
                m.demand[r] = clamp(demand,.35,2.8)
                shipments = sum((stocks[j][r]-stocks[i][r])*.035/(1+distance(m.pos,n.pos)/10)
                                for j,n in enumerate(self.markets) if j!=i)
                urban = sum(.13 for a in self.assets.values()
                            if not a.work and a.kind in ("facility","post") and distance(a.pos,m.pos)<=5)
                m.stock[r] = clamp(m.stock[r]+.065*(80-m.stock[r])+shipments
                                   -1.5*(m.demand[r]-1)-shock_stock-urban,0,155)
                m.pressure[r] *= .83

    def step(self, submissions):
        if self.turn>=self.rules.turns:
            raise ValueError("Match is complete")
        self.events = []
        starts = defaultdict(list)
        actions, trade_actions = {}, {}
        existing_offers = set(self.offers)
        # Canonical organization order for private commitments. Contested assets and
        # shared settlement use independent deterministic lotteries.
        for org in range(self.rules.players):
            packet = submissions.get(org,{})
            if not isinstance(packet,dict):
                self.invalid(org)
                continue
            decision = packet.get("org",{"type":"wait"})
            if isinstance(decision,dict) and decision.get("type") == "accept":
                if type(decision.get("offer")) is int and decision["offer"] in existing_offers:
                    trade_actions[org] = decision
                else:
                    self.invalid(org)
            elif not isinstance(decision,dict) or not self._org_action(org,decision,starts):
                self.invalid(org)
            worker_actions = packet.get("workers",{})
            if not isinstance(worker_actions,dict):
                self.invalid(org)
                continue
            for k,a in worker_actions.items():
                if type(k) is int:
                    i = k
                elif isinstance(k,str) and k.isascii() and k.isdigit() and len(k)<10:
                    i = int(k)
                else:
                    i = -1
                w = self.workers.get(i)
                if (not w or w.org!=org or w.target is not None or w.due>self.turn or i in actions
                        or not isinstance(a,dict) or a.get("type") not in
                        ("move","extract","sell","buy","transfer","scout","build","repair","wait")):
                    self.invalid(org)
                    continue
                actions[i] = a
        for p,claims in sorted(starts.items()):
            claim = dict(claims)
            for org in self._priority(claim,f"construction:{p}"):
                building = claim[org]
                cost,labor,_,_ = BUILDINGS[building]
                if self.charge(org,cost):
                    asset = Asset(self._id(),org,p,building,labor)
                    self.assets[asset.id] = asset
                    self.orgs[org].stats["investment"] += cost
                    self.event("construction",org,pos=p,asset=building)
                    break
                self.invalid(org)
        for w in self.workers.values():
            w.last_action = actions.get(w.id,{}).get("type","wait")
        self._move(actions)
        self._extract(actions)
        self._transfers(actions)
        self._markets(actions)
        for org in self._priority(trade_actions,"trade"):
            if not self._org_action(org,trade_actions[org],starts):
                self.invalid(org)
        self._labor(actions)
        self._upkeep()
        self._dynamics()
        self.turn += 1
        self.offers = {i:v for i,v in self.offers.items() if v["expires"]>=self.turn}
        for w in self.workers.values():
            if w.target is not None and w.due<=self.turn:
                w.pos,w.target = w.target,None
        self.observation_cache.clear()

    def scores(self):
        # Simultaneous terminal clearing with freight and a pro-rata fractional fill.
        lots = defaultdict(list)
        results = [dict(cash=o.cash, inventory=0., workers=0., infrastructure=0.,
                        obligations=o.obligations) for o in self.orgs]
        inventories = [(i,o.hq,o.stock) for i,o in enumerate(self.orgs)]
        for w in self.workers.values():
            results[w.org]["workers"] += self.rules.hire_cost*.32*(1-.5*w.wear)
            inventories.append((w.org,w.pos,w.stock))
        for a in self.assets.values():
            results[a.org]["infrastructure"] += self._salvage(a)
            inventories.append((a.org,a.pos,a.stock))
        for org,o in enumerate(self.orgs):
            results[org]["workers"] += len(o.hiring)*self.rules.hire_cost*.20
        for org,p,stock in inventories:
            hub = self.nearest_market(p)
            freight = .18*distance(p,self.markets[hub].pos)
            for r,q in stock.items():
                if q and self.quote(hub,r,"sell")*.73>freight:
                    lots[hub,r].append((org,q,freight))
        for (hub,r),entry in sorted(lots.items()):
            liquidity = max(0,min(46,155-self.markets[hub].stock[r]))
            total = sum(q for _,q,_ in entry)
            ratio = min(1,liquidity/total)
            price = self.quote(hub,r,"sell")*.9*(1-.18*min(1,total/max(liquidity,1)))
            for org,q,freight in entry:
                results[org]["inventory"] += q*ratio*max(0,price-freight)
        for result in results:
            result["net_worth"] = sum(result[k] for k in ("cash","inventory","workers","infrastructure"))-result["obligations"]
        return results

    def snapshot(self, initial=False):
        state = dict(turn=self.turn, size=self.rules.size, regime=self.regime, weather=self.weather[:],
                     shocks=self.shocks[:], events=self.events[:], scores=self.scores(),
                     organizations=[dict(hq=o.hq,cash=o.cash,suspended=o.suspended,
                                         stats=dict(o.stats)) for o in self.orgs],
                     workers=[dict(org=w.org,**self.worker_view(w)) for w in self.workers.values()],
                     assets=[self.asset_view(a) for a in self.assets.values()],
                     deposits=[dict(pos=p,**asdict(d)) for p,d in sorted(self.deposits.items())],
                     markets=[self._market_view(i,True) for i in range(len(self.markets))])
        if initial:
            state["terrain"] = [self.terrain[x,y] for y in range(self.rules.size) for x in range(self.rules.size)]
        return state
