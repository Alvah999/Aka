"""Local single-user launcher. Connected services are opt-in."""
import argparse
import os
import secrets
import threading
import time
import webbrowser
from pathlib import Path
import uvicorn

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    from local_ai import LocalOnly, Unavailable
    if not args.demo:
        try:
            models = LocalOnly().models()
        except Unavailable:
            raise SystemExit("Ollama is not running. Open Ollama, wait a moment, then start again. Choose D for the demo.") from None
        if not models:
            raise SystemExit("Install a local Ollama model first.")
        for i, name in enumerate(models):
            print(i+1, name)
        choice = input("Model number: ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(models):
            raise SystemExit("Invalid model number")
        os.environ["AKA_LOCAL_MODEL"] = models[int(choice)-1]
    for key in ("AKA_DATABASE_URL", "AKA_REDIS_URL"):
        os.environ.pop(key, None)
    folder = Path.home()/".aka-command"
    folder.mkdir(mode=0o700, exist_ok=True)
    settings = folder/"personal.json"
    if not args.demo and settings.exists():
        import json
        config=json.loads(settings.read_text())
        for bank in ("tdb","khan"):
            if config.get(bank):
                os.environ["AKA_"+bank.upper()+"_STATEMENTS"]=config[bank]
        os.environ["AKA_PERSONAL_LIVE"]="1" if config.get("live") else "0"
    token = secrets.token_urlsafe(24)
    os.environ.update(AKA_OWNER_TOKEN=token, AKA_EXECUTION_MODE="test" if args.demo else "local",
                      AKA_DB=str(folder/("demo.db" if args.demo else "local.db")))
    import app, worker
    class Demo:
        def structured(self, instructions, data, schema, tokens):
            time.sleep(.8)
            if "specialists" in data:
                return {"assignments":[{"agent":next(iter(data["specialists"])), "task":"Демо даалгавар"}]}
            return dict(draft="Демо ноорог",message="Демо мессеж",memory="Демо тэмдэглэл")
        def generate(self, model, instructions, context):
            time.sleep(0.8)
            return "Демо горим. AI ажиллахгүй. Агентын үүрэг — " + context.rsplit("Таны үүрэг. ",1)[-1].split("\n")[0]
    provider = Demo() if args.demo else LocalOnly()
    server = uvicorn.Server(uvicorn.Config(app.app,host="127.0.0.1",port=8000))
    def work():
        while not server.started:
            time.sleep(.1)
        print("Owner token for this session:", token, flush=True)
        if not args.no_browser:
            webbrowser.open("http://127.0.0.1:8000/#key="+token) # A fragment is never sent over the network.
        worker.loop(provider, lambda: time.sleep(.5), lambda: server.should_exit)
    threading.Thread(target=work,daemon=True).start()
    server.run()

if __name__ == "__main__":
    main()
