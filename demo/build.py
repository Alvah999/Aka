"""Build the static sample for GitHub Pages: python demo/build.py OUTPUT_FOLDER

It reuses the real pages. Only the server is replaced, by demo.js with made-up data.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent/"backend"
CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; media-src blob:; connect-src 'none'; form-action 'none'; base-uri 'none'")
NOTE = ('<div style="background:#f0edfc;color:#5438b0;text-align:center;padding:8px 14px;font-size:13px;font-weight:600">'
        'Демо · зохиомол мэдээлэл, AI ажиллахгүй. Жинхэнэ AKA OS таны компьютер дээр ажиллана.</div>\n')

def swap(text, *pairs):
    for old, new in pairs:
        if old not in text:
            raise SystemExit("The page changed, update demo/build.py: " + old)
        text = text.replace(old, new)
    return text

def data():
    """Teams, people and prompts, read from the real backend."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ.update(AKA_DB=str(Path(tmp)/"demo.db"), AKA_MEDIA_DIR=tmp)
        for key in ("AKA_DATABASE_URL", "AKA_REDIS_URL"):
            os.environ.pop(key, None)
        sys.path.insert(0, str(BACKEND))
        import app
        import prompts
        import teams
        from profiles import FORMATS, PROFILES
        roles = dict(app.ROSTER)
    # JavaScript's \\b knows only Latin letters, so word edges are spelled out for Cyrillic.
    letter = r"[\p{L}\p{N}_]"
    edge = f"(?:(?<={letter})(?!{letter})|(?<!{letter})(?={letter}))"
    return dict(teams=teams.TEAMS, quick=teams.QUICK, rules={k: r.replace(r"\b", edge) for k, r in teams.RULES.items()}, roles=roles,
                duties={n: PROFILES[n]["instructions"] for n in roles}, formats=FORMATS,
                prompt=prompts.RULES, audit=prompts.AUDIT, recheck=prompts.RECHECK,
                write=dict(tech="Технологийн богино видео зохиол бич. Таван богино мөр.", info="Баримтад тулгуурласан мэдээллийн пост бич. Дөрвөн богино мөр."))

def build(out):
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(BACKEND/"static", out/"static", dirs_exist_ok=True)
    (out/".nojekyll").write_text("")
    (out/"demo.js").write_text("window.DEMO=" + json.dumps(data(), ensure_ascii=False) + ";\n"
                               + (HERE/"demo.js").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    shell = out/"static"/"shell.js"
    shell.write_text(swap(shell.read_text(encoding="utf-8"),
        ("'/personal'", "'personal.html'"), ("'/'", "'index.html'"), ('href="/"', 'href="index.html"'),
        ("page===location.pathname", "page===(location.pathname.split('/').pop()||'index.html')")),
        encoding="utf-8", newline="\n")
    for source, target in (("command.html", "index.html"), ("personal.html", "personal.html")):
        text = (BACKEND/source).read_text(encoding="utf-8")
        text = swap(text, ("<title>AKA OS</title>", '<title>AKA OS · Демо</title>\n<meta name="robots" content="noindex">\n'
                           '<meta http-equiv="Content-Security-Policy" content="' + CSP + '">'),
                    ("<header></header>", NOTE + "<header></header>"), ('id="login"', 'id="login" hidden'),
                    ('<script src="/static/shell.js">', '<script src="demo.js"></script>\n<script src="static/shell.js">'),
                    ('href="/static/', 'href="static/'))
        text = text.replace("import('/static/", "import('./static/")
        (out/target).write_text(text, encoding="utf-8", newline="\n")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]).resolve())
