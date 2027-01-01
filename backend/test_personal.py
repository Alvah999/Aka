import io,os,time,tempfile,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import app,personal,finance,services,testing_db
from creative import timeline

class Personal(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,AKA_DB=tmp.name+"/test.db",AKA_MEDIA_DIR=tmp.name,
                       AKA_EXECUTION_MODE="test",AKA_OWNER_TOKEN="unit")
        env.start()
        self.addCleanup(env.stop)
        testing_db.reset()
        self.c=TestClient(app.app,headers={"Authorization":"Bearer unit"})
        self.base="/api/personal/"
        self.now=int(time.time())
    def post(self,path,**data):
        return self.c.post(self.base+path,json=data)
    def jobs(self):
        return self.c.get(self.base+"overview").json()["jobs"]
    def setup_job(self):
        key=self.c.post(self.base+"video",content=b"0000ftyp"+"demo".encode()).json()["digest"]
        return self.post("posts",digest=key,account="manual",platform="instagram",title="test",
                         caption="demo",due=self.now+600).json()["id"]
    def test_api_auth(self):
        self.assertEqual(TestClient(app.app).get(self.base+"overview").status_code,401)
        self.assertEqual(self.c.get(self.base+"inbox").status_code,409)
        personal.init()
    def test_weekly(self):
        a,b=self.setup_job(),self.setup_job()
        week=self.jobs()[0]["week"]
        self.assertEqual(self.post("approve",ids=[a,"unknown"],week=week).status_code,409)
        self.assertTrue(all(j["state"]=="draft" for j in self.jobs()))
        self.post("approve",ids=[a,b],week=week)
        self.post("cancel/"+b)
        personal.tick(self.now)
        self.assertIn("scheduled",[j["state"] for j in self.jobs()])
        personal.tick(self.now+610)
        self.assertEqual(set(j["state"] for j in self.jobs()),{"manual","cancelled"})
    def test_late(self):
        a=self.setup_job()
        self.post("approve",ids=[a],week=self.jobs()[0]["week"])
        personal.tick(self.now+2000)
        self.assertEqual(self.jobs()[0]["state"],"missed")
    def test_unknown_delivery_never_retries(self):
        a=self.setup_job()
        with app.db() as c:c.execute("UPDATE social_jobs SET account='test',platform='youtube'")
        self.post("approve",ids=[a],week=self.jobs()[0]["week"])
        with patch.object(services,"deliver",side_effect=TimeoutError) as send:
            personal.tick(self.now+650)
            personal.tick(self.now+660)
            self.assertEqual(send.call_count,1)
        self.assertEqual(self.jobs()[0]["state"],"verify_before_retry")
    def test_mail(self):
        data=dict(mid="a1",to="b@test.example",action="reply",body="Hello",account="owner")
        with patch.object(services,"identity",return_value=("owner","owner")),patch.object(services,"message",return_value=dict(to=data["to"],subject="test")),patch.object(services,"mail_action") as send:
            key=self.post("mail/review",**data).json()["key"]
            url="mail/approve/"+key
            self.assertEqual(self.post(url,**dict(data,body="edited")).status_code,409)
            send.assert_not_called()
            self.assertEqual(self.post(url,**data).status_code,200)
            self.assertEqual(self.post(url,**data).status_code,409)
            send.assert_called_once()
    def test_bank(self):
        data='2026-12-01,TDB,"1,200.50"\n2026-12-02,UBCab,-300\n'.encode()
        s=finance.summary(finance.rows(data),1,0,0,3,2)
        self.assertEqual(s["net"],"900.50")
        self.assertEqual(s["categories"]["Тээвэр"],"300")
        import openpyxl
        wb=openpyxl.Workbook()
        wb.active.append(["2026-01-02","test",500,None])
        wb.active.append(["2026-01-03","test",None,200])
        buf=io.BytesIO()
        wb.save(buf)
        self.assertEqual(finance.summary(finance.rows(buf.getvalue()),1,3,4,0,2)["net"],"300")
    def test_typed_entries(self):
        def add(kind,amount,day="2027-01-05",category="",note=""):
            return self.post("entries",kind=kind,amount=amount,day=day,category=category,note=note)
        def month(m="2027-01"):return self.c.get(self.base+"entries?month="+m).json()
        for bad in ("-5","0","abc","","1.234","1e5"):
            self.assertEqual(add("expense",bad).status_code,422,bad)
        self.assertEqual(add("expense","5",day="2027-02-30").status_code,422)
        add("income","1,500,000",category="Цалин")
        add("income","0.1")
        add("income","0.2",day="2027-01-31")
        key=add("expense","50 000",category="Хүнс",note="зах").json()["id"]
        add("expense","7",day="2027-02-01")
        s=month()
        self.assertEqual((s["incoming"],s["outgoing"],s["net"]),("1500000.3","50000","1450000.3"))
        self.assertEqual(s["income"],[{"name":"Цалин","amount":"1500000"},{"name":"Бусад","amount":"0.3"}])
        self.assertEqual(len(s["items"]),4)
        self.assertEqual(month("2027-02")["outgoing"],"7")
        self.assertEqual(self.post("entries/"+key+"/delete").status_code,200)
        self.assertEqual(self.post("entries/"+key+"/delete").status_code,404)
        self.assertEqual(month()["outgoing"],"0")
        self.assertEqual(self.c.get(self.base+"entries?month=2027-13").status_code,422)
        self.assertEqual(TestClient(app.app).get(self.base+"entries?month=2027-01").status_code,401)
    def test_savings(self):
        def add(kind,amount,day,category="Аялал"):
            return self.post("entries",kind=kind,amount=amount,day=day,category=category)
        def month(m):return self.c.get(self.base+"entries?month="+m).json()
        add("income","1000","2027-01-01","Цалин");add("expense","300","2027-01-02","Хүнс")
        key=add("saving","500","2026-12-10").json()["id"];add("saving","200.50","2027-01-10","")
        self.assertEqual(add("withdraw","501","2027-01-11").status_code,422)
        self.assertEqual(add("withdraw","1","2026-12-09").status_code,422)
        self.assertEqual(add("withdraw","1","2027-01-11","Машин").status_code,422)
        self.assertEqual(add("withdraw","100","2027-01-11").status_code,200)
        self.assertEqual(add("withdraw","450","2026-12-20").status_code,422)
        s=month("2027-01")
        self.assertEqual((s["incoming"],s["outgoing"],s["net"],s["savings"]["month"]),("1000","300","700","100.5"))
        self.assertEqual(s["savings"]["names"],[{"name":"Аялал","amount":"400"},{"name":"Бусад","amount":"200.5"}])
        self.assertEqual([m["total"] for m in s["savings"]["months"]],["0","0","0","0","500","600.5"])
        self.assertEqual(month("2026-11")["savings"]["names"],[])
        self.assertEqual(len(s["items"]),4)
        d=self.c.get(self.base+"dashboard?month=2027-01").json()
        self.assertEqual((d["months"][5]["income"],d["months"][5]["expense"],len(d["categories"])),("1000","300",1))
        self.assertEqual(self.post("entries/"+key+"/delete").status_code,200)
    def test_types(self):
        def types():return [(t["name"],t["hidden"]) for t in self.c.get(self.base+"entries?month=2027-01").json()["types"]]
        def choose(name,hidden,kind="expense"):return self.post("types",kind=kind,name=name,hidden=hidden).status_code
        def spend():return self.post("entries",kind="expense",amount="5",day="2027-01-02",category="Хүнс")
        spend();self.assertEqual(types(),[])
        for _ in range(2):self.assertEqual(choose("Хүнс",True),200)
        self.assertEqual(types(),[("Хүнс",True)])
        self.assertEqual(self.c.get(self.base+"entries?month=2027-01").json()["outgoing"],"5")
        spend();self.assertEqual(types(),[("Хүнс",False)])
        self.assertEqual(choose(" Кофе ",False),200);self.assertEqual(types(),[("Кофе",False),("Хүнс",False)])
        self.assertEqual((choose("  ",False),choose("a",True,"saving")),(422,422))
        self.assertEqual(TestClient(app.app).post(self.base+"types",json=dict(kind="expense",name="a",hidden=True)).status_code,401)
    def test_dashboard(self):
        def add(kind,amount,day,category=""):
            self.assertEqual(self.post("entries",kind=kind,amount=amount,day=day,category=category).status_code,200)
        add("income","900","2026-08-31");add("income","100.50","2026-09-01")
        add("income","1000","2027-02-28");add("expense","400","2027-01-31")
        for i in range(7):add("expense",str(10+i),"2027-02-10","c"+str(i))
        for i,state in enumerate(("approval","review","failed","running","completed")):
            with app.db() as c:c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,?)",(str(i),"brief",state))
        self.setup_job()
        with app.db() as c:
            for key,state,due in (("p1","missed",self.now-100),("p2","missed",self.now-9*86400),("p3","scheduled",self.now+9*86400)):
                c.execute("INSERT INTO social_jobs VALUES(?,'w',?,'youtube','a','l','t','c','private',0,'d',?,'')",(key,due,state))
        d=self.c.get(self.base+"dashboard?month=2027-02").json()
        self.assertEqual([m["month"] for m in d["months"]],["2026-09","2026-10","2026-11","2026-12","2027-01","2027-02"])
        self.assertEqual((d["months"][0]["income"],d["months"][4]["expense"],d["months"][5]["income"],d["months"][5]["expense"]),("100.5","400","1000","91"))
        self.assertEqual([c["name"] for c in d["categories"]],["c6","c5","c4","c3","c2","Бусад ангилал"])
        self.assertEqual(d["categories"][-1]["amount"],"21")
        self.assertEqual((d["missions"]["waiting_total"],d["missions"]["active"],d["missions"]["completed"],len(d["missions"]["waiting"])),(3,1,1,3))
        self.assertEqual((len(d["posts"]["upcoming"]),d["posts"]["drafts"],len(d["posts"]["problems"])),(1,1,1))
        self.assertEqual(self.c.get(self.base+"dashboard?month=0000-01").status_code,422)
        self.assertEqual(TestClient(app.app).get(self.base+"dashboard?month=2027-02").status_code,401)
    def test_lyrics(self):
        self.assertEqual(timeline("lyrics","[00:01.50] hello")[1][0],1.5)
        self.assertRaises(ValueError,timeline,"lyrics","untimed")

    def test_synced_bank(self):
        from pathlib import Path
        root=Path(os.environ["AKA_MEDIA_DIR"])
        (root/"statement.csv").write_text("date,memo,amount\n2026-12-25,coffee,-4000\n")
        with patch.dict(os.environ,AKA_EXECUTION_MODE="local",AKA_TDB_STATEMENTS=str(root)):
            r=self.c.get(self.base+"bank/tdb?date=1&description=2&amount=3")
            self.assertEqual(r.json()["net"],"-4000")
            self.assertNotIn("coffee",r.text)

    def test_youtube(self):
        post=dict(platform="youtube",account="channel-id",title="test",caption="demo",visibility="private",kids=0)
        from unittest.mock import Mock
        with patch.object(services,"enabled",return_value=True),patch.object(services,"identity",return_value=("channel-id","Demo")),patch.object(services,"api") as api:
            api.side_effect=[Mock(headers={"location":"https://www.googleapis.com/upload/example"}),Mock(json=lambda:{"status":{"privacyStatus":"private"},"id":"video"})]
            self.assertEqual(services.deliver(post,b"media"),("uploaded_private","video"))
            self.assertEqual(api.call_args_list[0].kwargs["json"]["status"]["privacyStatus"],"private")

    def test_tiktok(self):
        post=dict(platform="tiktok",account="user")
        with patch.object(services,"enabled",return_value=True),patch.object(services,"identity",return_value=("user","Demo")),patch.object(services,"api") as api,patch.object(services.httpx,"put") as put:
            api.return_value.json.return_value={"data":{"upload_url":"https://open-upload.tiktokapis.com/test","publish_id":"p"}}
            self.assertEqual(services.deliver(post,b"media"),("draft_uploaded","p"))
            self.assertEqual(put.call_args.kwargs["headers"]["Content-Range"],"bytes 0-4/5")
            api.return_value.json.return_value={"data":{"upload_url":"https://wrong.example/test","publish_id":"p"}}
            self.assertRaises(ValueError,services.deliver,post,b"media")
            put.assert_called_once()
