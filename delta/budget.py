"""A failed or unacknowledged request continues to count at reserved maximum."""
from contextlib import contextmanager
from decimal import Decimal, ROUND_CEILING
import sqlite3

# Nanodollars per token. Long-context rate ceilings where applicable.
PRICES = {
    "gpt-6-luna": (1_050_000, 200, 750),
    "gpt-6.1-terra": (1_050_000, 2000, 7500),
}
UNIT = 1_000_000_000


def money(value):
    return int((Decimal(str(value))*UNIT).to_integral_value(rounding=ROUND_CEILING))


class BudgetExhausted(RuntimeError):
    pass


class Ledger:
    def __init__(self,path,global_cap,agent_cap,request_cap):
        self.path,self.global_cap,self.agent_cap,self.request_cap = path,money(global_cap),money(agent_cap),request_cap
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
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM requests WHERE key=?",(key,)).fetchone():
                return False
            total = db.execute("SELECT COALESCE(SUM(cost),0) FROM requests").fetchone()[0]
            used,count = db.execute("SELECT COALESCE(SUM(cost),0),COUNT(*) FROM requests WHERE agent=? AND generation=?",
                                    (agent,generation)).fetchone()
            if (total+ceiling>self.global_cap or used+ceiling>self.agent_cap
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
            own,n = db.execute("SELECT COALESCE(SUM(cost),0),COUNT(*) FROM requests WHERE agent=? AND generation=?",
                               (agent,generation)).fetchone()
        return dict(global_used=total/UNIT,global_remaining=(self.global_cap-total)/UNIT,
                    used=own/UNIT,remaining=(self.agent_cap-own)/UNIT,requests=n)
