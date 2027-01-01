"""Offline migration: stop both runtimes, back up SQLite, import into empty PostgreSQL."""
import os,sqlite3,sys
from pathlib import Path
from storage import db

TABLES={
    "missions":("id","brief","status","created"),
    "artifacts":("id","mission","agent","content"),
    "audit":("id","event","mission","created"),
    "employee_profiles":("name","role","department","instructions","enabled"),
    "controls":("id","stopped"),
    "mission_teams":("mission","team"),
    "delegations":("mission","plan"),
    "agent_notes":("mission","position","sender","recipient","message","memory"),
    "mission_options":("mission","quick"),
    "mission_solo":("mission","agent"),
    "revisions":("mission","position","agent","comment","source","done"),
    "artifact_meta":("artifact","complete","seconds"),
    "social_jobs":("id","week","due","platform","account","label","title","caption","visibility","kids","digest","state","receipt"),
    "cash_entries":("id","day","kind","amount","category","note","created"),
    "entry_types":("kind","name","hidden"),
}
SEEDED=("employee_profiles","controls")
# mail_reviews is left out on purpose: each row is a one-time permission that expires after five minutes.

def copy(source,c):
    """Copy every table into an empty target. Returns row counts per table."""
    for table in TABLES:
        if table not in SEEDED and c.execute("SELECT count(*) FROM "+table).fetchone()[0]:
            raise RuntimeError("Target must be empty: "+table)
    counts={}
    for table,cols in TABLES.items():
        if not source.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():
            continue
        if table in SEEDED:
            c.execute("DELETE FROM "+table)
        names=",".join(cols)
        marks=",".join("?" for _ in cols)
        counts[table]=0
        for row in source.execute("SELECT "+names+" FROM "+table):
            c.execute("INSERT INTO "+table+"("+names+") VALUES("+marks+")",tuple(row))
            counts[table]+=1
    # Nothing may start by itself on the new system. The owner approves again.
    c.execute("UPDATE missions SET status='blocked' WHERE status IN ('running','queued')")
    c.execute("UPDATE social_jobs SET state='verify_before_retry' WHERE state='sending'")
    c.execute("UPDATE social_jobs SET state='draft' WHERE state='scheduled'")
    return counts

def import_sqlite(path):
    if not os.getenv("AKA_DATABASE_URL"):
        raise SystemExit("AKA_DATABASE_URL required")
    import app # Importing the app creates every target table.
    app.init()
    source=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
    try:
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            counts=copy(source,c)
            for table in ("audit","artifacts"):
                c.execute("SELECT setval(pg_get_serial_sequence('"+table+"','id'),COALESCE(MAX(id),1),COUNT(*)>0) FROM "+table)
            return counts
    finally:
        source.close()

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("python import_sqlite.py PATH_TO_BACKUP_DB")
    for name,count in import_sqlite(sys.argv[1]).items():
        print(name,count)
    print("Scheduled posts return as drafts. Copy the media folder too, then approve them again.")
