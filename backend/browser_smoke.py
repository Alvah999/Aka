"""Run with Playwright Chromium in an isolated, temporary test database."""
import os
import tempfile
import threading
import time
import uvicorn
from playwright.sync_api import sync_playwright

tmp = tempfile.TemporaryDirectory()
for key in ("AKA_DATABASE_URL","AKA_REDIS_URL"):
    os.environ.pop(key,None)
os.environ.update(AKA_OWNER_TOKEN="example", AKA_DB=tmp.name+"/ui.db", AKA_EXECUTION_MODE="test")
import app, worker

class Fake:
    def structured(self, instructions, data, schema, tokens):
        if "specialists" in data:
            return {"assignments":[{"agent":"Мишээл","task":"Storyboard"}]}
        return dict(draft="Draft",message="handoff",memory="<script>bad()</script>")
    def generate(self,*args):
        time.sleep(.1)
        return "Туршилтын ноорог <script>alert(1)</script>"

def loop():
    while True:
        worker.run_once(Fake())
        time.sleep(.1)

server = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=8812, log_level="warning"))
threading.Thread(target=server.run,daemon=True).start()
for _ in range(100):
    if server.started:
        break
    time.sleep(.05)
assert server.started
threading.Thread(target=loop,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch()
 for w in (1340,390):
  page=b.new_page(viewport={"width":w,"height":920})
  page.set_default_timeout(10000)
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto("http://127.0.0.1:8812")
  page.fill("#key","example")
  page.click("#login button")
  page.click("#people")
  assert page.locator('#directory .panel').count()==33
  page.click("#create")
  if w==390:
   page.select_option("#autonomy","aka")
  else:
   page.select_option("#speed","quick")
  page.fill("#brief","Net Property төслийн 30 секундийн видео зохиол гарга.")
  page.click("#newMission button.primary")
  page.click('[data-action=approve]')
  page.wait_for_selector('[data-action=creative]')
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),page.evaluate("Array.from(document.querySelectorAll('*')).filter(e=>e.getBoundingClientRect().right>innerWidth).map(e=>[e.tagName,e.className,e.getBoundingClientRect().right])")
  page.screenshot(path='AKA-'+str(w)+'.png',full_page=True)
  page.click("details:last-of-type summary")
  page.click('[data-action=creative]')
  page.wait_for_selector('[data-action=finalize]')
  if w==390:
   assert page.locator(".note").count()==4
   assert page.locator(".note script").count()==0
   assert page.locator(".assignment").count()==3
  else:
   assert page.locator(".agent").count()==5
   page.click('details:has-text("Дөлгөөн") summary')
   page.click('[data-revise="Дөлгөөн"]')
   page.fill("#comment","Илүү товч болго")
   page.screenshot(path='AKA-revise.png')
   page.click("#revision button.primary")
   page.wait_for_selector('button:has-text("Хувилбар 1")',state="attached")
   page.wait_for_selector('[data-action=finalize]')
   page.screenshot(path='AKA-changed.png',full_page=True)
  with page.expect_download() as download:page.click('[data-file=report]')
  assert download.value.suggested_filename=='report.json'
  page.click('[data-action=finalize]')
  page.wait_for_selector('.hero:has-text("Дууссан")')
  page.click('#logout')
  page.wait_for_selector('#login')
  page.goto("http://127.0.0.1:8812/personal")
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
   page.select_option("#entryKind",kind)
   page.fill("#entryAmount",amount)
   page.fill("#entryNote","<b>"+kind+"</b>")
   page.click("#entry button.primary")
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
  page.click("[data-tab=summary]")
  page.wait_for_selector("#sumChart .slot")
  assert page.locator("#sumChart .slot").count()==6
  page.hover("#sumChart .slot >> nth=3")
  assert page.is_visible("#tip") and "₮" in page.inner_text("#tip")
  box=page.locator("#tip").bounding_box()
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
  page.set_input_files("#statement",{"name":"test.csv","mimeType":"text/csv","buffer":b"date,text,sum\n2026-12-25,test,1234"})
  page.click("#parse")
  page.wait_for_selector("#totals .metric")
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert not errors,errors
  print(w,"passed")
