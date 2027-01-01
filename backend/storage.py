"""Compatibility storage layer for the local prototype. PostgreSQL is the Compose default."""
import os,sqlite3
from contextlib import contextmanager
class Row(dict):
    def __getitem__(self,key):
        return list(self.values())[key] if isinstance(key,int) else super().__getitem__(key)
class Cursor:
    def __init__(self,c):self.c=c
    @property
    def rowcount(self):return self.c.rowcount
    def fetchone(self):
        r=self.c.fetchone()
        return Row(r) if r is not None else None
    def fetchall(self):return [Row(r) for r in self.c.fetchall()]
    def __iter__(self):return iter(self.fetchall())
class PG:
    def __init__(self,c):self.c=c
    def execute(self,sql,params=()):
        if sql=="BEGIN IMMEDIATE":
            return Cursor(self.c.execute("SELECT pg_advisory_xact_lock(712021)"))
        if sql=="BEGIN": # One consistent snapshot for reads, without blocking the worker.
            return Cursor(self.c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        if sql.startswith("INSERT OR IGNORE INTO "):
            sql=sql.replace("INSERT OR IGNORE INTO ","INSERT INTO ",1)+" ON CONFLICT DO NOTHING"
        sql=sql.replace("ORDER BY rowid","ORDER BY name").replace("?","%s")
        return Cursor(self.c.execute(sql,params))
    def executescript(self,sql):
        for stmt in sql.split(";"):
            if stmt.strip():self.execute(stmt.strip())
@contextmanager
def db():
    url=os.getenv("AKA_DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(url,row_factory=dict_row,connect_timeout=5) as c:
            yield PG(c)
    else:
        c=sqlite3.connect(os.getenv("AKA_DB","aka.db"),timeout=20)
        c.row_factory=sqlite3.Row
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:c.close()
