"""R17 INERT SQLAlchemy DBAPI: no SQLite, network, or filesystem DB access.

The only supported SQL is SELECT 1 and SELECT 42, on synthetic memory
values. DBAPI and cursor counters are process-local and NOT production proof.
"""
from __future__ import annotations
from threading import RLock
from sqlalchemy.dialects import registry
from sqlalchemy.engine.default import DefaultDialect
from sqlalchemy.pool import QueuePool

class InertDBError(Exception): pass
class InertOperationalError(InertDBError): pass

class Meter:
    def __init__(self):
        self.mu=RLock()
        self.opened=0
        self.active=0
        self.cursors=0
        self.executions=0
    def snapshot(self):
        with self.mu:
            return dict(opened=self.opened,active=self.active,
                        cursors=self.cursors,executions=self.executions)
METER=Meter()

class Cursor:
    description=(("inert_number",None,None,None,None,None,None),)
    rowcount=1
    arraysize=1
    def __init__(self, conn):
        self.conn=conn;self.closed=False;self.rows=[]
        with METER.mu:METER.cursors+=1
    def execute(self, statement, params=None):
        if self.closed or self.conn.closed:raise InertOperationalError("CLOSED")
        normalized=" ".join(statement.strip().upper().split())
        if normalized not in ("SELECT 1","SELECT 42","SELECT 42 AS INERT_NUMBER"):
            raise InertOperationalError("NON_SYNTHETIC_SQL_REFUSED")
        with METER.mu:METER.executions+=1
        self.rows=[(1 if normalized=="SELECT 1" else 42,)]
    def fetchone(self):
        if not self.rows:self.close();return None
        result=self.rows.pop(0)
        if not self.rows:self.close()
        return result
    def fetchall(self):
        out=self.rows[:];self.rows.clear();self.close();return out
    def fetchmany(self,size=None):return self.fetchall()
    def close(self):
        if not self.closed:
            self.closed=True
            with METER.mu:METER.cursors-=1

class Connection:
    def __init__(self):
        self.closed=False
        with METER.mu:
            METER.opened+=1
            METER.active+=1
    def cursor(self):
        if self.closed:raise InertOperationalError("CLOSED")
        return Cursor(self)
    def rollback(self):
        if self.closed:raise InertOperationalError("CLOSED")
    def commit(self):
        if self.closed:raise InertOperationalError("CLOSED")
    def close(self):
        if not self.closed:
            self.closed=True
            with METER.mu:METER.active-=1

class DBAPI:
    apilevel="2.0"
    threadsafety=2
    paramstyle="named"
    Error=InertDBError
    DatabaseError=InertDBError
    InterfaceError=InertDBError
    OperationalError=InertOperationalError
    @staticmethod
    def connect(*args,**kwargs):
        if args or kwargs:raise InertOperationalError("UNEXPECTED_CONNECT_TARGET")
        return Connection()

class InertDialect(DefaultDialect):
    name="r17inert"
    driver="inert"
    supports_statement_cache=True
    @classmethod
    def import_dbapi(cls):return DBAPI

registry.register("r17inert",__name__,"InertDialect")

def engine():
    from sqlalchemy import create_engine
    return create_engine("r17inert://",poolclass=QueuePool,pool_size=2,
                         max_overflow=0,pool_timeout=.2,pool_pre_ping=True)
