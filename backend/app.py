import os, sqlite3, secrets, uuid
from contextlib import contextmanager
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel, Field

app = FastAPI(title="AKA OS")
@contextmanager
def db():
    c=sqlite3.connect(os.getenv("AKA_DB","aka.db"), timeout=20)
    c.row_factory=sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

ROSTER=[
("Тэмүүлэн","Үйл ажиллагааны зохицуулагч"),("Сүлд","Хяналт, аудит"),("Тэнүүн","Стратегийн албаны дарга"),("Билгүүн","Зах зээлийн судлаач"),("Сондор","Бүтээлч захирал"),("Нандин","Брэнд дизайнер"),("Солонго","UI/UX дизайнер"),("Тэнгис","Хөгжүүлэгч"),("Уянга","Контент зохиолч"),("Хулан","Контентын албаны дарга"),("Эрмүүн","Маркетингийн албаны дарга"),("Золбоо","Үйл ажиллагааны менежер")]
ROSTER += [("Төгөлдөр","Брэнд стратегич"),("Ухаан","Хэрэглэгчийн судлаач"),("Оюун","Нэршлийн мэргэжилтэн"),("Мишээл","Арт директор"),("Уран","График дизайнер"),("Эгшиг","Сав баглаа боодлын дизайнер"),("Анир","Хөдөлгөөнт дүрслэл"),("Тулга","Технологийн дарга"),("Огторгуй","3D дизайнер"),("Бат","QA инженер"),("Саруул","Дүрс бүтээгч"),("Дөлгөөн","Видео бүтээгч"),("Марал","Сошиал дизайнер"),("Энхжин","Сошиал менежер"),("Алтан","SEO мэргэжилтэн"),("Хүсэл","Кампанит ажлын стратегич"),("Мэргэн","Өгөгдлийн шинжээч"),("Түшиг","Борлуулалт"),("Анударь","Харилцагчийн менежер"),("Арвижих","Санхүү"),("Шударга","Гэрээний туслах")]
from profiles import PROFILES
def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS controls(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER NOT NULL DEFAULT 0);
        INSERT OR IGNORE INTO controls VALUES(1,0);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, event TEXT NOT NULL, mission TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS missions(id TEXT PRIMARY KEY, brief TEXT NOT NULL, status TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS artifacts(id INTEGER PRIMARY KEY, mission TEXT NOT NULL, agent TEXT NOT NULL, content TEXT NOT NULL);
        """)
init()
def auth(authorization: str=Header(default="")):
    token=os.getenv("AKA_OWNER_TOKEN","")
    if not token or not secrets.compare_digest(authorization,"Bearer "+token):
        raise HTTPException(401,"Нэвтрэх эрхгүй")
class Brief(BaseModel):
    brief: str=Field(min_length=5,max_length=4000)
@app.get("/api/agents",dependencies=[Depends(auth)])
def agents():
    return [{"name":n,"role":r,"configured":n in PROFILES,"department":PROFILES.get(n,{}).get("department",""),"instructions":PROFILES.get(n,{}).get("instructions",""),"tools":[]} for n,r in ROSTER]
@app.get("/api/missions",dependencies=[Depends(auth)])
def missions():
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM missions ORDER BY created DESC")]
@app.post("/api/missions",dependencies=[Depends(auth)])
def create(b:Brief):
    id=str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,?)",(id,b.brief,"approval"))
    return {"id":id}
@app.post("/api/missions/{id}/approve",dependencies=[Depends(auth)])
def approve(id:str):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT stopped FROM controls WHERE id=1").fetchone()[0]:
            raise HTTPException(409,"Систем зогссон")
        if os.getenv("AKA_EXECUTION_MODE","disabled") not in ("test","local"):
            raise HTTPException(409,"Төсвийн хамгаалалт баталгаажаагүй. AI гүйцэтгэл хаалттай.")
        if c.execute("UPDATE missions SET status='queued' WHERE id=? AND status='approval'",(id,)).rowcount!=1:
            raise HTTPException(409,"Төлөв тохирохгүй")
        c.execute("INSERT INTO audit(event,mission) VALUES('approved',?)",(id,))
    return {"ok":True}
@app.get("/api/missions/{id}/artifacts",dependencies=[Depends(auth)])
def artifacts(id:str):
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM artifacts WHERE mission=? ORDER BY id",(id,))]

@app.get("/api/control",dependencies=[Depends(auth)])
def control():
    with db() as c:
        return {"stopped":bool(c.execute("SELECT stopped FROM controls WHERE id=1").fetchone()[0]),"paid_execution_enabled":False}
@app.post("/api/control/stop",dependencies=[Depends(auth)])
def stop():
    with db() as c:
        c.execute("UPDATE controls SET stopped=1 WHERE id=1")
        c.execute("UPDATE missions SET status='paused' WHERE status IN ('queued','running','creative_approval')")
        c.execute("INSERT INTO audit(event) VALUES('stop')")
    return {"ok":True}
@app.post("/api/control/resume",dependencies=[Depends(auth)])
def resume():
    with db() as c:
        c.execute("UPDATE controls SET stopped=0 WHERE id=1")
        c.execute("UPDATE missions SET status='approval' WHERE status='paused'")
        c.execute("INSERT INTO audit(event) VALUES('resume')")
    return {"ok":True}
@app.post("/api/missions/{id}/finalize",dependencies=[Depends(auth)])
def finalize(id:str):
    with db() as c:
        if c.execute("UPDATE missions SET status='completed' WHERE id=? AND status='review'",(id,)).rowcount!=1:
            raise HTTPException(409,"Төлөв тохирохгүй")
        c.execute("INSERT INTO audit(event,mission) VALUES('finalized',?)",(id,))
    return {"ok":True}
@app.get("/api/audit",dependencies=[Depends(auth)])
def audit():
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 100")]

@app.post("/api/missions/{id}/retry",dependencies=[Depends(auth)])
def retry(id:str):
    with db() as c:
        if c.execute("UPDATE missions SET status='approval' WHERE id=? AND status IN ('failed','blocked')",(id,)).rowcount!=1:
            raise HTTPException(409,"Дахин оролдох боломжгүй")
        c.execute("INSERT INTO audit(event,mission) VALUES('retry_requested',?)",(id,))
    return {"ok":True}

@app.get("/api/integrations",dependencies=[Depends(auth)])
def integrations():
    return [{"name":n,"status":"not_connected"} for n in ["GitHub","Figma","Canva","Google Drive","Gmail","Google Calendar","Vercel","Image API","Video API"]] + [{"name":"Ollama","status":"local_unverified"},{"name":"Gemini","status":"disabled"},{"name":"Groq","status":"disabled"}]

@app.post("/api/missions/{id}/creative",dependencies=[Depends(auth)])
def creative(id:str):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT stopped FROM controls WHERE id=1").fetchone()[0]:raise HTTPException(409,"Систем зогссон")
        if c.execute("UPDATE missions SET status='queued' WHERE id=? AND status='creative_approval'",(id,)).rowcount!=1:raise HTTPException(409,"Төлөв тохирохгүй")
        c.execute("INSERT INTO audit(event,mission) VALUES('creative_approved',?)",(id,))
    return {"ok":True}
@app.get("/api/models",dependencies=[Depends(auth)])
def models():
    from local_ai import LocalOnly,Unavailable
    try:return {"status":"reachable","models":LocalOnly().models()}
    except Unavailable:return {"status":"unavailable","models":[]}
