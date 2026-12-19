"""Offline migration: stop both runtimes, back up SQLite, import into empty PostgreSQL."""
import os,sqlite3,sys
from storage import db

TABLES={"missions":("id","brief","status","created"),"artifacts":("id","mission","agent","content"),"audit":("id","event","mission","created"),"employee_profiles":("name","role","department","instructions","enabled"),"controls":("id","stopped")}

def import_sqlite(path):
    if not os.getenv("AKA_DATABASE_URL"):
        raise SystemExit("AKA_DATABASE_URL required")
    from app import init
    init()
    source=sqlite3.connect("file:"+path+"?mode=ro",uri=True)
    try:
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            for table in ("missions","artifacts","audit"):
                if c.execute("SELECT count(*) FROM "+table).fetchone()[0]:
                    raise RuntimeError("Target must be empty")
            for table,cols in TABLES.items():
                if not source.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():
                    continue
                if table in ("employee_profiles","controls"):
                    c.execute("DELETE FROM "+table)
                names=",".join(cols)
                for row in source.execute("SELECT "+names+" FROM "+table):
                    c.execute("INSERT INTO "+table+"("+names+") VALUES("+",".join("?" for _ in cols)+")",row)
            for table in ("audit","artifacts"):
                c.execute("SELECT setval(pg_get_serial_sequence('"+table+"','id'),COALESCE(MAX(id),1),COUNT(*)>0) FROM "+table)
            c.execute("UPDATE missions SET status='blocked' WHERE status IN ('running','queued')")
    finally:
        source.close()

if __name__=="__main__":
    import_sqlite(sys.argv[1])
