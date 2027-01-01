"""Compare installed local models on the same Mongolian briefs. Uses a temporary database only.

python benchmark.py                     lists installed local models
python benchmark.py MODEL [MODEL ...]   runs one quick mission per brief and writes benchmark-results.md
"""
import argparse,os,re,tempfile,time
from pathlib import Path

BRIEFS=[
    ("film","Улаанбаатар дахь шинэ кофе шопын 30 секундийн босоо видео зохиол гарга. Залуу ажилчдад зориул."),
    ("business","Жижиг дизайн студийн сарын тогтмол үйлчилгээний санал бэлтгэ. Үнэ мэдэгдэхгүй бол дутуу мэдээлэл гэж бич."),
]
def cyrillic(text):
    """Share of letters that are Cyrillic. A low value means the model left Mongolian."""
    letters=[c for c in text if c.isalpha()]
    return sum("\u0400"<=c<="\u04ff" for c in letters)/len(letters) if letters else 0

def measure(model,provider,briefs=BRIEFS):
    import app,worker
    from fastapi.testclient import TestClient
    os.environ["AKA_LOCAL_MODEL"]=model
    client=TestClient(app.app,headers={"Authorization":"Bearer "+os.environ["AKA_OWNER_TOKEN"]})
    results=[]
    for team,brief in briefs:
        mid=client.post("/api/missions",json=dict(brief=brief,team=team,quick=True)).json()["id"]
        began=time.monotonic()
        for action in ("approve","creative"):
            if client.post(f"/api/missions/{mid}/{action}").status_code==200:worker.run_once(provider)
        state=client.get("/api/command",params={"selected":mid}).json()
        text="\n".join(o["content"] for o in state["outputs"])
        results.append(dict(model=model,team=team,seconds=round(time.monotonic()-began),status=state["active"]["status"],
            drafts=f'{len(state["outputs"])}/{len(state["pool"])}',incomplete=sum(not o["complete"] for o in state["outputs"]),
            summaries=len(re.findall(r"^\W*ТОВЧ",text,re.M)),cyrillic=round(100*cyrillic(text)),outputs=state["outputs"]))
        print({k:v for k,v in results[-1].items() if k!="outputs"},flush=True)
    return results

def report(results):
    lines=["# Local model comparison","","Speed and completeness are measured. Judge the Mongolian writing yourself from the drafts below.","",
           "| Model | Team | Seconds | Result | Drafts | Cut off | Summaries | Cyrillic % |","|---|---|---|---|---|---|---|---|"]
    lines+=["| {model} | {team} | {seconds} | {status} | {drafts} | {incomplete} | {summaries} | {cyrillic} |".format(**r) for r in results]
    for r in results:
        lines+=["",f'## {r["model"]} · {r["team"]}']
        for o in r["outputs"]:lines+=["",f'### {o["agent"]}',"",o["content"]]
    return "\n".join(lines)+"\n"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("models",nargs="*")
    parser.add_argument("--out",default="benchmark-results.md")
    args=parser.parse_args()
    from local_ai import LocalOnly,Unavailable
    try:installed=LocalOnly().models()
    except Unavailable:raise SystemExit("Ollama is not running.") from None
    unknown=[m for m in args.models if m not in installed]
    if not args.models or unknown:
        raise SystemExit("Installed local models: "+(", ".join(installed) or "none")+("\nNot installed: "+", ".join(unknown) if unknown else ""))
    for key in ("AKA_DATABASE_URL","AKA_REDIS_URL"):os.environ.pop(key,None)
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(AKA_DB=tmp+"/benchmark.db",AKA_MEDIA_DIR=tmp,AKA_OWNER_TOKEN="benchmark-only",AKA_EXECUTION_MODE="local",AKA_PERSONAL_LIVE="0")
        for model in args.models:
            results+=measure(model,LocalOnly())
            Path(args.out).write_text(report(results),encoding="utf-8")
    print("Saved",args.out)

if __name__=="__main__":main()
