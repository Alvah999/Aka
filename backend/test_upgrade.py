import json,os,sqlite3,tempfile,time,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import app,creative,finance,local_ai,personal,prompts,teams,testing_db,worker
from local_ai import Draft,LocalOnly,Unavailable

class Base(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,AKA_DB=tmp.name+"/test.db",AKA_MEDIA_DIR=tmp.name,AKA_EXECUTION_MODE="test",
                       AKA_OWNER_TOKEN="unit",AKA_LOCAL_MODEL="m:1b")
        env.start()
        self.addCleanup(env.stop)
        testing_db.reset()
        self.c=TestClient(app.app,headers={"Authorization":"Bearer unit"})
    def mission(self,**data):
        return self.c.post("/api/missions",json={"brief":"new brand","team":"brand",**data}).json()["id"]
    def view(self,mid,**params):
        return self.c.get("/api/command",params={"selected":mid,**params}).json()
    def act(self,mid,action,code=200,**data):
        r=self.c.post(f"/api/missions/{mid}/{action}",json=data)
        self.assertEqual(r.status_code,code,r.text)
    def finish(self,mid,model):
        self.act(mid,"approve")
        worker.run_once(model)
        if self.view(mid)["active"]["status"]=="creative_approval":
            self.act(mid,"creative")
            worker.run_once(model)
        return self.view(mid)

class Model:
    """Scripted text per agent. Records the order of calls and every prompt."""
    def __init__(self,**texts):
        self.texts,self.calls,self.prompts=texts,[],[]
    def generate(self,model,instructions,context):
        name=context.rsplit("Таны үүрэг. ",1)[1].split(":")[0]
        self.calls.append(name)
        self.prompts.append(instructions+context)
        text=self.texts.get(name,"ноорог")
        return text.pop(0) if isinstance(text,list) else text

class Workflow(Base):
    def test_quick_mode(self):
        for key in teams.TEAMS:
            self.assertTrue(set(teams.QUICK[key])<=set(teams.TEAMS[key][1]))
            self.assertIn(len(teams.QUICK[key]),(4,5))
        model=Model(Сүлд="ЗАСВАР: Уянга — богиносго")
        s=self.finish(self.mission(quick=True),model)
        self.assertEqual(s["active"]["status"],"review")
        self.assertEqual(model.calls,teams.QUICK["brand"]) # No correction round in quick mode.
        self.assertTrue(s["quick"])
    def test_audit_corrects_once(self):
        audit="Дүгнэлт\nЗАСВАР: Уянга — богиносго\n**ЗАСВАР:** Нандин - өнгө нэм\nЗАСВАР: Хулан — гурав дахь\nТОВЧ: засна"
        model=Model(Сүлд=audit,Уянга=["эхний","зассан"])
        s=self.finish(self.mission(),model)
        self.assertEqual(model.calls,teams.ORDER+["Уянга","Нандин","Сүлд"])
        self.assertEqual(s["active"]["status"],"review")
        self.assertEqual(next(o for o in s["outputs"] if o["agent"]=="Уянга")["content"],"зассан")
        self.assertCountEqual([v["agent"] for v in s["versions"]],["Уянга","Нандин","Сүлд"])
        self.assertIn("богиносго",model.prompts[12])
        self.assertIn("эхний",model.prompts[12])
    def test_audit_ignores_unknown_names(self):
        text="ЗАСВАР: байхгүй\nЗАСВАР: Сүлд — өөрийгөө\nЗАСВАР: Арвижих — мөнгө шилжүүл\nЗАСВАР: Уянга —"
        self.assertEqual(prompts.corrections(text,{"Уянга":"","Сүлд":""}),[])
    def test_owner_changes(self):
        mid=self.mission(quick=True)
        self.act(mid,"changes",409,agent="Сондор",comment="too early")
        model=Model()
        self.act(mid,"approve")
        worker.run_once(model)
        self.act(mid,"changes",422,agent="Уянга",comment="not written yet")
        self.act(mid,"changes",422,agent="Сондор",comment="   ")
        self.act(mid,"changes",agent="Сондор",comment="илүү зоримог")
        worker.run_once(model)
        self.assertEqual(self.view(mid)["active"]["status"],"creative_approval") # The checkpoint still applies.
        self.act(mid,"creative")
        worker.run_once(model)
        model.calls.clear()
        self.act(mid,"changes",agent="Уянга",comment="илүү товч")
        worker.run_once(model)
        self.assertEqual(model.calls,["Уянга","Сүлд"])
        self.assertIn("илүү товч",model.prompts[-2])
        self.assertEqual(self.view(mid)["active"]["status"],"review")
        self.act(mid,"finalize")
        self.act(mid,"changes",409,agent="Уянга",comment="finished")
    def test_change_survives_stop(self):
        mid=self.mission(quick=True)
        self.finish(mid,Model())
        self.act(mid,"changes",agent="Уянга",comment="илүү товч")
        self.c.post("/api/control/stop")
        self.assertFalse(worker.run_once(Model()))
        self.c.post("/api/control/resume")
        self.act(mid,"approve")
        model=Model()
        worker.run_once(model)
        self.assertEqual(model.calls,["Уянга","Сүлд"])
    def test_delegated_correction(self):
        class Team:
            calls=[]
            def structured(self,instructions,data,schema,tokens):
                if "specialists" in data:return {"assignments":[{"agent":"Мишээл","task":"visual"}]}
                name=data["role"].split(" ")[0]
                self.calls.append((name,data.get("revision_request")))
                draft="ЗАСВАР: Мишээл — гэрэл нэм" if name=="Сүлд" else "draft"
                return dict(draft=draft,message="m",memory="n")
        mid=self.mission(team="film",autonomous=True)
        s=self.finish(mid,Team())
        self.assertEqual(s["active"]["status"],"review")
        self.assertEqual([n for n,_ in Team.calls],["Сондор","Мишээл","Сүлд","Мишээл","Сүлд"])
        self.assertEqual(Team.calls[3][1],"гэрэл нэм")
        self.assertEqual([n["position"] for n in s["notes"]],list(range(1,7)))
        self.act(mid,"changes",422,agent="Тэмүүлэн",comment="other team")
    def test_prompts_are_bounded_and_keep_the_brief(self):
        for brief in ("Товч даалгавар","Урт даалгавар "*285):
            long=("Маш урт ноорог үргэлжилнэ. "*300)+"\nТОВЧ: Гол шийдэл хадгалагдана."
            model=Model(**{n:long for n in teams.ORDER})
            self.finish(self.mission(brief=brief),model)
            self.assertEqual(len(model.calls),12)
            self.assertLessEqual(max(map(len,model.prompts)),prompts.LIMIT)
            self.assertTrue(all(brief in p for p in model.prompts))
            self.assertIn("Гол шийдэл хадгалагдана.",model.prompts[-1])
            # Everything before the newest draft repeats exactly, so Ollama can reuse it.
            shared=model.prompts[6].split("\n\nСүүлийн ноорог")[0]
            self.assertTrue(model.prompts[7].startswith(shared))
    def test_delegated_prompts_are_bounded(self):
        import delegation
        sizes=[]
        class Team:
            def structured(self,instructions,data,schema,tokens):
                sizes.append(len(instructions)+len(json.dumps(data,ensure_ascii=False)))
                return dict(draft="d",message="m",memory="n")
        names=["Сондор","Мишээл","Саруул","Анир","Сүлд"]
        plan=[dict(agent=n,task="т"*300) for n in names]
        history=[dict(sender=n,recipient="Сүлд",message="м"*320,memory="ж"*320) for n in names]
        for brief in ("б"*100,"б"*4000):
            for comment in (None,"к"*1000):
                delegation.collaborate(Team(),brief,plan,4,history,{n:"н о"*600 for n in names},comment)
        self.assertLessEqual(max(sizes),prompts.LIMIT,sizes)
    def test_attempt_limit_grows_only_with_owner_changes(self):
        mid=self.mission(quick=True)
        self.finish(mid,Model())
        with app.db() as c:
            for _ in range(30):c.execute("INSERT INTO audit(event,mission) VALUES('local_attempt',?)",(mid,))
        self.act(mid,"changes",agent="Уянга",comment="дахин")
        worker.run_once(Model())
        self.assertEqual(self.view(mid)["active"]["status"],"blocked")
    def test_incomplete_draft_is_marked(self):
        draft=Draft("тасарсан")
        draft.complete=False
        s=self.finish(self.mission(quick=True),Model(Уянга=draft))
        self.assertEqual({o["agent"]:o["complete"] for o in s["outputs"]}["Уянга"],0)
        self.assertEqual({o["agent"]:o["complete"] for o in s["outputs"]}["Сүлд"],1)
    def test_worker_survives_database_error(self):
        mid=self.mission(quick=True)
        self.act(mid,"approve")
        with app.db() as c:c.execute("UPDATE missions SET status='running'")
        outcomes=[sqlite3.OperationalError("locked"),False]
        stops=iter([False,False,True])
        with patch.object(worker,"run_once",side_effect=outcomes) as run,patch.object(worker.time,"sleep"):
            worker.loop(None,lambda:None,lambda:next(stops))
            self.assertEqual(run.call_count,2)
        self.assertEqual(self.view(mid)["active"]["status"],"blocked")

class Solo(Base):
    def test_one_agent(self):
        self.assertEqual(self.c.post("/api/missions",json={"brief":"short text","agent":"Nobody"}).status_code,422)
        mid=self.mission(agent="Уянга",autonomous=True)
        model=Model()
        s=self.finish(mid,model)
        self.assertEqual((model.calls,s["solo"],s["pool"],s["plan"]),(["Уянга","Сүлд"],"Уянга",["Уянга","Сүлд"],None))
        self.assertEqual(s["active"]["status"],"review")
        model=Model()
        self.finish(self.mission(agent="Сүлд"),model)
        self.assertEqual(model.calls,["Сүлд"])
    def test_office_shows_work_in_another_mission(self):
        first,second,seen=self.mission(quick=True),self.mission(quick=True),[]
        outer=self
        class Watching(Model):
            def generate(self,*args):
                seen.append(outer.view(second))
                return super().generate(*args)
        self.act(first,"approve")
        worker.run_once(Watching())
        self.assertEqual((seen[0]["working"]["mission"],seen[0]["working"]["agent"],seen[0]["progress"]),(first,"Тэмүүлэн",None))
        self.assertIsNone(self.view(second)["working"])
    def test_static_files_are_served(self):
        for path in ("style.css","shell.js","office.js","models.js","vendor/three.min.js"):
            self.assertEqual(TestClient(app.app).get("/static/"+path).status_code,200,path)

class Dashboard(Base):
    def test_unchanged_and_paging(self):
        mid=self.mission()
        with app.db() as c:
            for i in range(120):c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,'completed')",(f"x{i}","т"*900))
        first=self.view(mid)
        self.assertEqual((len(first["missions"]),first["total"],first["active"]["id"]),(50,121,mid))
        self.assertEqual(len(self.view(mid,limit=121)["missions"]),121)
        same=self.c.get("/api/command",params={"selected":mid,"version":first["version"]})
        self.assertEqual(same.json(),{"version":first["version"],"unchanged":True})
        self.assertLess(len(same.content),200)
        self.act(mid,"approve")
        self.assertEqual(self.view(mid,version=first["version"])["active"]["status"],"queued")
    def test_progress_only_while_running(self):
        mid=self.mission(quick=True)
        seen=[]
        outer=self
        class Watching(Model):
            def generate(self,*args):
                seen.append(outer.view(mid)["progress"]["agent"])
                return super().generate(*args)
        self.act(mid,"approve")
        worker.run_once(Watching())
        self.assertEqual(seen,["Тэмүүлэн","Тэнүүн","Сондор"])
        self.assertIsNone(self.view(mid)["progress"])
    def test_key_in_other_alphabet(self):
        r=TestClient(app.app).get("/api/agents",headers={"Authorization":"Bearer түлхүүр".encode()})
        self.assertEqual(r.status_code,401)
        with patch.dict(os.environ,AKA_OWNER_TOKEN="түлхүүр"):
            self.assertEqual(TestClient(app.app).get("/api/agents",headers={"Authorization":"Bearer түлхүүр".encode()}).status_code,200)

class Ollama(Base):
    def client(self,replies,models=("m:1b",)):
        client,bodies=LocalOnly(),[]
        def request(path,body=None):
            if path=="/api/tags":return {"models":[m if isinstance(m,dict) else {"name":m} for m in models]}
            bodies.append(body)
            content,reason=replies.pop(0)
            return {"done":True,"done_reason":reason,"message":{"content":content}}
        client.request=request
        return client,bodies
    def test_cloud_models_refused(self):
        remote={"name":"renamed:latest","remote_host":"https://ollama.com:443"}
        client,bodies=self.client([],("glm-4.6:cloud","gpt-oss:120b-cloud","X:Cloud",remote,"m:1b"))
        self.assertEqual(client.models(),["m:1b"])
        with patch.dict(os.environ,AKA_LOCAL_MODEL="glm-4.6:cloud"):
            self.assertRaises(Unavailable,client.generate,"glm-4.6:cloud","i","private text")
            self.assertRaises(Unavailable,client.structured,"i",{},{},10)
        self.assertEqual(bodies,[])
    def test_cut_draft_continues_once(self):
        client,bodies=self.client([("Эхлэл ","length"),("төгсгөл","stop")])
        draft=client.generate("m:1b","i","c")
        self.assertEqual((draft,draft.complete),("Эхлэл төгсгөл",True))
        self.assertEqual(bodies[1]["messages"][:2],bodies[0]["messages"])
        self.assertTrue(all(b["keep_alive"] for b in bodies))
        client,bodies=self.client([("a","length"),("b","length")])
        self.assertFalse(client.generate("m:1b","i","c").complete)
        self.assertEqual(len(bodies),2)
    def test_cut_json_retries_with_more_room(self):
        client,bodies=self.client([('{"a":',"length"),('{"a":1}',"stop")])
        self.assertEqual(client.structured("i",{},{},100),{"a":1})
        self.assertEqual([b["options"]["num_predict"] for b in bodies],[100,200])
        client,_=self.client([("bad","stop"),("bad","stop")])
        self.assertRaises(Unavailable,client.structured,"i",{},{},100)

class Fixes(Base):
    def test_interrupted_post_is_never_resent(self):
        with app.db() as c:c.execute("INSERT INTO social_jobs VALUES('k','2027-W01',?,'youtube','a','l','t','c','private',0,'d','sending','')",(int(time.time()),))
        with patch.object(personal,"scheduler"),TestClient(app.app):pass # Startup.
        with patch.object(personal.services,"deliver") as send:
            personal.tick(int(time.time())+1)
            send.assert_not_called()
        with app.db() as c:self.assertEqual(c.execute("SELECT state FROM social_jobs").fetchone()[0],"verify_before_retry")
    def test_amounts(self):
        for value,expected in ((1234.567,"1234.57"),(0.1+0.2,"0.30"),("1,234.5678","1234.57"),(-1000.0,"-1000.0"),("-2.0050","-2.01")):
            self.assertEqual(str(finance.money(value)),expected)
        self.assertRaises(ValueError,finance.money,"1.234")
    def test_routing(self):
        for brief,team in (("Үүнийг сайтар шалга","brand"),("Гэрээсээ ажиллах","brand"),("Киноа будааны сав","brand"),("аппарат","brand"),
                           ("сайт хийх","product"),("манай вебсайт","product"),("апп","product"),("гэрээний төсөл","business"),("гэрээ","business"),("богино кино","film")):
            self.assertEqual(teams.route(brief,"auto"),team,brief)
    def test_mongolian_glyphs(self):
        available=creative.fonts(40)
        for char in "өүӨҮ":
            self.assertTrue(any(creative.covers(f,char) for f in available),char)
            self.assertTrue(creative.covers(creative.runs(char,40)[0][0],char),char)
        self.assertEqual("".join(t for _,t in creative.runs("Өнгө 中文 үг",40)),"Өнгө 中文 үг")
        creative.card("lyrics","Өнгө","中文 | Pinyin | Өөр үг",0,1)
    def test_benchmark_report(self):
        import benchmark
        rows=benchmark.measure("m:1b",Model(Сүлд="Дүгнэлт\nТОВЧ: болно"))
        self.assertEqual([(r["status"],r["drafts"],r["cyrillic"]) for r in rows],[("review","5/5",100),("review","4/4",100)])
        self.assertIn("| m:1b | film |",benchmark.report(rows))
    def test_ollama_missing_message(self):
        import launch
        with patch("sys.argv",["launch.py"]),patch.object(LocalOnly,"models",side_effect=Unavailable):
            with self.assertRaises(SystemExit) as stop:launch.main()
        self.assertIn("Ollama is not running",str(stop.exception))

if __name__=="__main__":unittest.main()
