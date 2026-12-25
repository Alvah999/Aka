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

    def test_download_scope(self):
        m=self.c.post("/api/missions",json={"brief":"test artifact download"},headers=self.h).json()["id"]
        with app.db() as c:
            aid=c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(m,"Тэмүүлэн","Монгол текст")).lastrowid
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

    def test_routing_and_handoffs(self):
        from teams import TEAMS
        from worker import run_once
        from profiles import PROFILES
        self.assertEqual(set(PROFILES), {n for _,team in TEAMS.values() for n in team})
        self.assertEqual(self.c.get("/api/command").status_code,401)
        self.assertEqual(self.c.post("/api/missions",headers=self.h,json={"brief":"hello","team":"other"}).status_code,422)
        for key,brief in zip(TEAMS,["new brand","mobile app","кампанит ажил","видео хийх","packaging","sales proposal"]):
            calls=[]
            class Model:
                def generate(self,model,instructions,context):
                    calls.append(context)
                    return "draft output"
            mid=self.c.post("/api/missions",headers=self.h,json={"brief":brief,"team":"auto"}).json()["id"]
            def snapshot():
                return self.c.get("/api/command?selected="+mid,headers=self.h).json()
            def action(a):
                self.assertEqual(self.c.post("/api/missions/"+mid+"/"+a,headers=self.h).status_code,200)
            self.assertEqual(snapshot()["team"],key)
            action("approve")
            run_once(Model())
            if key!="business":
                self.assertEqual(snapshot()["active"]["status"],"creative_approval")
                self.assertEqual(snapshot()["outputs"][-1]["agent"],"Сондор")
                action("creative")
                run_once(Model())
            self.assertEqual([o["agent"] for o in snapshot()["outputs"]],TEAMS[key][1])
            self.assertIn("Тэмүүлэн: draft output",calls[-1])
            self.assertTrue(all(c.startswith(brief) for c in calls))
            action("finalize")

    def test_interrupt_and_retry(self):
        from worker import run_once, Unavailable
        mid=self.c.post("/api/missions",headers=self.h,json={"brief":"brief test","team":"film"}).json()["id"]
        def post(path):
            self.assertEqual(self.c.post("/api/"+path,headers=self.h).status_code,200)
        path="missions/"+mid+"/"
        post(path+"approve")
        class Interrupted:
            def generate(self,*args):
                post("control/stop")
                return "discard"
        run_once(Interrupted())
        post("control/resume")
        post(path+"approve")
        class Offline:
            def generate(self,*args):
                raise Unavailable()
        run_once(Offline())
        post(path+"retry")
        self.assertEqual(self.c.get("/api/"+path+"artifacts",headers=self.h).json(),[])
