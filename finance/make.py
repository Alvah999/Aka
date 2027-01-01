"""Build the finance app: python finance/make.py OUTPUT_FOLDER

The same finance page as in AKA OS, on its own: no Claude, no AI, no server and no login.
Everything typed stays in the browser of that device. Publish the folder on any static host, such as Vercel.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

def part(text, start, end):
    """The text from start up to end. Stops the build when the page has changed."""
    if text.count(start) != 1 or end not in text[text.index(start):]:
        raise SystemExit("The page changed, update finance/make.py: " + start)
    return text[text.index(start):text.index(end, text.index(start))]

def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit("The page changed, update finance/make.py: " + old)
    return text.replace(old, new)

def build(out):
    page = (ROOT/"backend"/"personal.html").read_text(encoding="utf-8")
    shell = (ROOT/"backend"/"static"/"shell.js").read_text(encoding="utf-8")
    server = (ROOT/"web"/"server.js").read_text(encoding="utf-8")
    section = part(page, '<section id="finance" hidden>', '<details class="box bank">') + "</section>"
    section = swap(section, '<section id="finance" hidden><h1>Санхүү</h1>', '<section id="finance">')
    rules = part(server, "const today=", "// Content plan")
    rules = swap(rules, part(rules, "function dashboard(month){", "// Types the owner"),
        "const dashboard=month=>({months:halfYear(month).map(m=>({month:m,income:text(sum(of(m,'income'))),expense:text(sum(of(m,'expense')))}))})\n")
    answer = part(server, " if(path==='dashboard')", " if(path==='video')")
    view = part(page, "const tugrik=", "const missionStates=")
    view = swap(view, "$('month').value=$('sumMonth').value=", "$('month').value=")
    app = ("".join(part(shell, name, "\n") + "\n" for name in ("const $=", "const esc="))
        + part(page, "const ub=", "\n") + "\n"
        + swap((HERE/"store.js").read_text(encoding="utf-8"), "/* RULES */", rules + "async function answer(path,q,b){\n" + answer + "}\n")
        + part(page, "async function run(fn){", "const openTab=")
        + part(page, "const compact=", "const item=") + part(page, "const scale=", "$('sumMonth').onchange")
        + view + (HERE/"page.js").read_text(encoding="utf-8"))
    logo = part(shell, "<svg", "AKA OS</a>")
    html = swap(swap((HERE/"index.html").read_text(encoding="utf-8"), "<!-- LOGO -->", logo), "<!-- FINANCE -->", section)
    out.mkdir(parents=True, exist_ok=True)
    files = {"index.html": html, "app.js": app, "style.css": (ROOT/"backend"/"static"/"style.css").read_text(encoding="utf-8") + (HERE/"extra.css").read_text(encoding="utf-8"),
             "manifest.webmanifest": (HERE/"manifest.webmanifest").read_text(encoding="utf-8"), "vercel.json": (HERE/"vercel.json").read_text(encoding="utf-8")}
    for name, text in files.items():
        (out/name).write_text(text, encoding="utf-8", newline="\n")
    for icon in (HERE/"icons").glob("*.png"):
        shutil.copyfile(icon, out/icon.name)
    kept = sorted(f.name for f in out.iterdir() if f.suffix in (".html", ".js", ".css", ".png", ".webmanifest") and f.name != "sw.js")
    version = hashlib.sha256(b"".join((out/name).read_bytes() for name in kept)).hexdigest()[:12]
    worker = (HERE/"sw.js").read_text(encoding="utf-8")
    (out/"sw.js").write_text(swap(swap(worker, "VERSION", version), "[/* FILES */]", json.dumps(["./"] + [n for n in kept if n != "index.html"])), encoding="utf-8", newline="\n")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]).resolve())
