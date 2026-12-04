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
def init():
    with db() as c:
        c.executescript("""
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
    return [{"name":n,"role":r,"configured":n in ["Тэмүүлэн","Тэнүүн","Сүлд"]} for n,r in ROSTER]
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
        if c.execute("UPDATE missions SET status='queued' WHERE id=? AND status='approval'",(id,)).rowcount!=1:
            raise HTTPException(409,"Төлөв тохирохгүй")
    return {"ok":True}
@app.get("/api/missions/{id}/artifacts",dependencies=[Depends(auth)])
def artifacts(id:str):
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM artifacts WHERE mission=? ORDER BY id",(id,))]
