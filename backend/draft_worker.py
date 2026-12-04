import os,time
from agents import Agent,Runner,ModelSettings
from app import db
from profiles import PROFILES
def execute(m):
    raise RuntimeError("Paid execution disabled pending verified budget enforcement")
    context=m["brief"]
    with db() as c:
        previous=c.execute("SELECT agent,content FROM artifacts WHERE mission=? ORDER BY id",(m["id"],)).fetchall()
    done={r["agent"] for r in previous}
    for r in previous: context+="\n"+r["agent"]+": "+r["content"]
    for name in ["Тэмүүлэн","Золбоо","Билгүүн","Тэнүүн","Сондор","Нандин","Солонго","Уянга","Хулан","Тэнгис","Эрмүүн","Сүлд"]:
        role=PROFILES[name]["instructions"]
        if name in done: continue
        with db() as c:
            if c.execute("SELECT status FROM missions WHERE id=?",(m["id"],)).fetchone()[0]!="running": return
        agent=Agent(name=name,instructions="Монгол хэлээр ажилла. Гадаад ажил хийсэн гэж бүү зохио. "+role,model=os.environ["AKA_MODEL"],model_settings=ModelSettings(max_tokens=1200))
        result=Runner.run_sync(agent,context,max_turns=1)
        output=str(result.final_output)
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT status FROM missions WHERE id=?",(m["id"],)).fetchone()[0]!="running": return
            c.execute("INSERT INTO audit(event,mission) VALUES('agent_output',?)",(m["id"],))
            c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(m["id"],name,output))
        context+="\n"+name+": "+output
if __name__=="__main__":
    raise SystemExit("Draft implementation; paid execution disabled")
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("AKA_MODEL"):
        raise SystemExit("Configure OPENAI_API_KEY and AKA_MODEL")
    with db() as c:
        c.execute("UPDATE missions SET status='failed' WHERE status='running'")
    while True:
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT * FROM missions WHERE status='queued' AND (SELECT stopped FROM controls WHERE id=1)=0 ORDER BY created LIMIT 1").fetchone()
            if row: c.execute("UPDATE missions SET status='running' WHERE id=?",(row["id"],))
        if not row:
            time.sleep(2)
            continue
        try:
            execute(row)
            status="review"
        except Exception as exc:
            with db() as c:
                c.execute("INSERT INTO audit(event,mission) VALUES(?,?)",("worker_error:"+type(exc).__name__,row["id"]))
            status="failed"
        with db() as c:
            c.execute("UPDATE missions SET status=? WHERE id=? AND status=\'running\'",(status,row["id"]))
