"""Isolated CI exercise of actual model selection, handoffs and audit."""
import json
import os
from pathlib import Path
from fastapi.testclient import TestClient
from app import app
from local_ai import LocalOnly
from queue_signal import connection
from worker import run_once

class ObservedModel(LocalOnly):
    def structured(self, instructions, data, schema, tokens):
        try:
            return super().structured(instructions, data, schema, tokens)
        except Exception as exc:
            print("Synthetic model call failed:",type(exc).__name__,str(exc)[:100])
            raise

def main():
    assert os.environ["AKA_DATABASE_URL"].startswith("postgresql://aka:ci_test@127.0.0.1:")
    assert os.environ["AKA_REDIS_URL"]=="redis://127.0.0.1:6379/0"
    client = TestClient(app,headers={"Authorization":"Bearer "+os.environ["AKA_OWNER_TOKEN"]})
    mid = client.post("/api/missions",json=dict(team="film",autonomous=True,
        brief="Write a short 10-second storyboard for a fictional coffee shop. Keep every field under 30 words.")).json()["id"]
    def view():
        return client.get("/api/command",params={"selected":mid}).json()
    def advance(action):
        assert client.post(f"/api/missions/{mid}/{action}").is_success
        assert connection().brpop("aka:work",timeout=3)
        assert run_once(ObservedModel())
        s=view()
        Path("live-evidence").mkdir(exist_ok=True)
        Path("live-evidence",action+".json").write_text(json.dumps(s,ensure_ascii=False,indent=2))
        return s
    first=advance("approve")
    assert first["active"]["status"]=="creative_approval",first["active"]
    assert len(first["notes"])==2
    s=advance("creative")
    assert s["active"]["status"]=="review",s["active"]
    assert first["plan"]==s["plan"] and first["notes"]==s["notes"][:2]
    assert len({a["task"] for a in s["plan"]})==len(s["plan"])
    names=["Тэмүүлэн"]+[a["agent"] for a in s["plan"]]
    assert names[-1]=="Сүлд" and len(names)>=4
    assert [o["agent"] for o in s["outputs"]]==names # Newest draft per agent.
    # The audit may add one correction round after the planned handoffs.
    assert [n["sender"] for n in s["notes"]][:len(names)]==names
    assert [n["recipient"] for n in s["notes"]][:len(names)]==names[1:]+["CEO"]
    assert all(n["memory"] and n["message"] for n in s["notes"])
    assert client.post(f"/api/missions/{mid}/finalize").is_success
    print("PASS actual Ollama agents:", " -> ".join(names), "notes:",len(names))
    print("Assignments:",s["plan"])
    print("Sample handoff:",s["notes"][1]["message"][:180])

if __name__=="__main__":
    main()
