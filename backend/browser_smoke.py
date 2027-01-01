"""Run with Playwright Chromium in an isolated, temporary test database."""
import sys
import os
import tempfile
import threading
import time
import uvicorn
from playwright.sync_api import sync_playwright

tmp = tempfile.TemporaryDirectory()
for key in ("AKA_DATABASE_URL","AKA_REDIS_URL"):
    os.environ.pop(key,None)
# Both widths by default. Pass one width to run the two at the same time in separate processes.
WIDTHS=[int(a) for a in sys.argv[1:]] or [1340,390]
PORT=8812+(WIDTHS==[390])
BASE="http://127.0.0.1:"+str(PORT)
os.environ.update(AKA_OWNER_TOKEN="example", AKA_DB=tmp.name+"/ui.db", AKA_EXECUTION_MODE="test")
import app, worker

# The fake agents wait until the page has shown them at work, so a slow machine cannot miss it.
seen=threading.Event()

# GitHub shows this line on the run page, also without opening the log.
def explain(kind,error,trace):
    sys.__excepthook__(kind,error,trace)
    while trace.tb_next and trace.tb_next.tb_frame.f_code.co_filename==__file__:
        trace=trace.tb_next
    if os.getenv("GITHUB_ACTIONS"):
        print(f"::error file=backend/browser_smoke.py,line={trace.tb_lineno}::"+str(error).replace("\n"," ")[:700],flush=True)
sys.excepthook=explain

class Fake:
    def structured(self, instructions, data, schema, tokens):
        seen.wait(60)
        if "specialists" in data:
            return {"assignments":[{"agent":"Мишээл","task":"Storyboard"}]}
        return dict(draft="Draft",message="handoff",memory="<script>bad()</script>")
    def generate(self,*args):
        seen.wait(60)
        return "Туршилтын ноорог <script>alert(1)</script>"

def loop():
    while True:
        worker.run_once(Fake())
        time.sleep(.1)

server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=PORT, log_level="warning"))
threading.Thread(target=server.run,daemon=True).start()
for _ in range(100):
    if server.started:
        break
    time.sleep(.05)
assert server.started
threading.Thread(target=loop,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(args=["--enable-unsafe-swiftshader"]) # 3D without a graphics card
 for w in WIDTHS:
  page=b.new_page(viewport={"width":w,"height":920})
  page.set_default_timeout(30000)
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(BASE)
  page.fill("#key","example")
  page.click("#login button")
  page.wait_for_function("window.office3d")
  assert page.evaluate("office3d.people.length")==33
  assert set(page.evaluate("office3d.people"))=={n for n,_ in app.ROSTER}
  page.wait_for_timeout(600)
  page.screenshot(path='AKA-office-'+str(w)+'.png',full_page=True)
  if w==1340:
   page.evaluate("office3d.pick('Сондор');office3d.zoom(1.8);office3d.zoom(1.7)")
   page.wait_for_timeout(500)
   page.screenshot(path='AKA-closeup.png')
   page.evaluate("office3d.pick('');office3d.zoom(0)")
   page.wait_for_timeout(300)
  # Click the employee model itself.
  stage=page.locator("#stage canvas").bounding_box()
  x,y=page.evaluate("office3d.place('Сондор')")
  page.mouse.click(stage["x"]+x,stage["y"]+y+10)
  page.wait_for_selector('#worker:has-text("Бүтээлч захирал")')
  page.click("#worker [data-close]")
  page.click("#people")
  assert page.locator('#directory .panel').count()==33
  page.click('#directory [data-agent="Уянга"]')
  page.click("#worker [data-assign]")
  assert "Уянга" in page.inner_text("#composeTitle") and not page.is_visible("#advanced")
  page.click("#close")
  page.click("#worker [data-close]")
  page.click("#people")
  page.click("#create")
  page.click("#advanced summary")
  if w==390:
   page.select_option("#autonomy","aka")
   page.select_option("#speed","full")
  else:
   page.select_option("#speed","quick")
  page.fill("#brief","Net Property төслийн 30 секундийн видео зохиол гарга.")
  page.click("#newMission button.primary")
  seen.clear()
  page.click('#now [data-action=approve]')
  page.wait_for_selector('.tag3d.working')
  page.screenshot(path='AKA-working-'+str(w)+'.png',full_page=True)
  seen.set()
  page.wait_for_selector('#now [data-action=creative]')
  page.wait_for_selector('.tag3d.you:has-text("Сондор")')
  page.click("[data-tab=missions]")
  page.wait_for_selector('#detail [data-action=creative]')
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),page.evaluate("Array.from(document.querySelectorAll('*')).filter(e=>e.getBoundingClientRect().right>innerWidth).map(e=>[e.tagName,e.className,e.getBoundingClientRect().right])")
  page.screenshot(path='AKA-'+str(w)+'.png',full_page=True)
  page.click("details:last-of-type summary")
  page.click('#detail [data-action=creative]')
  page.wait_for_selector('#detail [data-action=finalize]')
  if w==390:
   assert page.locator(".note").count()==4
   assert page.locator(".note script").count()==0
   assert page.locator(".assignment").count()==3
  else:
   assert page.locator(".agent").count()==5
   page.click('details:has-text("Дөлгөөн") summary')
   page.click('#detail [data-revise="Дөлгөөн"]')
   page.fill("#comment","Илүү товч болго")
   page.screenshot(path='AKA-revise.png')
   page.click("#revision button.primary")
   page.wait_for_selector('button:has-text("Хувилбар 1")',state="attached")
   page.wait_for_selector('#detail [data-action=finalize]')
   page.screenshot(path='AKA-changed.png',full_page=True)
  with page.expect_download() as download:page.click('[data-file=report]')
  assert download.value.suggested_filename=='report.json'
  page.click('#detail [data-action=finalize]')
  page.wait_for_selector('.hero:has-text("Дууссан")')
  # Moving between pages keeps the session, and the key does not stay in the address.
  page.click("[data-tab=finance]")
  page.wait_for_selector("#finance h1")
  assert page.url.endswith("/personal"),page.url
  page.click("[data-tab=office]")
  page.wait_for_function("window.office3d")
  assert page.url==BASE+"/" and page.evaluate("sessionStorage.length")==0,page.url
  page.click('#logout')
  page.wait_for_selector('#login')
  page.goto(BASE+"/personal")
  page.fill("#token","example")
  page.click("#login button")
  page.wait_for_selector("#sumMoney h3")
  page.click("[data-tab=studio]")
  page.fill("#title","Demo")
  page.set_input_files("#file",{"name":"test.mp4","mimeType":"video/mp4","buffer":b"0000ftyp-test"})
  page.click("#add")
  page.wait_for_selector(".post")
  page.locator(".post input").first.check()
  page.on("dialog",lambda dialog:dialog.accept())
  page.click("[data-approve] >> nth=0")
  page.wait_for_selector(".post:has-text('scheduled')")
  page.click("[data-tab=finance]")
  for kind,amount in (("income","1,000,000"),("expense","250,000")):
   page.click(f"[data-kind={kind}]")
   page.evaluate("document.getElementById('more').open=true")
   page.fill("#entryAmount",amount)
   page.fill("#entryNote","<b>"+kind+"</b>")
   page.click("#chips [data-category=Бусад]")
   page.wait_for_selector(f'.entry:has-text("<b>{kind}</b>")')
  assert "750" in page.inner_text("#net")
  page.screenshot(path='AKA-finance-'+str(w)+'.png',full_page=True)
  month=page.input_value("#month")
  year,number=map(int,month.split("-"))
  with app.db() as c:
   for back,(plus,minus) in enumerate(((1850000,1240000),(2100000,1610000),(900000,1320000),(2400000,1180000),(1700000,0)),1):
    n=year*12+number-1-back
    for kind,amount in (("income",plus),("expense",minus)):
     if amount:c.execute("INSERT INTO cash_entries VALUES(?,?,?,?,?,?,?)",(f"s{w}{back}{kind}",f"{n//12}-{n%12+1:02}-05",kind,amount*100,"Түрээс","",back))
   for i,(name,amount) in enumerate((("Хүнс",420000),("Тээвэр",95000),("Үйлчилгээ",8200))):
    c.execute("INSERT INTO cash_entries VALUES(?,?,'expense',?,?,'',?)",(f"x{w}{i}",month+"-02",amount*100,name,i))
  # Finance charts: pace against the month before, categories that filter the list, and six months.
  page.click("#prevMonth");page.wait_for_selector("#items:has-text('Түрээс')")
  page.click("#nextMonth");page.wait_for_selector("[data-only=Хүнс]")
  assert page.locator("#half .slot").count()==6
  page.hover("#pace svg")
  assert "Өмнөх сар" in page.inner_text("#pace .tip"),page.inner_text("#pace .tip")
  page.click("[data-only=Хүнс]")
  assert page.locator(".entry").count()==1
  page.screenshot(path='AKA-finance-'+str(w)+'.png',full_page=True)
  page.click("#items [data-only]")
  # A deleted type leaves the buttons, not the entries, and can be brought back.
  page.click("[data-kind=expense]");page.click("#removeType");page.click("[data-hide=Тээвэр]")
  page.wait_for_function("!document.querySelector('[data-hide=Тээвэр]')")
  assert page.is_visible("#ledger [data-only=Тээвэр]")
  page.click("#undo button");page.wait_for_selector("[data-hide=Тээвэр]")
  page.click("#removeType");assert page.is_visible("#chips [data-category=Тээвэр]")
  # A new type is a button at once and stays.
  page.click("#addType");page.fill("#newType","Кофе");page.press("#newType","Enter");page.wait_for_selector("#chips [data-category=Кофе]")
  # Savings have their own tab. They never change income, spending or what is left.
  tiles,entries=page.inner_text("#ledger .tiles"),page.locator(".entry").count()
  page.click("[data-view=save]");assert not page.is_visible("#entry")
  def save(way,amount):page.fill("#saveAmount",amount);page.click(f"[data-save={way}]")
  save("saving","300,000");page.wait_for_selector("#undo:has-text('300,000')")
  save("withdraw","400,000");page.wait_for_selector("#error:has-text('300,000')")
  save("withdraw","100,000");page.wait_for_selector("#undo:has-text('Авсан')")
  assert page.locator(".entry").count()==2
  assert "200" in page.inner_text("#savedTotal")
  assert page.locator("#growth .slot").count()==6
  page.hover("#growth .slot >> nth=5");assert "Хуримтлал" in page.inner_text("#growth .tip")
  page.screenshot(path='AKA-savings-'+str(w)+'.png',full_page=True)
  page.click("[data-view=money]");page.wait_for_selector("#pace svg")
  assert page.inner_text("#ledger .tiles")==tiles and page.locator(".entry").count()==entries
  page.click("[data-view=save]")
  for left in (1,0):
   page.locator("[data-delete]").first.click()
   page.wait_for_function(f"document.querySelectorAll('.entry').length=={left}")
  page.click("[data-view=money]")
  page.click("[data-tab=summary]")
  page.wait_for_selector("#sumChart .slot")
  assert page.locator("#sumChart .slot").count()==6
  page.hover("#sumChart .slot >> nth=3")
  assert page.is_visible("#sumChart .tip") and "₮" in page.inner_text("#sumChart .tip")
  box=page.locator("#sumChart .tip").bounding_box()
  assert box["x"]>=0 and box["x"]+box["width"]<=w,box
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  page.screenshot(path='AKA-dashboard-'+str(w)+'.png',full_page=True)
  page.click("#summary summary")
  assert page.locator("#summary table tr").count()==7
  with app.db() as c:c.execute("DELETE FROM cash_entries WHERE id LIKE ? OR id LIKE ?",(f"s{w}%",f"x{w}%"))
  for group in (".tiles",".pair >> nth=0",".pair >> nth=1"):
   boxes=[b.bounding_box() for b in page.locator("#summary "+group).locator("> .box").all()]
   assert max(b["width"] for b in boxes)-min(b["width"] for b in boxes)<1,boxes
   if w>740:assert max(b["height"] for b in boxes)-min(b["height"] for b in boxes)<1,boxes
  page.click("[data-go=finance]")
  page.wait_for_function("document.querySelectorAll('.entry').length==2")
  page.locator("[data-delete]").first.click()
  page.wait_for_function("document.querySelectorAll('.entry').length==1")
  page.locator("[data-delete]").first.click()
  page.wait_for_function("document.querySelectorAll('.entry').length==0")
  page.click("#undo button")
  page.wait_for_function("document.querySelectorAll('.entry').length==1")
  page.locator("[data-delete]").first.click()
  page.wait_for_function("document.querySelectorAll('.entry').length==0")
  page.click(".bank summary")
  page.set_input_files("#statement",{"name":"test.csv","mimeType":"text/csv","buffer":b"date,text,sum\n2026-12-25,test,1234"})
  page.click("#parse")
  page.wait_for_selector("#totals .metric")
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert not errors,errors
  print(w,"passed")
