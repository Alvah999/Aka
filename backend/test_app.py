import os,tempfile,unittest
from fastapi.testclient import TestClient
import app
class TestFlow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        os.environ["AKA_DB"]=self.tmp.name+"/test.db"
        os.environ["AKA_OWNER_TOKEN"]="test-only"
        os.environ["AKA_EXECUTION_MODE"]="test"
        app.init()
        if os.getenv("AKA_DATABASE_URL"):
            with app.db() as c:
                c.execute("BEGIN IMMEDIATE")
                c.execute("DELETE FROM artifacts")
                c.execute("DELETE FROM audit")
                c.execute("DELETE FROM missions")
                c.execute("UPDATE controls SET stopped=0 WHERE id=1")
        self.c=TestClient(app.app)
        self.h={"Authorization":"Bearer test-only"}
    def tearDown(self): self.tmp.cleanup()
    def test_flow(self):
        self.assertEqual(self.c.get("/api/agents").status_code,401)
        self.assertEqual(len(self.c.get("/api/agents",headers=self.h).json()),33)
        m=self.c.post("/api/missions",json={"brief":"test mission"},headers=self.h).json()["id"]
        self.assertEqual(self.c.post("/api/missions/"+m+"/finalize",headers=self.h).status_code,409)
        self.assertEqual(self.c.post("/api/missions/"+m+"/approve",headers=self.h).status_code,200)
        self.c.post("/api/control/stop",headers=self.h)
        self.assertEqual(self.c.get("/api/missions",headers=self.h).json()[0]["status"],"paused")
        self.c.post("/api/control/resume",headers=self.h)
        self.assertEqual(self.c.get("/api/missions",headers=self.h).json()[0]["status"],"approval")
        self.assertGreaterEqual(len(self.c.get("/api/audit",headers=self.h).json()),3)

    def test_paid_execution_locked(self):
        os.environ["AKA_EXECUTION_MODE"]="disabled"
        m=self.c.post("/api/missions",json={"brief":"5,000,000 MNT clothing store"},headers=self.h).json()["id"]
        self.assertEqual(self.c.post("/api/missions/"+m+"/approve",headers=self.h).status_code,409)
        self.assertFalse(self.c.get("/api/control",headers=self.h).json()["paid_execution_enabled"])

    def test_local_workflow_checkpoint(self):
        from worker import run_once
        class TestProvider:
            def generate(self,model,instructions,context):return "test artifact"
        m=self.c.post("/api/missions",json={"brief":"5,000,000 MNT clothing store"},headers=self.h).json()["id"]
        self.c.post("/api/missions/"+m+"/approve",headers=self.h)
        run_once(TestProvider())
        self.assertEqual(self.c.get("/api/missions",headers=self.h).json()[0]["status"],"creative_approval")
        self.assertEqual(len(self.c.get("/api/missions/"+m+"/artifacts",headers=self.h).json()),5)
        self.assertEqual(self.c.post("/api/missions/"+m+"/creative",headers=self.h).status_code,200)
        run_once(TestProvider())
        self.assertEqual(len(self.c.get("/api/missions/"+m+"/artifacts",headers=self.h).json()),12)
        self.assertEqual(self.c.get("/api/missions",headers=self.h).json()[0]["status"],"review")

    def test_download_scope(self):
        m=self.c.post("/api/missions",json={"brief":"test artifact download"},headers=self.h).json()["id"]
        with app.db() as c:
            c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(m,"Тэмүүлэн","Монгол текст"))
            aid=c.execute("SELECT id FROM artifacts WHERE mission=? ORDER BY id DESC LIMIT 1",(m,)).fetchone()[0]
        path=f"/api/missions/{m}/artifacts/{aid}/download"
        self.assertEqual(self.c.get(path).status_code,401)
        r=self.c.get(path,headers=self.h)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.content.decode(),"Монгол текст")
        self.assertEqual(self.c.get(f"/api/missions/other/artifacts/{aid}/download",headers=self.h).status_code,404)
        self.assertEqual(self.c.get(f"/api/missions/{m}/report",headers=self.h).json()["artifact_kind"],"text_draft")

    def test_svg_export(self):
        m=self.c.post("/api/missions",json={"brief":"design brief"},headers=self.h).json()["id"]
        with app.db() as c:c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(m,"Тэнүүн","<script>alert(1)</script>"))
        r=self.c.get(f"/api/missions/{m}/brief.svg",headers=self.h)
        self.assertEqual(r.status_code,200)
        self.assertIn("&lt;script&gt;",r.text)
        self.assertNotIn("<script>",r.text)
