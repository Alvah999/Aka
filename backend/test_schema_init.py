import os,subprocess,sys,tempfile,unittest
from pathlib import Path

class SchemaInit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ["AKA_DB"]=str(Path(self.tmp.name)/"test.db")
        os.environ["AKA_OWNER_TOKEN"]="test-only"
        os.environ["AKA_EXECUTION_MODE"]="test"

    def test_init_is_idempotent(self):
        if os.getenv("AKA_DATABASE_URL"):
            self.skipTest("SQLite path only")
        import app,personal
        app.init()
        personal.init()
        personal.init()
        with app.db() as c:
            c.execute("SELECT count(*) FROM social_jobs").fetchone()
            c.execute("SELECT count(*) FROM mail_reviews").fetchone()

    @unittest.skipUnless(os.getenv("AKA_DATABASE_URL"), "PostgreSQL URL required")
    def test_concurrent_postgres_init(self):
        import psycopg
        url=os.environ["AKA_DATABASE_URL"]
        with psycopg.connect(url) as c:
            c.execute("DROP TABLE IF EXISTS social_jobs")
            c.execute("DROP TABLE IF EXISTS mail_reviews")
            c.commit()
        env=os.environ.copy()
        env.setdefault("AKA_OWNER_TOKEN","test-only")
        env.setdefault("AKA_EXECUTION_MODE","test")
        procs=[subprocess.Popen([sys.executable,"-c","import app"],env=env) for _ in range(2)]
        codes=[p.wait(timeout=20) for p in procs]
        self.assertEqual(codes,[0,0])
        with psycopg.connect(url) as c:
            tables={row[0] for row in c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")}
        self.assertIn("social_jobs",tables)
        self.assertIn("mail_reviews",tables)
