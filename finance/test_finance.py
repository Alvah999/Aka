"""Browser test of the finance app, with the security rules from vercel.json: python finance/test_finance.py [WIDTH]"""
import functools
import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make import build

WIDTH = int(sys.argv[1]) if len(sys.argv) > 1 else 390
HEADERS = json.loads((HERE/"vercel.json").read_text(encoding="utf-8"))["headers"][0]["headers"]

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def end_headers(self):
        for h in HEADERS: self.send_header(h["key"], h["value"])
        super().end_headers()
Quiet.extensions_map = {**Quiet.extensions_map, ".js": "text/javascript", ".webmanifest": "application/manifest+json"}

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, sync_playwright() as play:
    site = Path(tmp)/"site"; build(site)
    assert "claude" not in "".join((site/f).read_text(encoding="utf-8").lower() for f in ("index.html", "app.js", "sw.js")), "The finance app must not depend on Claude"
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    browser = play.chromium.launch(); problems, asked = [], []
    def device():
        context = browser.new_context(viewport=dict(width=WIDTH, height=900), accept_downloads=True)
        context.on("request", lambda r: asked.append(r.url))
        return context
    def open_page(context):
        page = context.new_page(); page.set_default_timeout(15000)
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("console", lambda m: m.type == "error" and problems.append(m.text))
        page.goto(url); expect(page.locator("#net")).to_be_visible(); return page
    def fits(page): assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), "The page is wider than the screen"
    def rows(page, n): expect(page.locator(".entry")).to_have_count(n)

    phone = device(); page = open_page(phone); fits(page); expect(page.locator("#hint")).to_be_visible()
    page.click("[data-category=Тээвэр]"); expect(page.locator("#error")).to_contain_text("дүнгээ"); rows(page, 0)
    page.type("#entryAmount", "50000"); expect(page.locator("#entryAmount")).to_have_value("50,000"); page.click("[data-category=Хүнс]"); rows(page, 1)
    page.click("[data-kind=income]"); page.type("#entryAmount", "1200000.5"); page.click("[data-category=Цалин]"); rows(page, 2)
    expect(page.locator("#net")).to_contain_text("1.2 сая"); expect(page.locator("#half .slot")).to_have_count(6); fits(page)
    page.click("#addType"); page.fill("#newType", "<b>Кофе</b>"); page.press("#newType", "Enter"); expect(page.locator("#chips")).to_contain_text("<b>Кофе</b>")
    page.click("[data-kind=expense]"); page.click("#removeType"); page.click("[data-hide=Тээвэр]"); expect(page.locator("[data-hide]")).to_have_count(2); page.click("#removeType")
    page.locator("[data-delete]").first.click(); rows(page, 1); page.click("#undo button"); rows(page, 2)
    tiles = page.locator("#ledger .tiles").inner_text()
    page.click("[data-view=save]"); page.type("#saveAmount", "200000"); page.click("[data-save=saving]"); expect(page.locator("#savedTotal")).to_contain_text("200,000")
    page.type("#saveAmount", "300000"); page.click("[data-save=withdraw]"); expect(page.locator("#error")).to_contain_text("200,000")
    page.fill("#saveAmount", "50000"); page.click("[data-save=withdraw]"); expect(page.locator("#savedTotal")).to_contain_text("150,000"); fits(page)
    page.click("[data-view=money]"); assert page.locator("#ledger .tiles").inner_text() == tiles, "Savings are separate"
    # A second tab adds, the first follows, and nothing is lost.
    other = open_page(phone); rows(other, 2); other.type("#entryAmount", "7000"); other.click("[data-category=Хүнс]"); rows(other, 3); rows(page, 3)
    page.type("#entryAmount", "8000"); page.click("[data-category=Хүнс]"); rows(page, 4); rows(other, 4); other.close()
    # Kept after closing, and opens without internet.
    page.evaluate("navigator.serviceWorker.ready.then(()=>1)"); page.reload(); rows(page, 4)
    phone.set_offline(True); server.shutdown(); page.reload(); rows(page, 4)
    page.type("#entryAmount", "900"); page.click("[data-category=Хүнс]"); rows(page, 5)
    page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-finance-app-{WIDTH}.png"), full_page=True)
    with page.expect_download() as got: page.click("#backup")
    file = Path(tmp)/"backup.json"; got.value.save_as(file); saved = json.loads(file.read_text(encoding="utf-8"))
    assert len(saved["entries"]) == 7 and saved["types"], saved
    # The backup moves everything to another device, once. A backup from AKA OS works too.
    problems_before = list(problems)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    tablet = device(); page = open_page(tablet); rows(page, 0)
    for text in ("7 бичилт", "Шинэ бичилт алга"):
        page.set_input_files("#file", str(file)); expect(page.locator("#undo")).to_contain_text(text); rows(page, 5)
    expect(page.locator("#chips [data-category=Тээвэр]")).to_have_count(0)
    old = Path(tmp)/"AKA-old.json"; day = saved["entries"][0]["day"]
    old.write_text(json.dumps(dict(saved=day, missions=[], posts=[], entries=[dict(day=day, kind="expense", amount="1500", category="Хүнс", note="", created=5)])), encoding="utf-8")
    page.set_input_files("#file", str(old)); expect(page.locator("#undo")).to_contain_text("1 бичилт"); rows(page, 6)
    for bad in ("not json", '{"entries":[{"day":"2027-01-01","kind":"expense","amount":"-5"}]}'):
        old.write_text(bad, encoding="utf-8"); page.set_input_files("#file", str(old)); expect(page.locator("#error")).to_contain_text("файл"); rows(page, 6)
    assert all(u.startswith((url, "blob:", "data:")) for u in asked), [u for u in asked if not u.startswith(url)]
    assert not problems, problems
    print("finance app ok at", WIDTH)
