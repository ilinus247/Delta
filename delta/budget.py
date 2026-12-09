"""A failed or unacknowledged request continues to count at reserved maximum."""
from contextlib import contextmanager
from decimal import Decimal, ROUND_CEILING
import sqlite3

from .pricing import PRICES

UNIT = 1_000_000_000


def money(value):
    return int((Decimal(str(value))*UNIT).to_integral_value(rounding=ROUND_CEILING))


class BudgetExhausted(RuntimeError):
    pass


class Ledger:
    def __init__(self,path,global_cap,agent_cap,request_cap,authorized_generation=None,generation_agents=None):
        self.path,self.global_cap,self.agent_cap,self.request_cap = path,money(global_cap),money(agent_cap),request_cap
        self.authorized_generation = authorized_generation
        self.generation_cap = self.agent_cap*generation_agents if generation_agents else None
        with self.db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS requests (
                key TEXT PRIMARY KEY, agent TEXT, generation INTEGER, ceiling INTEGER,
                cost INTEGER, state TEXT, input INTEGER, output INTEGER
            )""")

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path,timeout=30)
        try:
            with db:
                yield db
        finally:
            db.close()

    def reserve(self,key,agent,generation,ceiling):
        if self.authorized_generation is not None and generation!=self.authorized_generation:
            raise BudgetExhausted("This research generation is outside the authorized scope")
        if type(ceiling) is not int or ceiling<0:
            raise ValueError("Invalid request reservation")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM requests WHERE key=?",(key,)).fetchone():
                return False
            total = db.execute("SELECT COALESCE(SUM(cost),0) FROM requests").fetchone()[0]
            used,count = db.execute("SELECT COALESCE(SUM(cost),0),COUNT(*) FROM requests WHERE agent=? AND generation=?",
                                    (agent,generation)).fetchone()
            generation_used = db.execute("SELECT COALESCE(SUM(cost),0) FROM requests WHERE generation=?",
                                         (generation,)).fetchone()[0]
            if (self.generation_cap is not None and generation_used+ceiling>self.generation_cap
                    or total+ceiling>self.global_cap or used+ceiling>self.agent_cap
                    or self.request_cap and count>=self.request_cap):
                raise BudgetExhausted("Request or spending cap reached")
            db.execute("INSERT INTO requests VALUES (?,?,?,?,?,?,NULL,NULL)",
                       (key,agent,generation,ceiling,ceiling,"reserved"))
            return True

    def reconcile(self,key,cost,input_tokens,output_tokens,state="settled"):
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT ceiling,state FROM requests WHERE key=?",(key,)).fetchone()
            if row is None or row[1]!="reserved":
                return
            if cost is None:
                cost = row[0]
            db.execute("UPDATE requests SET cost=?,state=?,input=?,output=? WHERE key=?",
                       (cost,state,input_tokens,output_tokens,key))
        if cost>row[0]:
            raise RuntimeError("Usage exceeded published model bound")

    def status(self, agent=None,generation=None):
        with self.db() as db:
            total = db.execute("SELECT COALESCE(SUM(cost),0) FROM requests").fetchone()[0]
            own,n,settled,unsettled = db.execute("""SELECT COALESCE(SUM(cost),0),COUNT(*),
                    COALESCE(SUM(CASE WHEN state='settled' THEN cost ELSE 0 END),0),
                    COALESCE(SUM(CASE WHEN state!='settled' THEN cost ELSE 0 END),0)
                    FROM requests WHERE agent=? AND generation=?""",
                               (agent,generation)).fetchone()
            generation_used = db.execute("SELECT COALESCE(SUM(cost),0) FROM requests WHERE generation=?",
                                         (generation,)).fetchone()[0]
        return dict(generation_used=generation_used/UNIT,
                    generation_remaining=(self.generation_cap-generation_used)/UNIT if self.generation_cap is not None else None,
                    global_used=total/UNIT,global_remaining=(self.global_cap-total)/UNIT,
                    used=own/UNIT,remaining=(self.agent_cap-own)/UNIT,requests=n,
                    settled=settled/UNIT,reserved_or_ambiguous=unsettled/UNIT)
