import os, json, secrets, uuid, hashlib
from fastapi.responses import Response
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, Depends, Query
from pydantic import BaseModel, Field

@asynccontextmanager
async def lifespan(_):
    import threading
    personal.recover()
    threading.Thread(target=personal.scheduler,daemon=True).start()
    yield

app = FastAPI(title="AKA OS", lifespan=lifespan)
from storage import db
from pathlib import Path
ROSTER=[
("Тэмүүлэн","Үйл ажиллагааны зохицуулагч"),("Сүлд","Хяналт, аудит"),("Тэнүүн","Стратегийн албаны дарга"),("Билгүүн","Зах зээлийн судлаач"),("Сондор","Бүтээлч захирал"),("Нандин","Брэнд дизайнер"),("Солонго","UI/UX дизайнер"),("Тэнгис","Хөгжүүлэгч"),("Уянга","Контент зохиолч"),("Хулан","Контентын албаны дарга"),("Эрмүүн","Маркетингийн албаны дарга"),("Золбоо","Үйл ажиллагааны менежер")]
ROSTER += [("Төгөлдөр","Брэнд стратегич"),("Ухаан","Хэрэглэгчийн судлаач"),("Оюун","Нэршлийн мэргэжилтэн"),("Мишээл","Арт директор"),("Уран","График дизайнер"),("Эгшиг","Сав баглаа боодлын дизайнер"),("Анир","Хөдөлгөөнт дүрслэл"),("Тулга","Технологийн дарга"),("Огторгуй","3D дизайнер"),("Бат","QA инженер"),("Саруул","Дүрс бүтээгч"),("Дөлгөөн","Видео бүтээгч"),("Марал","Сошиал дизайнер"),("Энхжин","Сошиал менежер"),("Алтан","SEO мэргэжилтэн"),("Хүсэл","Кампанит ажлын стратегич"),("Мэргэн","Өгөгдлийн шинжээч"),("Түшиг","Борлуулалт"),("Анударь","Харилцагчийн менежер"),("Арвижих","Санхүү"),("Шударга","Гэрээний туслах")]
from profiles import PROFILES, SPECIALISTS
import delegation
from prompts import RECHECK
from teams import TEAMS, QUICK, route, team_for, pool_for, solo_for, is_quick
def init():
    with db() as c:
        if os.getenv("AKA_DATABASE_URL"):
            c.execute("BEGIN IMMEDIATE")
            c.executescript((Path(__file__).parent/"migrations/001_initial.sql").read_text())
        else:
            c.executescript("""
        CREATE TABLE IF NOT EXISTS employee_profiles(name TEXT PRIMARY KEY, role TEXT NOT NULL, department TEXT NOT NULL, instructions TEXT NOT NULL, enabled INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS controls(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER NOT NULL DEFAULT 0);
        INSERT OR IGNORE INTO controls VALUES(1,0);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, event TEXT NOT NULL, mission TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS missions(id TEXT PRIMARY KEY, brief TEXT NOT NULL, status TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS artifacts(id INTEGER PRIMARY KEY, mission TEXT NOT NULL, agent TEXT NOT NULL, content TEXT NOT NULL);
            """)
        c.execute("CREATE TABLE IF NOT EXISTS mission_teams(mission TEXT PRIMARY KEY, team TEXT NOT NULL)")
        delegation.init_tables(c)
        for index in ("missions_created_idx ON missions(created,id)","missions_status_idx ON missions(status,created)",
                      "artifacts_mission_idx ON artifacts(mission,id)","audit_mission_idx ON audit(mission,id)"):
            c.execute("CREATE INDEX IF NOT EXISTS "+index)
        for n,r in ROSTER:
            p=PROFILES.get(n,{})
            c.execute("INSERT OR IGNORE INTO employee_profiles VALUES(?,?,?,?,?)",(n,r,p.get("department",""),p.get("instructions",""),int(n in PROFILES)))
            if n in SPECIALISTS:
                c.execute("UPDATE employee_profiles SET department=?, instructions=?, enabled=1 WHERE name=? AND instructions='' AND enabled=0", (p["department"], p["instructions"], n))
init()
def auth(authorization: str=Header(default="")):
    token=os.getenv("AKA_OWNER_TOKEN","")
    # Headers arrive decoded as latin-1. Compare bytes so that other alphabets are refused, not a crash.
    if not token or not secrets.compare_digest(authorization.encode("latin-1","replace"),("Bearer "+token).encode("utf-8")):
        raise HTTPException(401,"Нэвтрэх эрхгүй")
class Brief(BaseModel):
    autonomous: bool=False
    quick: bool=False
    agent: str=Field(default="",max_length=40)
    team: str="brand"
    brief: str=Field(min_length=5,max_length=4000)
@app.get("/api/agents",dependencies=[Depends(auth)])
def agents():
    with db() as c:
        return [{**dict(r),"configured":bool(r["enabled"]),"tools":[]} for r in c.execute("SELECT * FROM employee_profiles ORDER BY rowid")]
@app.get("/api/missions",dependencies=[Depends(auth)])
def missions():
    with db() as c:
        return [dict(x) for x in c.execute("SELECT * FROM missions ORDER BY created DESC")]
@app.post("/api/missions",dependencies=[Depends(auth)])
def create(b:Brief):
    if b.agent and b.agent not in PROFILES:
        raise HTTPException(422, "Ийм агент алга")
    team = next(k for k,(_,names) in TEAMS.items() if b.agent in names) if b.agent else route(b.brief, b.team)
    if team not in TEAMS or len(b.brief.strip()) < 5:
        raise HTTPException(422, "Баг эсвэл даалгавраа шалгана уу")
    id=str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT INTO missions(id,brief,status) VALUES(?,?,?)",(id,b.brief,"approval"))
        c.execute("INSERT INTO mission_teams VALUES(?,?)", (id, team))
        c.execute("INSERT INTO mission_options VALUES(?,?)", (id, int(b.quick)))
        if b.agent:
            c.execute("INSERT INTO mission_solo VALUES(?,?)", (id, b.agent))
        elif b.autonomous:
            c.execute("INSERT INTO delegations(mission) VALUES(?)", (id,))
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
    from queue_signal import notify
    notify()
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
        c.execute("BEGIN IMMEDIATE")
        c.execute("UPDATE controls SET stopped=1 WHERE id=1")
        c.execute("UPDATE missions SET status='paused' WHERE status IN ('queued','running','creative_approval')")
        c.execute("INSERT INTO audit(event) VALUES('stop')")
    return {"ok":True}
@app.post("/api/control/resume",dependencies=[Depends(auth)])
def resume():
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("UPDATE controls SET stopped=0 WHERE id=1")
        c.execute("UPDATE missions SET status='approval' WHERE status='paused'")
        c.execute("INSERT INTO audit(event) VALUES('resume')")
    return {"ok":True}
class Change(BaseModel):
    agent: str
    comment: str=Field(min_length=3,max_length=1000)
@app.post("/api/missions/{id}/changes",dependencies=[Depends(auth)])
def changes(id:str,b:Change):
    """The owner sends one draft back. Earlier versions stay stored."""
    if len(b.comment.strip())<3:raise HTTPException(422,"Засах зүйлээ бичнэ үү")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT stopped FROM controls WHERE id=1").fetchone()[0]:raise HTTPException(409,"Систем зогссон")
        if os.getenv("AKA_EXECUTION_MODE","disabled") not in ("test","local"):raise HTTPException(409,"AI гүйцэтгэл хаалттай.")
        row=c.execute("SELECT status FROM missions WHERE id=?",(id,)).fetchone()
        if not row or row[0] not in ("review","creative_approval"):raise HTTPException(409,"Төлөв тохирохгүй")
        if not c.execute("SELECT 1 FROM artifacts WHERE mission=? AND agent=?",(id,b.agent)).fetchone():raise HTTPException(422,"Ноорог олдсонгүй")
        if b.agent=="Тэмүүлэн" and delegation.read_plan(c,id) is not None:raise HTTPException(422,"Хуваарилалтыг засах боломжгүй. Шинэ даалгавар үүсгэнэ үү.")
        delegation.request_revision(c,id,b.agent,b.comment.strip(),"owner")
        if row[0]=="review" and b.agent!="Сүлд":delegation.request_revision(c,id,"Сүлд",RECHECK,"owner")
        c.execute("UPDATE missions SET status='queued' WHERE id=?",(id,))
        c.execute("INSERT INTO audit(event,mission) VALUES('changes_requested',?)",(id,))
    from queue_signal import notify
    notify()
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
    from queue_signal import notify
    notify()
    return {"ok":True}
@app.get("/api/models",dependencies=[Depends(auth)])
def models():
    from local_ai import LocalOnly,Unavailable
    try:return {"status":"reachable","models":LocalOnly().models()}
    except Unavailable:return {"status":"unavailable","models":[]}

@app.get("/api/missions/{id}/artifacts/{artifact_id}/download",dependencies=[Depends(auth)])
def download(id:str,artifact_id:int):
    with db() as c:
        row=c.execute("SELECT content FROM artifacts WHERE mission=? AND id=?",(id,artifact_id)).fetchone()
    if row is None:raise HTTPException(404,"Бүтээл олдсонгүй")
    data=row["content"].encode("utf-8")
    return Response(data,media_type="text/plain",headers={"Content-Disposition":f'attachment; filename="artifact-{artifact_id}.txt"',"X-Content-SHA256":hashlib.sha256(data).hexdigest(),"X-Content-Type-Options":"nosniff"})
@app.get("/api/missions/{id}/report",dependencies=[Depends(auth)])
def report(id:str):
    with db() as c:
        mission=c.execute("SELECT * FROM missions WHERE id=?",(id,)).fetchone()
        if not mission:raise HTTPException(404,"Төсөл олдсонгүй")
        outputs=c.execute("SELECT agent,content FROM artifacts WHERE mission=? ORDER BY id",(id,)).fetchall()
        events=c.execute("SELECT event,created FROM audit WHERE mission=? ORDER BY id",(id,)).fetchall()
        return {"mission":dict(mission),"artifacts":[{"agent":r["agent"],"sha256":hashlib.sha256(r["content"].encode()).hexdigest()} for r in outputs],"events":[dict(e) for e in events],"artifact_kind":"text_draft"}

@app.get("/health")
def health():
    with db() as c:c.execute("SELECT 1").fetchone()
    return {"database":"postgresql" if os.getenv("AKA_DATABASE_URL") else "sqlite","status":"ok"}

@app.get("/api/missions/{id}/brief.svg",dependencies=[Depends(auth)])
def brief_svg(id:str):
    from xml.sax.saxutils import escape
    import textwrap
    with db() as c:
        m=c.execute("SELECT brief FROM missions WHERE id=?",(id,)).fetchone()
        a=c.execute("SELECT content FROM artifacts WHERE mission=? AND agent=? ORDER BY id DESC LIMIT 1",(id,"Тэнүүн")).fetchone()
    if not m or not a:raise HTTPException(404,"Стратегийн ноорог олдсонгүй")
    lines=textwrap.wrap(a["content"],width=65)[:24]
    rows="".join(f'<text x="48" y="{150+i*27}" fill="#f3f1ed" font-size="18">{escape(line)}</text>' for i,line in enumerate(lines))
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{max(300,200+len(lines)*27)}"><rect width="100%" height="100%" fill="#111114"/><text x="48" y="65" fill="#c5aa78" font-size="26">AKA OS — Стратегийн ноорог</text>{rows}</svg>'
    return Response(svg,media_type="image/svg+xml",headers={"Content-Disposition":"attachment; filename=brand-brief.svg","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'none'; sandbox"})


from fastapi.staticfiles import StaticFiles
import mimetypes
mimetypes.add_type("text/javascript",".js") # Windows may register another type, which blocks modules.
app.mount("/static", StaticFiles(directory=Path(__file__).with_name("static")), name="static")

@app.get("/", include_in_schema=False)
def command_center():
    from fastapi.responses import FileResponse
    return FileResponse(Path(__file__).with_name("command.html"), headers={"Cache-Control":"no-store"})

@app.get("/api/command", dependencies=[Depends(auth)])
def command(selected: str = "", version: str = "", limit: int = Query(default=50, ge=1, le=1000)):
    """Dashboard state. Returns only the version when the caller already has this state."""
    with db() as c:
        c.execute("BEGIN")
        stopped = bool(c.execute("SELECT stopped FROM controls WHERE id=1").fetchone()[0])
        total = c.execute("SELECT count(*) FROM missions").fetchone()[0]
        rows = [dict(r) for r in c.execute("SELECT id,substr(brief,1,160) AS brief,status,created FROM missions ORDER BY created DESC, id LIMIT ?", (limit,))]
        active = c.execute("SELECT * FROM missions WHERE id=?", (selected or (rows[0]["id"] if rows else ""),)).fetchone()
        if not active and rows:
            active = c.execute("SELECT * FROM missions WHERE id=?", (rows[0]["id"],)).fetchone()
        # The whole office shows who is working, also when another mission is open.
        working = c.execute("SELECT p.mission,p.agent,p.started FROM mission_progress p JOIN missions m ON m.id=p.mission WHERE m.status='running' ORDER BY p.started DESC LIMIT 1").fetchone()
        state = dict(working=dict(working) if working else None, solo="", duties={n:PROFILES[n]["instructions"] for n,_ in ROSTER}, stopped=stopped, missions=rows, total=total, active=None, team=None, plan=None, notes=[], outputs=[],
                     versions=[], pool=[], quick=False, progress=None, teams=TEAMS, quick_teams=QUICK, roles=dict(ROSTER),
                     mode=os.getenv("AKA_EXECUTION_MODE", "disabled"))
        if active:
            mid = active["id"]
            drafts = [dict(r) for r in c.execute("SELECT a.id,a.mission,a.agent,COALESCE(m.complete,1) AS complete,m.seconds AS seconds FROM artifacts a LEFT JOIN artifact_meta m ON m.artifact=a.id WHERE a.mission=? ORDER BY a.id", (mid,))]
            newest = {}
            for d in drafts:
                newest[d["agent"]] = d
            ids = {d["id"] for d in newest.values()}
            for d in newest.values():
                d["content"] = c.execute("SELECT content FROM artifacts WHERE id=?", (d["id"],)).fetchone()[0]
            progress = c.execute("SELECT agent,started FROM mission_progress WHERE mission=?", (mid,)).fetchone() if active["status"]=="running" else None
            state.update(active=dict(active), team=team_for(c, mid), pool=pool_for(c, mid), quick=is_quick(c, mid), solo=solo_for(c, mid),
                         plan=delegation.read_plan(c, mid), notes=delegation.notes(c, mid), outputs=list(newest.values()),
                         versions=[dict(id=d["id"], agent=d["agent"]) for d in drafts if d["id"] not in ids],
                         progress=dict(progress) if progress else None)
    current = hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return dict(version=current, unchanged=True) if current == version else dict(state, version=current)

import personal
personal.init()
app.include_router(personal.router,prefix="/api/personal",dependencies=[Depends(auth)])

@app.get("/personal",include_in_schema=False)
def personal_console():
    from fastapi.responses import FileResponse
    return FileResponse(Path(__file__).with_name("personal.html"),headers={"Cache-Control":"no-store"})
