"""Build the free web app for claude.ai: python web/make.py OUTPUT_FOLDER

One page made from the real pages. Only the server is replaced, by server.js.
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"demo"))
from build import BACKEND, data, swap

SEARCH = ("AKA OS is a private office of AI employees in Mongolian. The owner gives a task, approves each stage and reads the "
          "drafts, watches a 3D office, and keeps typed income, expenses and a content plan. Also called an AI agent dashboard.")
STYLE = """
#poster{text-align:center;margin-bottom:16px}#poster pre{max-width:560px;margin:10px auto 14px;text-align:left}#poster .command{display:flex;gap:8px;max-width:620px;margin:0 auto;padding:0;border:0;background:none;box-shadow:none}#poster .command input{flex:1;min-width:0;margin:0}#poster .command button{flex:none}#poster small{display:block;margin-top:8px}#poster .row+.command{margin-top:14px}#poster small .buffer{min-height:0;padding:2px 8px}#poster .row .buffer{background:var(--accent);color:#fff;min-height:44px;padding:0 22px}
.buffer{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:12px;background:var(--soft)}
body{color-scheme:light}
#render,#hint,#save,#preview,label:has(#file),label:has(#file)+small,label:has(#delivery),[data-watch],[data-file="brief.svg"],.bank{display:none!important}
#waiting{text-align:center;margin:18vh auto}
"""
# The page reloads when a new version is published. This puts typed text back.
KEEP = """<script>{const h=window.claude?.hot,ids=['brief','postLine','comment','entryAmount','saveAmount','entryDay','entryNote','title','script','caption','date'];
h?.snapshot?.(()=>({typed:ids.map(i=>[i,document.getElementById(i)?.value||''])}));h?.ready?.(d=>{for(const [i,v] of d?.typed||[])if(v&&document.getElementById(i))document.getElementById(i).value=v})}</script>
"""

def body(name):
    page = (BACKEND/name).read_text(encoding="utf-8")
    main = page[page.index("</form>", page.index('id="login"'))+7:page.index("</main>")]
    script = re.search(r'shell\.js"></script>\s*<script>\n(.*)</script></html>', page, re.S).group(1)
    return main, script

def build(out):
    facts = data()
    office, command = body("command.html")
    desk, personal = body("personal.html")
    office = swap(office, ('<section id="office">', '<section id="office"><div id="poster" class="panel"></div>'))
    command = swap(command,
        ("if($('workspace').hidden){", "if(!$('tools').innerHTML){"),
        ("$('login').hidden=true;for(const k of ['workspace','tools','tabs'])", "$('waiting').hidden=true;for(const k of ['tools','tabs'])"),
        ('<button id="logout">Гарах</button>', '<button id="backup">Нөөц ↓</button>'),
        ("  $('logout').onclick=()=>location.reload()\n", ""),
        ("$('stop').onclick=()=>{if(state.stopped||confirm(", "$('stop').onclick=async()=>{if(state.stopped||await ask("),
        ("  openTab(['office','missions'].includes(arrived.get('tab'))?arrived.get('tab'):'office')\n", "  go('office')\n"),
        ("$('login').onsubmit=e=>{e.preventDefault();act(async()=>{token=$('key').value.trim();$('key').value=''})}\n", ""),
        ("link.href=URL.createObjectURL(await request(path+file,null,true))", "const blob=await request(path+file,null,true)"),
        ("link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)", "await save(link.download,blob)"),
        ("AbortSignal.timeout(12000)", "undefined"), ("if(state&&!busy&&", "if(!busy&&"),
        ("import('/static/office.js')", "import('./static/office.js')"),
        ("<button data-file=\"artifacts/'+o.id+'/download\">Текст татах ↓</button>", "<button data-copy>Хуулах</button><button data-file=\"artifacts/'+o.id+'/download\">Текст татах ↓</button>"),
        ("(o?'<pre>'+esc(o.content)+'</pre>':'')+'<div class=\"row\">'+mine+'", "(o?'<pre>'+esc(o.content)+'</pre>':'')+'<div class=\"row\">'+mine+(o?'<button data-copy>Хуулах</button>':'')+'"),
        ("Ollama загвар, ажиллагч болон оролдлогын хязгаарыг шалгана уу.", "Claude хариу өгсөнгүй. Холболт, хэрэглээний хязгаараа шалгаад дахин бэлтгэнэ үү."),
        ("Ноорог бэлэн болох бүрд дараагийн агент үргэлжлүүлнэ.", "Ноорог бэлэн болох бүрд дараагийн агент үргэлжлүүлнэ. Энэ хуудсыг нээлттэй байлгана уу."),
        ("if(arrived.get('key')){token=arrived.get('key');act(async()=>{})}", "act(async()=>{})\nreturn openTab"))
    personal = swap(personal,
        ("const openTab=id=>tab(id)\n", ""),
        ("document.querySelectorAll('section')", "document.querySelectorAll('#console>section')"),
        ("$('tools').innerHTML='<span id=\"mode\" class=\"pill\"></span><button id=\"exit\">Гарах</button>'\n$('exit').onclick=()=>location.reload()\n", ""),
        ("$('mode').textContent=state.stopped?'Түр зогссон':state.live?'Гадаад үйлдэл нээлттэй':'Дотоод горим';", ""),
        ("$('login').onsubmit=e=>{e.preventDefault();token=$('token').value.trim();$('token').value='';run(enter)}\n", ""),
        ("!media||!$('title')", "!$('title')"), ("Видео, гарчиг, цаг сонгоно уу.", "Гарчиг, цаг оруулна уу."),
        ("a.href=URL.createObjectURL(new Blob([[", "const blob=(new Blob([["),
        ("a.download='AKA.ics';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)", "await save('AKA.ics',blob)"),
        ("confirm(", "await ask("),
        ("if(arrived.get('key')){token=arrived.get('key');run(enter)}", "return id=>run(async()=>{await refresh();routes();tab(id)})"))
    personal = re.sub(r"^async function enter\(\).*\n", "", personal, count=1, flags=re.M)
    desk = swap(desk, ("01 &nbsp; Бичвэр ба видео", "01 &nbsp; Бичвэр"), ("Технологийн видео</option>", "Видеоны зохиол</option>"),
        ('<option value="lyrics">Дууны үг · LRC</option>', ""), ("YouTube · видео", "YouTube"), ("TikTok · ноорог", "TikTok"),
        ("Instagram Personal · гараар", "Instagram"),
        ("Долоо хоногийн хуваарийг баталсны дараа л ажиллана. Компьютер болон AKA OS ажиллаж байх шаардлагатай.", "Нийтлэлээ та өөрөө нийтэлнэ. Хуваариас календарьтаа нэмж сануулга тавиарай."),
        ("Сонгосон бичлэг, данс, харагдац, тайлбар, цагийг шалгана уу. 15 минутаас хэтэрвэл автоматаар алгасна.", "Buffer товч бичвэрийг хуулаад Buffer-ийг нээнэ. Тэнд буулгаад цагаа товлоно. Календарь товч утсанд тань сануулга нэмнэ."))
    personal = swap(personal, ("instagram:'Хувийн данс. MP4-өө татаж аваад Instagram-аас нийтэлнэ.',tiktok:'API холбосон үед TikTok inbox-д ноорог очно. Тайлбараа хуулж, утсан дээрээ нийтэлнэ.',youtube:'API холбосон үед сонгосон харагдацаар байршуулна.'", "instagram:'',tiktok:'',youtube:''"),
        ("esc(j.platform)+' · '+esc(j.state)", "esc(j.platform)+' · '+esc(postStates[j.state]||j.state)"),
        ('">Календарь ↓</button>\'', '">Календарь ↓</button><a class="buffer" data-buffer href="https://publish.buffer.com" target="_blank" rel="noopener noreferrer">Хуулаад Buffer нээх ↗</a>\''))
    shell = swap((BACKEND/"static"/"shell.js").read_text(encoding="utf-8"), (",['mail','Gmail','/personal']", ""), ("'/personal'", "''"), ("'/'", "''"),
        ("page===location.pathname", "true"), ('<a class="logo" href="/">', '<a class="logo" href="#">'))
    shell = re.sub(r"^const arrived=.*\nsessionStorage.*\nif\(location\.hash\).*\n", "const arrived=new URLSearchParams(),token='owner'\n", shell, count=1, flags=re.M)
    app = ("window.AKA_DATA=" + json.dumps(facts, ensure_ascii=False).replace("<", "\\u003c") + "\n" + (HERE/"server.js").read_text(encoding="utf-8") + shell
        + "AKA.onNote(text=>$('error').textContent=text)\n"
        + "const officePage=(({request:fetch,ask,save})=>{\n" + command + "})(AKA)\n"
        + "const deskPage=(({request:fetch,ask,save})=>{\n" + personal + "})(AKA)\n"
        + "function openTab(id){const office=['office','missions'].includes(id);$('workspace').hidden=!office;$('console').hidden=office;(office?officePage:deskPage)(id)}\n" + (HERE/"post.js").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(BACKEND/"static", out/"static", dirs_exist_ok=True, ignore=shutil.ignore_patterns("shell.js", "README.md"))
    (out/"app.js").write_text(app, encoding="utf-8", newline="\n")
    (out/"index.html").write_text('<!DOCTYPE html>\n<html lang="mn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>AKA OS</title>\n'
        '<meta name="claude:search" content="' + SEARCH + '">\n<link rel="stylesheet" href="static/style.css"><style>' + STYLE + '</style></head><body>\n'
        '<header></header>\n<div id="error" role="alert"></div>\n<main><p id="waiting">Оффисоо нээж байна…</p>' + office + desk + '</main>\n<script src="app.js"></script>\n' + KEEP + '</body></html>\n',
        encoding="utf-8", newline="\n")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]).resolve())
