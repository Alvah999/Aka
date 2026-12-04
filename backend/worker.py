import os,time
from agents import Agent,Runner,ModelSettings
from app import db
def execute(m):
    context=m["brief"]
    for name,role in [("Тэмүүлэн","Ажлын төлөвлөгөө, хүрээ, тодруулах асуулт гарга"),("Тэнүүн","Өмнөх төлөвлөгөөнд тулгуурлан брэнд стратегийн ноорог гарга"),("Сүлд","Өмнөх ажлыг шүүмжлэн, нотолгоогүй зүйл болон эрсдэлийг тэмдэглэ")]:
        agent=Agent(name=name,instructions="Монгол хэлээр ажилла. Гадаад ажил хийсэн гэж бүү зохио. "+role,model=os.environ["AKA_MODEL"],model_settings=ModelSettings(max_tokens=1200))
        result=Runner.run_sync(agent,context,max_turns=1)
        output=str(result.final_output)
        with db() as c:
            c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(m["id"],name,output))
        context+="\n"+name+": "+output
if __name__=="__main__":
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("AKA_MODEL"):
        raise SystemExit("Configure OPENAI_API_KEY and AKA_MODEL")
    with db() as c:
        c.execute("UPDATE missions SET status='failed' WHERE status='running'")
    while True:
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT * FROM missions WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
            if row: c.execute("UPDATE missions SET status='running' WHERE id=?",(row["id"],))
        if not row:
            time.sleep(2)
            continue
        try:
            execute(row)
            status="review"
        except Exception:
            status="failed"
        with db() as c:
            c.execute("UPDATE missions SET status=? WHERE id=?",(status,row["id"]))
