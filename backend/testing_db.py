"""Test helper. SQLite tests get a new file each time; PostgreSQL tests share one database."""
import os
import app
from import_sqlite import TABLES

def reset():
    app.init()
    app.personal.init()
    if not os.getenv("AKA_DATABASE_URL"):
        return
    if ":ci_test@127.0.0.1:" not in os.environ["AKA_DATABASE_URL"]:
        raise SystemExit("Refusing to clear a database that is not the CI test database")
    with app.db() as c:
        c.execute("BEGIN IMMEDIATE")
        for table in TABLES:
            if table not in ("employee_profiles","controls"):
                c.execute("DELETE FROM "+table)
        c.execute("DELETE FROM mission_progress")
        c.execute("UPDATE controls SET stopped=0 WHERE id=1")
