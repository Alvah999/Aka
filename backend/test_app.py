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
