"""CI-only synthetic client workflow using real PostgreSQL, Redis and Ollama."""
import os,json,pathlib,hashlib
from fastapi.testclient import TestClient
from app import app,db
from worker import run_once
from local_ai import LocalOnly
from queue_signal import connection
out=pathlib.Path("live-evidence")
out.mkdir(exist_ok=True)
def main():
    assert os.environ["AKA_DATABASE_URL"].startswith("postgresql://aka:ci_test@127.0.0.1:")
    assert os.environ["AKA_REDIS_URL"]=="redis://127.0.0.1:6379/0"
    assert connection().ping()
    c=TestClient(app)
    h={"Authorization":"Bearer "+os.environ["AKA_OWNER_TOKEN"]}
    assert c.get("/health").json()["database"]=="postgresql"
    assert c.get("/api/agents").status_code==401
    assert len(c.get("/api/agents",headers=h).json())==33
    model=LocalOnly()
    assert os.environ["AKA_LOCAL_MODEL"] in model.models()
    m=c.post("/api/missions",headers=h,json={"brief":"Synthetic CI test: 5,000,000 MNT clothing ecommerce website. Draft strategy only; no external actions. Keep outputs concise."}).json()["id"]
    assert c.post(f"/api/missions/{m}/approve",headers=h).status_code==200
    assert connection().brpop("aka:work",timeout=3)
    assert run_once(model)
    def status():return next(x["status"] for x in c.get("/api/missions",headers=h).json() if x["id"]==m)
    assert status()=="creative_approval",status()
    first=c.get(f"/api/missions/{m}/artifacts",headers=h).json()
    assert len(first)==5 and all(a["content"].strip() for a in first)
    (out/"first-stage.json").write_text(json.dumps(first,ensure_ascii=False,indent=2))
    assert c.post(f"/api/missions/{m}/creative",headers=h).status_code==200
    # Separate run invocation reloads persisted handoffs.
    assert run_once(LocalOnly())
    assert status()=="review",status()
    rows=c.get(f"/api/missions/{m}/artifacts",headers=h).json()
    assert len({r["agent"] for r in rows})==12 and rows[:5]==first
    assert all(a["content"].strip() for a in rows)
    svg=c.get(f"/api/missions/{m}/brief.svg",headers=h)
    assert svg.status_code==200 and svg.content.startswith(b"<svg")
    (out/"strategy.svg").write_bytes(svg.content)
    (out/"outputs.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    assert c.post(f"/api/missions/{m}/finalize",headers=h).status_code==200
    report=c.get(f"/api/missions/{m}/report",headers=h).json()
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("PASS: PostgreSQL, Redis signal, real local model, 12 text drafts, checkpoint, approval, SVG export")
if __name__=="__main__":main()
