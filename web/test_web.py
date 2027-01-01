"""Browser test of the web app with a stand-in for claude.ai: python web/test_web.py [WIDTH]

No account, no AI and no network. Two pages share one store, like a phone and an iPad.
"""
import base64
import functools
import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make import build

WIDTH = int(sys.argv[1]) if len(sys.argv) > 1 else 390
CLAUDE = r"""
(()=>{const KEY='store',all=()=>JSON.parse(localStorage.getItem(KEY)||'{}'),subs=new Set()
const keep=s=>{localStorage.setItem(KEY,JSON.stringify(s));subs.forEach(f=>f())};addEventListener('storage',()=>subs.forEach(f=>f()))
const snap=(p,d)=>({id:p.split('/').pop(),exists:!!d,data:()=>d,metadata:{fromCache:false}})
const check=(p,even)=>{const n=p.split('/').length;if((n%2===0)!==even||p.split('/').some(x=>!/^[\w\-.~:@+]+$/.test(x)))throw TypeError('bad path '+p);if(!p.startsWith('data/users/me/'))throw Error('outside private storage: '+p)}
const doc=p=>(check(p,true),{id:p.split('/').pop(),get:async()=>snap(p,all()[p]),
 set:async d=>{const s=all();s[p]=JSON.parse(JSON.stringify(d));keep(s)},
 update:async d=>{const s=all();if(!s[p])throw {code:'invalid_argument'};Object.assign(s[p],JSON.parse(JSON.stringify(d)));keep(s)},
 delete:async()=>{const s=all();delete s[p];keep(s)},
 acquire:async o=>{const s=all(),l=s['lease:'+p];if(l&&l.until>Date.now()&&l.holder!==o.holder)return {acquired:false};s['lease:'+p]={holder:o.holder,until:Date.now()+o.ttlMs};keep(s);return {acquired:true}},
 onSnapshot:f=>{let old;const run=()=>{const t=JSON.stringify(all()[p]);if(t!==old||old===undefined){old=t||'';f(snap(p,all()[p]))}};setTimeout(run);subs.add(run);return()=>subs.delete(run)}})
const collection=p=>{check(p,false);const mine=()=>Object.entries(all()).filter(([k])=>k.startsWith(p+'/')&&k.split('/').length===p.split('/').length+1).map(([k,d])=>snap(k,d))
 return {doc:i=>doc(p+'/'+i),get:async()=>({docs:mine()}),onSnapshot:f=>{let old=new Map(),first=true;const run=()=>{const now=new Map(mine().map(d=>[d.id,d])),ch=[]
  for(const [k,d] of now)if(JSON.stringify(old.get(k)?.data())!==JSON.stringify(d.data()))ch.push({type:old.has(k)?'modified':'added',doc:d});for(const [k,d] of old)if(!now.has(k))ch.push({type:'removed',doc:d})
  old=now;if(ch.length||first){first=false;f({docs:[...now.values()],docChanges:()=>ch,metadata:{fromCache:false}})}};setTimeout(run);subs.add(run);return()=>subs.delete(run)}}}
const calls=p=>localStorage.setItem('calls',JSON.stringify([...JSON.parse(localStorage.getItem('calls')||'[]'),p]))
const think=(p,o)=>new Promise((ok,no)=>{calls(p);const f=localStorage.getItem('fail');if(f){localStorage.removeItem('fail');return setTimeout(()=>no({code:f}),150)}
 o?.signal?.addEventListener('abort',()=>no({code:'cancelled'}));setTimeout(ok,Number(localStorage.getItem('slow')||120))})
const sample=async(p,o)=>{await think(p,o);const n=/Таны үүрэг\. (\S+):/.exec(p)?.[1];return {truncated:false,text:(p.includes('Засварын хүсэлт:')?'ЗАССАН ':'')+(n||'Бичвэр')+' <b>ноорог</b>\n'+(n==='Сүлд'?'ЗАСВАР: Уянга — богино болго\n':'')+'ТОВЧ: бэлэн'}}
sample.json=async(p,o)=>{await think(p,o);if(p.includes('"headline"'))return {headline:'Гарчиг <i>',title:'Видео',slides:['Нэг','Хоёр',5]};return [{agent:'Билгүүн',task:'Зах зээлийг тодорхойл'},{agent:'Хэн ч биш',task:'x'}]}
const has={db:{doc,collection},user:{id:async()=>'me'},sample,downloads:{save:async r=>{(window.saved||=[]).push({name:r.filename,text:typeof r.data==='string'?r.data:await r.data.text()})}}}
window.claude={use:async n=>has[n]||null}})()
"""

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def end_headers(self):
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src data: blob:; connect-src 'self'")
        super().end_headers()
Quiet.extensions_map = {**Quiet.extensions_map, ".js": "text/javascript"}

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, sync_playwright() as play:
    build(Path(tmp))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=tmp))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    browser = play.chromium.launch(args=["--enable-unsafe-swiftshader"])
    context = browser.new_context(viewport=dict(width=WIDTH, height=844 if WIDTH < 700 else 1000), has_touch=WIDTH < 1300, is_mobile=WIDTH < 1300)
    context.add_init_script(CLAUDE)
    problems = []
    def open_page():
        page = context.new_page()
        page.set_default_timeout(20000)
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("console", lambda m: m.type == "error" and problems.append(m.text))
        page.goto(url)
        expect(page.locator("#stop")).to_be_visible(timeout=30000)
        return page
    def stored(page, part): return page.evaluate("p=>Object.entries(JSON.parse(localStorage.store||'{}')).filter(([k])=>k.includes(p)&&!k.startsWith('lease')).map(([,v])=>v)", part)
    def calls(page): return page.evaluate("JSON.parse(localStorage.calls||'[]')")
    def until(page, test):
        # The page's security rules block the usual wait_for_function.
        for _ in range(100):
            if page.evaluate(test): return
            page.wait_for_timeout(100)
        raise AssertionError(test)
    def fits(page): assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), "The page is wider than the screen"
    def order(page, brief, **choice):
        page.click("#create"); page.fill("#brief", brief)
        if choice:
            page.evaluate("document.getElementById('advanced').open=true")
            for key, value in choice.items(): page.select_option("#" + key, value)
        page.click("#newMission .primary"); expect(page.locator("#composer")).to_be_hidden()
    def press(page, name): page.locator("#now").get_by_role("button", name=name).click()

    page = open_page()
    expect(page.locator("#stage canvas")).to_be_visible(timeout=60000)
    fits(page)
    page.click("#people") # The list view: drawing 3D without a graphics card would slow the rest of the test.
    # One command becomes one finished post: written, sent back once by the reviewer, packaged, and nothing leaves before the button.
    page.fill("#postLine", "Кофе шопын нээлт"); page.press("#postLine", "Enter"); expect(page.locator("#poster")).to_contain_text("ажиллаж")
    go = page.locator("#poster [data-publish]"); expect(go).to_have_text("Нийтлэх →", timeout=30000); fits(page)
    assert len(calls(page)) == 6, len(calls(page))
    page.fill("#postLine", "Илүү товч"); page.click("#poster .command button"); expect(go).to_have_count(0); expect(go).to_have_text("Нийтлэх →", timeout=30000)
    assert len(calls(page)) == 9 and "Илүү товч" in calls(page)[6], calls(page)[6:]
    context.route("https://aka-social.vercel.app/**", lambda r: r.fulfill(body="publisher"))
    page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-poster-{WIDTH}.png"))
    with page.expect_popup() as tab: go.click()
    code = tab.value.evaluate("location.hash").removeprefix("#post="); tab.value.close(); page.bring_to_front()
    sent = json.loads(base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))); assert sent["headline"] == "Гарчиг <i>" and "ЗАССАН" in sent["text"] and sent["slides"] == ["Нэг", "Хоёр"], sent
    expect(page.locator("#poster")).to_contain_text("Сүүлийн пост"); assert stored(page, "/missions/")[0]["status"] == "completed"
    page.evaluate("localStorage.fail='rate_limited'"); page.fill("#postLine", "Дараагийн пост"); page.press("#postLine", "Enter")
    page.click("#poster [data-again]"); expect(go).to_have_text("Нийтлэх →", timeout=30000); page.click("#poster [data-drop]"); expect(page.locator("#postLine")).to_be_visible()
    page.evaluate("for(const k of Object.keys(localStorage))localStorage.removeItem(k)"); page.reload(); expect(page.locator("#stop")).to_be_visible(timeout=30000); page.click("#people")
    # A quick mission: three owner decisions, one Claude call per agent, private storage only.
    order(page, "Савлагааны шинэ санаа гарга")
    assert stored(page, "/missions/")[0]["team"] == "identity", "Cyrillic words must choose the team"
    assert not calls(page), "Nothing may run before the owner approves"
    press(page, "Ажил эхлүүлэх"); press(page, "Чиглэл батлах")
    expect(page.locator("#now").get_by_role("button", name="Дуусгах")).to_be_visible(timeout=30000)
    assert len(calls(page)) == 5, len(calls(page))
    page.click('[data-tab="missions"]'); page.locator("details.agent summary").first.click()
    expect(page.locator("details.agent pre").first).to_contain_text("<b>ноорог</b>")
    fits(page)
    page.locator('details.agent[open] [data-file*="download"]').click()
    until(page, "window.saved?.length===1")
    page.locator("details.agent[open] [data-revise]").click(); page.fill("#comment", "Илүү товч бич"); page.click("#revision .primary")
    expect(page.locator("details.agent pre").first).to_contain_text("ЗАССАН", timeout=30000)
    page.locator("#detail").get_by_role("button", name="Дуусгах").click()
    expect(page.locator("#detail .hero")).to_contain_text("Дууссан")
    # Full mission: the auditor sends one draft back once. Coordinator picks people.
    order(page, "Шинэ брэндийн стратеги бич", team="brand", speed="full", autonomy="aka")
    # With a finished task open, the office still points at the one that waits for the owner.
    page.locator("#list .mission", has_text="Савлагааны").click(); page.click('[data-tab="office"]')
    expect(page.locator("#now")).to_contain_text("Дууссан"); fits(page); page.click("#now [data-open]")
    expect(page.locator("#now")).to_contain_text("Шинэ брэндийн"); expect(page.locator("#now [data-open]")).to_have_count(0)
    page.click('[data-tab="missions"]')
    page.locator("#detail").get_by_role("button", name="Ажил эхлүүлэх").click()
    page.locator("#detail").get_by_role("button", name="Чиглэл батлах").click()
    page.locator("#detail").get_by_role("button", name="Дуусгах").wait_for()
    plan = next(m for m in stored(page, "/missions/") if m.get("plan"))
    assert [p["agent"] for p in plan["plan"]] == ["Сондор", "Билгүүн", "Сүлд"], plan["plan"]
    page.locator("#detail").get_by_role("button", name="Дуусгах").click()
    order(page, "Веб сайтын бүтэц гарга", team="brand", speed="full")
    page.locator("#detail").get_by_role("button", name="Ажил эхлүүлэх").click()
    page.locator("#detail").get_by_role("button", name="Чиглэл батлах").click()
    page.locator("#detail").get_by_role("button", name="Дуусгах").wait_for(timeout=60000)
    full = next(m for m in stored(page, "/missions/") if m.get("brief", "").startswith("Веб"))
    assert len(full["done"]) == 12 and sorted(o["agent"] for o in full["old"]) == ["Сүлд", "Уянга"], full["old"]
    page.locator("#detail").get_by_role("button", name="Дуусгах").click()
    # Claude refuses or a limit is reached: the work stops with a reason and can be restarted.
    page.evaluate("localStorage.fail='rate_limited'")
    order(page, "Түрээсийн санал бич", team="business")
    page.locator("#detail").get_by_role("button", name="Ажил эхлүүлэх").click()
    expect(page.locator("#error")).to_contain_text("хязгаарт")
    page.locator("#detail").get_by_role("button", name="Дахин бэлтгэх").click()
    # A phone that locks: the same step starts again when the page is back.
    page.evaluate("""localStorage.slow=9000;window.cover=v=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>v});document.dispatchEvent(new Event('visibilitychange'))}""")
    page.locator("#detail").get_by_role("button", name="Ажил эхлүүлэх").click()
    expect(page.locator("#progress")).to_contain_text("ажиллаж")
    # A second device opens. Both stay in step and the work is not done twice.
    before = len(calls(page))
    other = open_page()
    other.click('#people')
    expect(other.locator("#now")).to_contain_text("ажиллаж")
    page.evaluate("localStorage.slow=120")
    page.locator("#detail").get_by_role("button", name="Дуусгах").wait_for(timeout=60000)
    expect(other.locator("#now").get_by_role("button", name="Дуусгах")).to_be_visible(timeout=30000)
    assert len(calls(page)) - before == 3, "Two devices must not repeat a step"
    # Stop on one device stops the agent on the other.
    page.evaluate("localStorage.slow=4000")
    order(page, "Гэрээний төсөл бич", team="business")
    page.locator("#detail").get_by_role("button", name="Ажил эхлүүлэх").click()
    expect(page.locator("#progress")).to_contain_text("ажиллаж")
    other.click("#stop"); other.click("[data-yes]")
    expect(page.locator("#stop")).to_have_text("Сэргээх"); page.wait_for_timeout(4500)
    paused = next(m for m in stored(page, "/missions/") if m.get("brief", "").startswith("Гэрээ"))
    assert paused["status"] == "paused" and not paused["done"], paused
    page.evaluate("localStorage.slow=1000"); page.click("#stop"); expect(page.locator("#stop")).to_have_text("Зогсоох")
    page.locator("#detail").get_by_role("button", name="Ажил эхлүүлэх").click(); expect(page.locator("#progress")).to_contain_text("ажиллаж")
    other.close()
    page.evaluate("cover(true);localStorage.fail='upstream_error'"); page.wait_for_timeout(2600)
    page.evaluate("localStorage.slow=120;cover(false)")
    page.locator("#detail").get_by_role("button", name="Дуусгах").wait_for(timeout=60000)
    # Typed money: kept, added up, shown in the dashboard, removed only after a question, never sent to Claude.
    seen = len(calls(page))
    page.click('[data-tab="finance"]'); expect(page.locator("#net")).to_be_visible(); page.evaluate("document.getElementById('more').open=true"); page.type("#entryAmount", "50000"); expect(page.locator("#entryAmount")).to_have_value("50,000"); page.fill("#entryNote", "нууц-тэмдэглэл"); page.click("[data-category=Хүнс]")
    expect(page.locator("#net")).to_contain_text("50")
    page.click("[data-category=Тээвэр]"); expect(page.locator("#error")).to_contain_text("дүнгээ"); expect(page.locator(".entry")).to_have_count(1)
    page.click("[data-kind=income]"); page.type("#entryAmount", "1200000.5"); page.click("[data-category=Цалин]"); expect(page.locator(".entry")).to_have_count(2)
    fits(page)
    page.click("[data-kind=expense]"); page.click("#removeType"); expect(page.locator("[data-hide]")).to_have_count(3); page.click("[data-hide=Хүнс]"); expect(page.locator("[data-hide]")).to_have_count(2); fits(page)
    page.reload(); expect(page.locator("#stop")).to_be_visible(timeout=30000); page.click('[data-tab="finance"]'); expect(page.locator(".entry")).to_have_count(2); expect(page.locator("#chips [data-category]")).to_have_count(3)
    page.click("#addType"); page.fill("#newType", "Хуримтлал"); page.click("#saveType"); expect(page.locator("#error")).to_contain_text("тусдаа")
    page.fill("#newType", "Хүнс"); page.click("#saveType"); expect(page.locator("#chips [data-category]")).to_have_count(4); expect(page.locator("#newType")).to_have_count(0)
    page.click("#addType"); page.fill("#newType", "Кофе"); page.press("#newType", "Enter"); expect(page.locator("#chips [data-category=Кофе]")).to_be_visible(); fits(page)
    tiles = page.locator("#ledger .tiles").inner_text()
    page.click("[data-view=save]"); expect(page.locator("#entry")).to_be_hidden(); page.type("#saveAmount", "200000"); page.click("[data-save=saving]"); expect(page.locator("#savedTotal")).to_contain_text("200,000"); expect(page.locator(".entry")).to_have_count(1)
    page.type("#saveAmount", "300000"); page.click("[data-save=withdraw]"); expect(page.locator("#error")).to_contain_text("200,000")
    page.fill("#saveAmount", "50000"); page.click("[data-save=withdraw]"); expect(page.locator("#savedTotal")).to_contain_text("150,000"); expect(page.locator(".entry")).to_have_count(2); expect(page.locator("#growth .slot")).to_have_count(6); fits(page)
    page.click("[data-view=money]"); expect(page.locator(".entry")).to_have_count(2)
    assert page.locator("#ledger .tiles").inner_text() == tiles, "Savings are separate from income and spending"
    page.click("[data-view=save]")
    for left in (1, 0): page.locator("[data-delete]").first.click(); expect(page.locator(".entry")).to_have_count(left)
    page.click("[data-view=money]"); expect(page.locator(".entry")).to_have_count(2)
    page.click('[data-tab="summary"]'); expect(page.locator("#sumChart svg")).to_be_visible(); expect(page.locator("#summary .tiles")).to_contain_text("1.2 сая"); fits(page)
    page.click('[data-tab="finance"]'); page.locator("[data-delete]").first.click(); expect(page.locator(".entry")).to_have_count(1)
    page.click("#undo button"); expect(page.locator(".entry")).to_have_count(2)
    page.locator("#pace svg").hover(position=dict(x=60, y=90)); expect(page.locator("#pace .tip")).to_contain_text("Энэ сар"); expect(page.locator("#half .slot")).to_have_count(6)
    page.click("[data-only=Хүнс]"); expect(page.locator(".entry")).to_have_count(1); page.click("#items [data-only]"); expect(page.locator(".entry")).to_have_count(2)
    page.click("#prevMonth"); expect(page.locator("#ledger")).to_contain_text("Дүнгээ бичээд"); page.click("#nextMonth"); expect(page.locator(".entry")).to_have_count(2)
    assert len(calls(page)) == seen and "нууц" not in "".join(calls(page)), "Money notes must not reach Claude"
    # Content plan.
    page.click('[data-tab="studio"]'); page.fill("#title", "Кофе"); page.fill("#script", "Кофены тухай"); page.click("#write")
    expect(page.locator("#script")).to_have_value("Бичвэр <b>ноорог</b>\nТОВЧ: бэлэн"); page.click("#add")
    page.locator("#weeks input[type=checkbox]").check(); page.click("[data-approve]"); page.click("[data-yes]"); expect(page.locator("#weeks")).to_contain_text("Товлосон"); fits(page)
    # Buffer opens in a new tab with the post's text on the clipboard. Nothing is sent from here.
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.context.route("https://publish.buffer.com/**", lambda r: r.fulfill(body="buffer"))
    with page.expect_popup() as tab: page.click("[data-buffer]")
    assert tab.value.url.rstrip("/") == "https://publish.buffer.com", tab.value.url
    tab.value.close(); page.bring_to_front(); expect(page.locator("[data-buffer]")).to_contain_text("Хуулсан")
    want = page.locator(".post pre").inner_text().strip() or "Кофе"
    assert page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n").strip() == want; fits(page)
    page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-buffer-{WIDTH}.png"), full_page=True)
    page.click("[data-ics]"); until(page, "window.saved?.at(-1)?.name==='AKA.ics'")
    page.click("#backup"); until(page, "window.saved?.at(-1)?.name.endsWith('.json')")
    assert '"amount": "' in page.evaluate("window.saved.at(-1).text")
    # Reopened later: everything is still there.
    page.reload(); expect(page.locator("#now")).to_contain_text("Гэрээний төсөл", timeout=30000)
    page.screenshot(path=str(Path(tempfile.gettempdir())/f"AKA-web-{WIDTH}.png"))
    assert not problems, problems
    browser.close(); server.shutdown()
print("web app ok at", WIDTH)
