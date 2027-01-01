"""The copy logic runs on SQLite everywhere. CI also imports into real PostgreSQL."""
import os,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import app,testing_db
from import_sqlite import TABLES,copy,import_sqlite

def fill(path):
    with patch.dict(os.environ,AKA_DB=path):
        os.environ.pop("AKA_DATABASE_URL",None)
        app.init()
        app.personal.init()
        with app.db() as c:
            for mid,status in (("m1","completed"),("m2","running"),("m3","queued")):
                c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,?)",(mid,"brief",status))
                c.execute("INSERT INTO mission_teams VALUES(?,?)",(mid,"film"))
            c.execute("INSERT INTO artifacts(id,mission,agent,content) VALUES(7,'m1','Сондор','Ноорог')")
            c.execute("INSERT INTO artifact_meta VALUES(7,0,12)")
            c.execute("INSERT INTO audit(event,mission) VALUES('approved','m1')")
            c.execute("INSERT INTO mission_options VALUES('m1',1)")
            c.execute("INSERT INTO mission_solo VALUES('m2','Уянга')")
            c.execute("INSERT INTO delegations VALUES('m1','[]')")
            c.execute("INSERT INTO agent_notes VALUES('m1',1,'a','b','message','memory')")
            c.execute("INSERT INTO revisions VALUES('m1',1,'Сондор','comment','owner',1)")
            c.execute("INSERT INTO cash_entries VALUES('e1','2027-01-01','income',5000000,'Цалин','',1)")
            c.execute("INSERT INTO entry_types VALUES('expense','Хүнс',1)")
            for key,state in (("s1","scheduled"),("s2","sending"),("s3","manual")):
                c.execute("INSERT INTO social_jobs VALUES(?,'2027-W01',1,'youtube','a','l','t','c','private',0,'d',?,'')",(key,state))

class Import(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source=str(Path(tmp.name)/"old дата #1.db") # Spaces, Cyrillic and # must work in the path.
        self.target=str(Path(tmp.name)/"new.db")
        fill(self.source)
    def check(self,c,counts):
        self.assertEqual(set(counts),set(TABLES))
        for table in TABLES:
            self.assertGreater(counts[table],0,table)
            self.assertEqual(c.execute("SELECT count(*) FROM "+table).fetchone()[0],counts[table],table)
        self.assertEqual({r["id"]:r["status"] for r in c.execute("SELECT id,status FROM missions")},{"m1":"completed","m2":"blocked","m3":"blocked"})
        self.assertEqual({r["id"]:r["state"] for r in c.execute("SELECT id,state FROM social_jobs")},{"s1":"draft","s2":"verify_before_retry","s3":"manual"})
        self.assertEqual(app.team_for(c,"m1"),"film")
    def test_copy(self):
        with patch.dict(os.environ,AKA_DB=self.target):
            os.environ.pop("AKA_DATABASE_URL",None)
            app.init()
            app.personal.init()
            source=sqlite3.connect(self.source)
            self.addCleanup(source.close)
            with app.db() as c:self.check(c,copy(source,c))
            with app.db() as c,self.assertRaises(RuntimeError):copy(source,c)
    @unittest.skipUnless(os.getenv("AKA_DATABASE_URL"),"PostgreSQL URL required")
    def test_postgres(self):
        testing_db.reset()
        self.addCleanup(testing_db.reset)
        counts=import_sqlite(self.source)
        with app.db() as c:
            self.check(c,counts)
            c.execute("INSERT INTO artifacts(mission,agent,content) VALUES('m1','Сүлд','after import')")
            self.assertEqual(c.execute("SELECT MAX(id) FROM artifacts").fetchone()[0],8)
        with self.assertRaises(RuntimeError):import_sqlite(self.source)

if __name__=="__main__":unittest.main()
