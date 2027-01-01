"""Browser test of the publisher with a pretend Buffer: python social/test_social.py [WIDTH]"""
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

WIDTH = int(sys.argv[1]) if len(sys.argv) > 1 else 390
HERE = Path(__file__).resolve().parent
server = subprocess.Popen(["node", str(HERE/"test_server.mjs")], stdout=subprocess.PIPE, text=True)
try:
    url = f"http://127.0.0.1:{server.stdout.readline().strip()}/"
    ask = lambda path: json.load(urllib.request.urlopen(url + "test/" + path))
    def raw(headers={}, data=None, query=""):
        try: return urllib.request.urlopen(urllib.request.Request(url + "api/buffer" + query, data=data, headers=headers)).status
        except urllib.error.HTTPError as e: return e.code
    with sync_playwright() as play:
        browser = play.chromium.launch(); problems = []
        page = browser.new_page(viewport=dict(width=WIDTH, height=900)); page.set_default_timeout(20000)
        page.on("pageerror", lambda e: problems.append(str(e)))
        given = dict(text="Эхний аягыг хамт барья ☕ <b>x</b>\n#кофе", headline="Эхний аягыг хамт барья", title="Кофе <шоп>", slides=["Сайн байна уу", "Бид нээгдлээ"])
        page.goto(url + "#post=" + base64.urlsafe_b64encode(json.dumps(given, ensure_ascii=False).encode()).decode().rstrip("="))
        assert "#" not in page.url, "The post must not stay in the address"
        def enter(code): page.fill("#passcode", code); page.click("#enter button")
        enter("correct horse нууц"); expect(page.locator("#note")).to_contain_text("Тохиргоо дутуу")
        ask("setup"); enter("wrong"); expect(page.locator("#note")).to_contain_text("буруу"); expect(page.locator("#desk")).to_be_hidden()
        assert raw() == 401 and raw(data=b"{}") == 401 and raw(data=b"x", query="?upload=org1") == 401, "Nothing works without the passcode"
        ask("key/" + urllib.parse.quote("••••••••")); enter("correct horse нууц"); expect(page.locator("#note")).to_contain_text("түлхүүр биш"); assert "•" * 8 not in page.inner_text("#note")
        ask("key/old-key"); enter("correct horse нууц"); expect(page.locator("#note")).to_contain_text("буруу эсвэл"); problems.clear(); ask("key/test-key")
        enter("correct horse нууц"); expect(page.locator("#desk")).to_be_visible(); expect(page.locator("#text")).to_have_value(given["text"])
        expect(page.locator("#channels")).to_contain_text("<b>ig</b>"); expect(page.locator("#c-li")).to_be_disabled()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), "The page is wider than the screen"
        page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-social-{WIDTH}.png"), full_page=True)
        assert not ask("state")["posts"], "Nothing is posted before the button"
        page.fill("#text", "Хаяг: [хаяг]"); page.click("#send"); expect(page.locator("#note")).to_contain_text("[ ]"); page.fill("#text", given["text"])
        # A draft for Instagram: a picture.
        page.click("[data-when=draft]"); page.uncheck("#c-yt"); page.click("#send"); expect(page.locator("#results .ok")).to_contain_text("ноорогт")
        state = ask("state"); first = state["posts"][0]
        assert first["saveToDraft"] and first["metadata"]["instagram"] == dict(type="post", shouldShareToFeed=True) and first["text"] == given["text"], first
        picture = state["assets"][first["assets"][0]["image"]["id"]]; assert picture["name"] == "aka.jpg" and picture["size"] > 20000, picture
        # Now, to both. One network refuses; only that one is repeated.
        ask("refuse/ig"); page.click("[data-when=now]"); page.check("#c-ig"); page.check("#c-yt"); page.click("#send")
        expect(page.locator("#results .bad")).to_contain_text("Not allowed", timeout=40000); expect(page.locator("#results .ok")).to_contain_text("нийтлэгдлээ", timeout=40000)
        state = ask("state"); short = state["posts"][1]; film = state["assets"][short["assets"][0]["video"]["id"]]
        assert short["mode"] == "shareNow" and short["metadata"]["youtube"]["title"] == "Кофе шоп" and "<" not in short["text"], short
        assert 20000 < film["size"] < 4.4e6 and film["name"] in ("aka.webm", "aka.mp4"), film
        expect(page.locator("#c-yt")).not_to_be_checked(); expect(page.locator("#c-ig")).to_be_checked()
        ask("refuse/"); page.click("[data-when=later]"); page.fill("#due", "2020-01-01T10:00"); page.click("#send"); expect(page.locator("#note")).to_contain_text("Ирээдүйн")
        page.fill("#due", time.strftime("%Y-%m-%dT%H:%M", time.localtime(time.time()+86400))); page.click("#send"); expect(page.locator("#results .ok")).to_contain_text("товлогдлоо")
        posts = ask("state")["posts"]; assert len(posts) == 3 and posts[2]["mode"] == "customScheduled" and posts[2]["dueAt"].endswith("Z"), posts
        # Own photo, and a file that is too big.
        page.set_input_files("#media", str(HERE/"icon.png")); expect(page.locator("#picked")).to_contain_text("зураг"); page.click("#plain")
        page.set_input_files("#media", dict(name="big.mp4", mimeType="video/mp4", buffer=b"0"*4_500_000)); expect(page.locator("#note")).to_contain_text("4 MB")
        page.reload(); expect(page.locator("#desk")).to_be_visible(); page.click("#leave"); expect(page.locator("#enter")).to_be_visible(); expect(page.locator("#desk")).to_be_hidden()
        assert not problems, problems
        browser.close()
finally:
    server.kill()
print("publisher ok at", WIDTH)
