import os,time,json
import delegation,prompts
from app import db
from local_ai import LocalOnly,Unavailable
from teams import pool_for,is_quick

CREATIVE="Сондор"
ATTEMPTS=24          # Model calls for the original work of one mission, retries included.
EXTRA_ATTEMPTS=4     # Added each time the owner asks for a change.

def latest_drafts(c,mid):
    """Newest draft per agent, in the order the agents first finished."""
    found={}
    for row in c.execute("SELECT agent,content FROM artifacts WHERE mission=? ORDER BY id",(mid,)).fetchall():
        found[row["agent"]]=row["content"]
    return found

def occurred(c,mid,event):
    return c.execute("SELECT count(*) FROM audit WHERE mission=? AND event=?",(mid,event)).fetchone()[0]

def next_step(c,mid,order,latest):
    """Open revisions first, then the next agent without a draft. None means the work is finished."""
    row=c.execute("SELECT position,agent,comment FROM revisions WHERE mission=? AND done=0 ORDER BY position LIMIT 1",(mid,)).fetchone()
    if row:return dict(row)
    name=next((n for n in order if n not in latest),None)
    return name and dict(position=None,agent=name,comment=None)

def save(c,mid,step,output,seconds,note,correct):
    name=step["agent"]
    c.execute("INSERT INTO artifacts(mission,agent,content) VALUES(?,?,?)",(mid,name,str(output)))
    artifact=c.execute("SELECT MAX(id) FROM artifacts WHERE mission=?",(mid,)).fetchone()[0]
    c.execute("INSERT INTO artifact_meta VALUES(?,?,?)",(artifact,int(getattr(output,"complete",True)),seconds))
    if note:
        position=c.execute("SELECT COALESCE(MAX(position),0)+1 FROM agent_notes WHERE mission=?",(mid,)).fetchone()[0]
        c.execute("INSERT INTO agent_notes(mission,position,sender,recipient,message,memory) VALUES(?,?,?,?,?,?)",(mid,position,name,*note))
    if step["position"]:
        c.execute("UPDATE revisions SET done=1 WHERE mission=? AND position=?",(mid,step["position"]))
    c.execute("INSERT INTO audit(event,mission) VALUES('agent_output',?)",(mid,))
    # The first audit may send weak drafts back once. Later audits only report.
    if correct and name==prompts.REVIEWER and not occurred(c,mid,"audit_reviewed"):
        c.execute("INSERT INTO audit(event,mission) VALUES('audit_reviewed',?)",(mid,))
        fixes=prompts.corrections(output,latest_drafts(c,mid))
        for agent,comment in fixes:
            delegation.request_revision(c,mid,agent,comment,"audit")
        if fixes:delegation.request_revision(c,mid,prompts.REVIEWER,prompts.RECHECK,"audit")

def run_once(provider):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        m=c.execute("SELECT * FROM missions WHERE status='queued' AND (SELECT stopped FROM controls WHERE id=1)=0 ORDER BY created LIMIT 1").fetchone()
        if not m:return False
        pool=pool_for(c,m["id"])
        correct=not is_quick(c,m["id"])
        plan=delegation.read_plan(c,m["id"])
        c.execute("UPDATE missions SET status='running' WHERE id=?",(m["id"],))
    mid,brief=m["id"],m["brief"]
    try:
        while True:
            order=[prompts.COORDINATOR]+[s["agent"] for s in plan] if plan else pool
            with db() as c:
                c.execute("BEGIN IMMEDIATE")
                if c.execute("SELECT status FROM missions WHERE id=?",(mid,)).fetchone()[0]!="running":return True
                latest=latest_drafts(c,mid)
                step=next_step(c,mid,order,latest)
                if not step:break
                name=step["agent"]
                if CREATIVE in latest and not step["position"] and not occurred(c,mid,"creative_approved"):
                    c.execute("UPDATE missions SET status='creative_approval' WHERE id=?",(mid,))
                    return True
                if occurred(c,mid,"local_attempt")>=ATTEMPTS+EXTRA_ATTEMPTS*occurred(c,mid,"changes_requested"):
                    raise Unavailable("Attempt limit reached")
                c.execute("INSERT INTO audit(event,mission) VALUES('local_attempt',?)",(mid,))
                c.execute("DELETE FROM mission_progress WHERE mission=?",(mid,))
                c.execute("INSERT INTO mission_progress VALUES(?,?,?)",(mid,name,int(time.time())))
                history=delegation.notes(c,mid) if plan else []
            began=time.monotonic()
            note=None
            if plan==[]:
                plan=delegation.delegate(provider,brief,pool)
                output="\n".join(s["agent"]+" — "+s["task"] for s in plan)
                note=(plan[0]["agent"],plan[0]["task"],output)
            elif plan:
                index=[s["agent"] for s in plan].index(name)
                output,*note=delegation.collaborate(provider,brief,plan,index,history,latest,step["comment"])
            else:
                output=provider.generate(os.getenv("AKA_LOCAL_MODEL",""),prompts.RULES,
                                         prompts.build(brief,latest,name,len(order),step["comment"]))
            seconds=round(time.monotonic()-began)
            with db() as c:
                c.execute("BEGIN IMMEDIATE")
                if c.execute("SELECT status FROM missions WHERE id=?",(mid,)).fetchone()[0]!="running":return True
                if plan and name==prompts.COORDINATOR:
                    c.execute("UPDATE delegations SET plan=? WHERE mission=?",(json.dumps(plan,ensure_ascii=False),mid))
                save(c,mid,step,output,seconds,note,correct)
        status="review"
    except Unavailable:status="blocked"
    except Exception as exc:
        print("Mission failed:",type(exc).__name__,flush=True)
        status="failed"
    with db() as c:
        c.execute("UPDATE missions SET status=? WHERE id=? AND status='running'",(status,mid))
        c.execute("INSERT INTO audit(event,mission) VALUES(?,?)",(status,mid))
    return True

def recover():
    """Only one worker runs, so a mission still marked running was interrupted."""
    with db() as c:c.execute("UPDATE missions SET status='blocked' WHERE status='running'")

def loop(provider,idle,stopped=lambda:False):
    """Keep serving after a temporary database failure instead of dying silently."""
    interrupted=True
    while not stopped():
        try:
            if interrupted:
                recover()
                interrupted=False
            if not run_once(provider):idle()
        except Exception as exc:
            interrupted=True
            print("Worker retrying after",type(exc).__name__,flush=True)
            time.sleep(2)

if __name__=="__main__":
    if os.getenv("AKA_EXECUTION_MODE")!="local":raise SystemExit("Local execution disabled")
    from queue_signal import wait
    loop(LocalOnly(),wait)

