"""Browser test of the finance app, with the security rules from vercel.json: python finance/test_finance.py [WIDTH]"""
import json
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make import build

WIDTH = int(sys.argv[1]) if len(sys.argv) > 1 else 390
PASS = "миний нууц 2027"
with socket.socket() as s:
    s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, sync_playwright() as play:
    site, store = Path(tmp)/"site", Path(tmp)/"store.json"; build(site)
    assert "claude" not in "".join((site/f).read_text(encoding="utf-8").lower() for f in ("index.html", "app.js", "sw.js")), "The finance app must not depend on Claude"
    def serve():
        p = subprocess.Popen(["node", str(HERE/"test_server.mjs"), str(site), str(store), str(PORT)], stdout=subprocess.PIPE, text=True); assert p.stdout.readline().strip() == "ready"; return p
    def stop(p): p.kill(); p.wait()
    server = serve(); url = f"http://127.0.0.1:{PORT}/"
    try:
        browser = play.chromium.launch(); problems, asked = [], []
        def device():
            context = browser.new_context(viewport=dict(width=WIDTH, height=900), accept_downloads=True)
            context.on("request", lambda r: asked.append(r.url)); return context
        def open_page(context):
            page = context.new_page(); page.set_default_timeout(15000); page.on("pageerror", lambda e: problems.append(str(e)))
            page.on("console", lambda m: m.type == "error" and "api/book" not in m.location.get("url", "") and problems.append(m.text))
            page.goto(url); expect(page.locator("#net")).to_be_visible(); return page
        def fits(page): assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), "The page is wider than the screen"
        def rows(page, n): expect(page.locator(".entry")).to_have_count(n, timeout=15000)
        def tiles(page): return [b.get_attribute("title").replace("\u00a0", " ") for b in page.locator("#ledger .tiles b").all()]
        def kind(page, name): page.click(f"[data-kind={name}]")
        def spend(page, amount, name="Хүнс"): page.fill("#entryAmount", amount); page.click(f"[data-category={name}]")

        phone = device(); page = open_page(phone); fits(page); expect(page.locator("#hint")).to_be_visible()
        page.click("[data-category=Тээвэр]"); expect(page.locator("#error")).to_contain_text("дүнгээ"); rows(page, 0)
        page.type("#entryAmount", "50000"); expect(page.locator("#entryAmount")).to_have_value("50,000"); page.click("[data-category=Хүнс]"); rows(page, 1)
        kind(page, "income"); page.type("#entryAmount", "1200000.5"); page.click("[data-category=Цалин]"); rows(page, 2); expect(page.locator("#half .slot")).to_have_count(6)
        page.click("#addType"); page.fill("#newType", "<b>Кофе</b>"); page.press("#newType", "Enter"); expect(page.locator("#chips")).to_contain_text("<b>Кофе</b>")
        kind(page, "expense"); page.click("#removeType"); page.click("[data-hide=Тээвэр]"); expect(page.locator("[data-hide]")).to_have_count(2); page.click("#removeType")
        page.locator("[data-delete]").first.click(); rows(page, 1); page.click("#undo button"); rows(page, 2); plain = tiles(page)
        # Savings are an outcome. The switch takes them out of every number, chart and row.
        kind(page, "saving"); expect(page.locator("#kept")).to_be_visible(); fits(page)
        page.type("#entryAmount", "200000"); page.click("[data-save=saving]"); expect(page.locator("#savedTotal")).to_contain_text("200,000"); rows(page, 3)
        assert tiles(page) == ["1,200,000.5 ₮", "950,000.5 ₮", "250,000 ₮"], tiles(page)
        expect(page.locator("#growth")).to_be_visible(); page.click("[data-only='*saving']"); rows(page, 1); page.click("#items [data-only='']"); rows(page, 3)
        page.type("#entryAmount", "300000"); page.click("[data-save=withdraw]"); expect(page.locator("#error")).to_contain_text("200,000")
        page.fill("#entryAmount", "50000"); page.click("[data-save=withdraw]"); rows(page, 4); assert tiles(page)[2] == "200,000 ₮", tiles(page)
        page.click("#counted"); expect(page.locator("#counted")).to_have_attribute("aria-checked", "false"); rows(page, 2); assert tiles(page) == plain, (tiles(page), plain); expect(page.locator("#growth")).to_have_count(0)
        page.reload(); rows(page, 2); page.click("#counted"); rows(page, 4)
        # A month where more is taken out than put in: no negative outcome, and the balance grows.
        month = page.input_value("#month"); page.click("#nextMonth"); expect(page.locator("#items")).to_contain_text("алга"); kind(page, "saving"); page.click("#more summary"); page.fill("#entryDay", page.input_value("#month") + "-02"); page.fill("#entryAmount", "150000"); page.click("[data-save=withdraw]"); rows(page, 1)
        assert tiles(page) == ["0 ₮", "150,000 ₮", "0 ₮"], tiles(page); page.locator("[data-delete]").click(); rows(page, 0); page.fill("#entryDay", month + "-01"); page.click("#more summary"); page.click("#prevMonth"); rows(page, 4)
        # A second tab adds, the first follows, and nothing is lost.
        kind(page, "expense"); other = open_page(phone); rows(other, 4); spend(other, "7000"); rows(other, 5); rows(page, 5); spend(page, "8000"); rows(page, 6); rows(other, 6); other.close()
        # Kept after closing, and opens without internet.
        page.evaluate("navigator.serviceWorker.ready.then(()=>1)"); page.reload(); rows(page, 6); phone.set_offline(True); stop(server); page.reload(); rows(page, 6); spend(page, "900"); page.wait_for_timeout(300); expect(page.locator("#items")).to_contain_text("900")
        page.locator("#items [data-all]").click(); rows(page, 7); page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-finance-app-{WIDTH}.png"), full_page=True)
        page.click("#cloud"); expect(page.locator("#syncNote")).to_contain_text("Интернэтгүй")
        with page.expect_download() as got: page.click("#backup")
        file = Path(tmp)/"backup.json"; got.value.save_as(file); saved = json.loads(file.read_text(encoding="utf-8")); assert len(saved["entries"]) == 7 and saved["types"], saved
        server = serve(); phone.set_offline(False)
        # A new version shows itself in an app that is already open, and the entries stay.
        # Use a separate copy of the site so this check cannot reload the page used later.
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); update_port = s.getsockname()[1]
        update_site = Path(tmp)/"update-site"; build(update_site)
        update_server = subprocess.Popen(["node", str(HERE/"test_server.mjs"), str(update_site), str(Path(tmp)/"update-store.json"), str(update_port)], stdout=subprocess.PIPE, text=True); assert update_server.stdout.readline().strip() == "ready"
        try:
            late = browser.new_context(viewport=dict(width=WIDTH, height=900)); stale = late.new_page(); stale.set_default_timeout(15000); stale.goto(f"http://127.0.0.1:{update_port}/"); expect(stale.locator("#net")).to_be_visible()
            stale.evaluate("navigator.serviceWorker.ready.then(()=>1)"); spend(stale, "77"); rows(stale, 1); stale.reload(); rows(stale, 1); before = {n: (update_site/n).read_bytes() for n in ("sw.js", "index.html")}
            name = before["sw.js"].split(b"CACHE='")[1].split(b"'")[0]; (update_site/"index.html").write_bytes(before["index.html"].replace(b"</main>", b'<p id="fresh">2</p></main>')); (update_site/"sw.js").write_bytes(before["sw.js"].replace(name, b"aka-finance-next"))
            stale.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); expect(stale.locator("#fresh")).to_be_visible(timeout=15000); rows(stale, 1); late.close()
        finally:
            stop(update_server)
        # Backups still work, once. A backup from AKA OS works too.
        old = Path(tmp)/"AKA-old.json"; day = saved["entries"][0]["day"]
        extra = device(); spare = open_page(extra); rows(spare, 0)
        for text in ("7 бичилт", "Шинэ бичилт алга"): spare.set_input_files("#file", str(file)); expect(spare.locator("#undo")).to_contain_text(text)
        old.write_text(json.dumps(dict(saved=day, missions=[], posts=[], entries=[dict(day=day, kind="expense", amount="1500", category="Хүнс", note="", created=5)])), encoding="utf-8")
        spare.set_input_files("#file", str(old)); expect(spare.locator("#undo")).to_contain_text("1 бичилт")
        for bad in ("not json", '{"entries":[{"day":"2027-01-01","kind":"expense","amount":"-5"}]}'): old.write_text(bad, encoding="utf-8"); spare.set_input_files("#file", str(old)); expect(spare.locator("#error")).to_contain_text("файл")

        # Sync. The first device chooses the passcode.
        def count(p): return p.evaluate("Object.keys(JSON.parse(localStorage['aka-finance']).entries).length")
        def until(p, n):
            for _ in range(150):
                if count(p) == n: return
                p.wait_for_timeout(100)
            raise AssertionError((count(p), n))
        def now(p): p.click("#cloud"); p.click("#syncNow"); expect(p.locator("#syncNote")).to_contain_text("Бүгд шинэ"); p.click("#syncClose")
        on = lambda p: expect(p.locator("#cloud")).to_have_attribute("data-state", "on", timeout=15000)
        page.click("#cloud"); expect(page.locator("#again")).to_be_visible(); page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-finance-sync-{WIDTH}.png"))
        page.fill("#pass", PASS); page.fill("#again", "өөр нууц үг 1"); page.click("#syncForm button"); expect(page.locator("#syncNote")).to_contain_text("адилхан биш"); assert not store.exists()
        page.fill("#again", PASS); page.click("#syncForm button"); expect(page.locator("#syncNow")).to_be_visible(timeout=15000); page.click("#syncClose"); on(page); fits(page)
        kept = store.read_text(encoding="utf-8"); assert not any(w in kept for w in ("Хүнс", "1200000", PASS, "entries")) and json.loads(kept)["auth"] not in page.evaluate("localStorage['aka-finance-sync']"), "The server must not be able to read anything"
        # Another device with the same restored backup and one more entry: a wrong passcode changes nothing, the right one joins both without doubles.
        spare.click("#cloud"); expect(spare.locator("#syncForm")).to_be_visible(); expect(spare.locator("#again")).to_be_hidden(); spare.fill("#pass", "буруу нууц үг"); spare.click("#syncForm button"); expect(spare.locator("#syncNote")).to_contain_text("буруу", timeout=15000); assert store.read_text(encoding="utf-8") == kept
        spare.fill("#pass", PASS); spare.click("#syncForm button"); expect(spare.locator("#syncNow")).to_be_visible(timeout=15000); spare.click("#syncClose"); until(spare, 8); now(page); until(page, 8)
        spend(spare, "1111"); on(spare); now(page); expect(page.locator("#items")).to_contain_text("1,111"); page.locator(".entry", has_text="1,111").locator("[data-delete]").click(); on(page); until(page, 8); now(spare); until(spare, 8)
        # Both change while one is offline: both changes stay, and a deleted entry does not come back.
        extra.set_offline(True); spend(spare, "2222"); expect(spare.locator("#cloud")).to_have_attribute("data-state", "wait"); spend(page, "3333"); on(page); page.click("#items [data-all]"); page.locator(".entry", has_text="8,000").locator("[data-delete]").click(); page.wait_for_timeout(1500); on(page)
        extra.set_offline(False); on(spare); until(spare, 9); now(page); until(page, 9); assert page.evaluate("book_.canon(book_.whole())") == spare.evaluate("book_.canon(book_.whole())"), "The devices differ"
        # The same moment on both.
        spend(page, "4444"); spend(spare, "5555"); page.wait_for_timeout(2500); now(page); now(spare); now(page); until(page, 11); until(spare, 11)
        # Types follow too, and a reload stays joined.
        page.click("#addType"); page.fill("#newType", "Кафе"); page.press("#newType", "Enter"); expect(page.locator("#chips")).to_contain_text("Кафе"); page.wait_for_timeout(1500); on(page); spare.reload(); expect(spare.locator("#chips")).to_contain_text("Кафе", timeout=15000); on(spare)
        # Strangers, and a storage that was emptied.
        def raw(method, token="", body=None):
            try: return urllib.request.urlopen(urllib.request.Request(url + "api/book", method=method, data=body, headers={"Authorization": "Bearer " + token} if token else {}), timeout=10).status
            except urllib.error.HTTPError as e: return e.code
        good = json.dumps(dict(etag="", salt="0"*32, data="AAAA")).encode(); assert raw("PUT", "", good) == 401 and raw("PUT", "a"*64, good) == 401 and raw("GET", "a"*64) == 401 and raw("DELETE", "a"*64) == 401
        store.unlink(); spend(page, "6666"); page.wait_for_timeout(1800); now(page); assert store.exists(); until(page, 12)
        page.click("#cloud"); page.click("#unlink"); expect(page.locator("#cloud")).to_have_attribute("data-state", "off"); until(page, 12)
        assert all(u.startswith((url, "blob:", "data:")) for u in asked), [u for u in asked if not u.startswith(url)]
        assert not problems, problems
        print("finance app ok at", WIDTH)
    finally:
        stop(server)
