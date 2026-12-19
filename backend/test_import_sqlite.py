import os,tempfile,unittest
from pathlib import Path

@unittest.skipUnless(os.getenv("AKA_DATABASE_URL"), "PostgreSQL URL required")
class TestSqliteImport(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.source=str(Path(self.tmp.name)/"backup.db")
        self.url=os.environ["AKA_DATABASE_URL"]
        os.environ.pop("AKA_DATABASE_URL")
        os.environ["AKA_DB"]=self.source
        os.environ["AKA_OWNER_TOKEN"]="test-only"
        os.environ["AKA_EXECUTION_MODE"]="test"
        import app
        from worker import run_once
        from fastapi.testclient import TestClient
        app.init()
        client=TestClient(app.app)
        headers={"Authorization":"Bearer test-only"}
        mission=client.post("/api/missions",json={"brief":"synthetic sqlite import source"},headers=headers).json()["id"]
        self.assertEqual(client.post("/api/missions/"+mission+"/approve",headers=headers).status_code,200)
        class Provider:
            def generate(self,model,instructions,context):
                return "synthetic draft"
        run_once(Provider())
        self.assertEqual(client.post("/api/missions/"+mission+"/creative",headers=headers).status_code,200)
        run_once(Provider())
        self.assertEqual(client.post("/api/missions/"+mission+"/finalize",headers=headers).status_code,200)
        with app.db() as c:
            c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,?)",("running-mission","still running","running"))
            c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,?)",("queued-mission","still queued","queued"))
        self.mission=mission
        os.environ["AKA_DATABASE_URL"]=self.url
        app.init()
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("DELETE FROM artifacts")
            c.execute("DELETE FROM audit")
            c.execute("DELETE FROM missions")

    def tearDown(self):
        os.environ["AKA_DATABASE_URL"]=self.url
        self.tmp.cleanup()

    def test_import_copies_sqlite_and_blocks_in_flight_missions(self):
        from import_sqlite import import_sqlite
        from storage import db
        import_sqlite(self.source)
        with db() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM missions").fetchone()[0],3)
            self.assertEqual(c.execute("SELECT count(*) FROM artifacts").fetchone()[0],12)
            self.assertEqual(c.execute("SELECT count(*) FROM employee_profiles").fetchone()[0],33)
            self.assertEqual(c.execute("SELECT status FROM missions WHERE id=?",(self.mission,)).fetchone()[0],"completed")
            self.assertEqual(c.execute("SELECT status FROM missions WHERE id=?",("running-mission",)).fetchone()[0],"blocked")
            self.assertEqual(c.execute("SELECT status FROM missions WHERE id=?",("queued-mission",)).fetchone()[0],"blocked")
            self.assertEqual(c.execute("SELECT content FROM artifacts WHERE mission=? ORDER BY id LIMIT 1",(self.mission,)).fetchone()[0],"synthetic draft")
            max_artifact=c.execute("SELECT MAX(id) FROM artifacts").fetchone()[0]
            max_audit=c.execute("SELECT MAX(id) FROM audit").fetchone()[0]
            c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(self.mission,"Тэмүүлэн","post-import"))
            c.execute("INSERT INTO audit(event,mission) VALUES(?,?)",("post_import",self.mission))
            self.assertEqual(c.execute("SELECT MAX(id) FROM artifacts").fetchone()[0],max_artifact+1)
            self.assertEqual(c.execute("SELECT MAX(id) FROM audit").fetchone()[0],max_audit+1)
        with self.assertRaises(RuntimeError):
            import_sqlite(self.source)
