// The owner checks one post here and presses one button. The text arrives after # in the address, which is never sent to a server.
const $=id=>document.getElementById(id),KEY='aka-passcode',NAMES={instagram:'Instagram',youtube:'YouTube',tiktok:'TikTok'}
let code=localStorage.getItem(KEY)||'',channels=[],when='now',photo=null,clip=null,busy=false
const note=(text,bad)=>{$('note').textContent=text;$('note').className=bad?'bad':''}
const given=(()=>{try{return JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(location.hash.slice(6).replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))))}catch{return {}}})()
if(location.hash)history.replaceState(null,'',location.pathname)
const say=(v,n)=>typeof v==='string'?v.slice(0,n):''
$('text').value=say(given.text,2200);$('headline').value=say(given.headline,110);$('title').value=say(given.title,100)
$('slides').value=(Array.isArray(given.slides)?given.slides:[]).slice(0,6).map(s=>say(s,110)).join('\n')
async function call(query='',body){
 const raw=body instanceof Blob
 const r=await fetch('/api/buffer'+query,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+encodeURIComponent(code),...(body?{'Content-Type':raw?body.type:'application/json'}:{})},body:raw?body:body&&JSON.stringify(body),cache:'no-store'})
 const d=await r.json().catch(()=>({error:'Холболт тасарлаа. Дахин илгээхээсээ өмнө Buffer-ээ шалгана уу.'}))
 if(!r.ok||d.error){if(r.status===401){localStorage.removeItem(KEY);$('enter').hidden=false;$('desk').hidden=$('leave').hidden=true}throw Error(d.error||'Алдаа '+r.status)}
 return d
}
// Pictures
function lines(c,text,width){const out=[];for(const part of text.split('\n')){let row='';for(const w of part.split(/\s+/)){const t=row?row+' '+w:w;if(row&&c.measureText(t).width>width){out.push(row);row=w}else row=t}out.push(row)}return out}
function draw(canvas,text,plain){
 const c=canvas.getContext('2d'),W=canvas.width,H=canvas.height
 if(photo){const k=Math.max(W/photo.width,H/photo.height),w=photo.width*k,h=photo.height*k;c.drawImage(photo,(W-w)/2,(H-h)/2,w,h);if(plain)return;c.fillStyle='#120a30a0';c.fillRect(0,0,W,H)}
 else{const g=c.createLinearGradient(0,0,W,H);g.addColorStop(0,'#7c5cf0');g.addColorStop(1,'#35208f');c.fillStyle=g;c.fillRect(0,0,W,H);c.fillStyle='#ffffff14';for(const [x,y,r] of [[.9,.1,.34],[.05,.92,.42]]){c.beginPath();c.arc(W*x,H*y,W*r,0,7);c.fill()}}
 let size=W*.095,rows
 do{c.font='700 '+size+'px "Segoe UI",system-ui,sans-serif';rows=lines(c,text||' ',W*.82);if(rows.length*size*1.28<H*.7&&rows.every(r=>c.measureText(r).width<=W*.86))break;size*=.92}while(size>W*.03)
 c.fillStyle='#fff';c.textAlign='center';c.textBaseline='middle';rows.forEach((r,i)=>c.fillText(r,W/2,H/2+(i-(rows.length-1)/2)*size*1.28))
}
const headline=()=>$('headline').value.trim()||$('title').value.trim()||$('text').value.trim().split('\n')[0].slice(0,90)
const slides=()=>{const s=$('slides').value.split('\n').map(x=>x.trim()).filter(Boolean).slice(0,6);return s.length?s:[headline()]}
function preview(){if(busy)return;draw($('card'),headline(),true);draw($('reel'),slides()[0])}
for(const id of ['text','headline','title','slides'])$(id).oninput=preview
const blob=(canvas,type,q)=>new Promise((ok,no)=>canvas.toBlob(b=>b?ok(b):no(Error('Зураг үүсгэж чадсангүй.')),type,q))
async function film(){
 const canvas=$('reel'),type=['video/mp4;codecs=avc1.42E01F','video/mp4','video/webm;codecs=vp9','video/webm'].find(t=>window.MediaRecorder?.isTypeSupported(t))
 if(!type||!canvas.captureStream)throw Error('Энэ хөтөч видео үүсгэж чадахгүй. Өөрийн видеогоо сонгоно уу.')
 const all=slides(),each=Math.max(2600,6000/all.length),parts=[],stream=canvas.captureStream(25),rec=new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:1.3e6})
 rec.ondataavailable=e=>e.data.size&&parts.push(e.data)
 const done=new Promise((ok,no)=>{rec.onstop=ok;rec.onerror=()=>no(Error('Видео үүсгэж чадсангүй.'))})
 draw(canvas,all[0]);rec.start(500);const began=performance.now()
 await new Promise(ok=>{const t=setInterval(()=>{const i=Math.floor((performance.now()-began)/each);if(i>=all.length){clearInterval(t);ok()}else{draw(canvas,all[i]);note('Видео үүсгэж байна · '+(i+1)+'/'+all.length)}},40)})
 rec.stop();await done;stream.getTracks().forEach(t=>t.stop())
 return new Blob(parts,{type:type.split(';')[0]})
}
$('media').onchange=async()=>{
 const f=$('media').files[0];if(!f)return;note('');photo=clip=null
 if(f.type.startsWith('video')){if(f.size>4.3e6)note('Видео 4 MB-аас том байна. Богино хувилбар сонгоно уу.',true);else{clip=f;$('picked').textContent='Бүх дансанд: '+f.name}}
 else try{photo=await createImageBitmap(f);$('picked').textContent='Таны зураг ашиглагдана'}catch{note('Энэ зургийг нээж чадсангүй.',true)}
 $('shots').hidden=!!clip;$('plain').hidden=!photo&&!clip;$('media').value='';preview()
}
$('plain').onclick=()=>{photo=clip=null;$('picked').textContent='';$('shots').hidden=false;$('plain').hidden=true;preview()}
// Channels and time
function choose(w){when=w;document.querySelectorAll('[data-when]').forEach(b=>{b.classList.toggle('on',b.dataset.when===w);b.setAttribute('aria-pressed',b.dataset.when===w)});$('due').hidden=w!=='later';$('send').textContent={now:'Нийтлэх',later:'Товлох',draft:'Ноорогт хадгалах'}[w]}
$('when').onclick=e=>{const w=e.target.dataset.when;if(w)choose(w)}
const picked=()=>channels.filter(c=>$('c-'+c.id)?.checked)
function list(){
 $('channels').replaceChildren(...channels.map(c=>{const l=document.createElement('label'),i=document.createElement('input'),b=document.createElement('span'),s=document.createElement('small');l.className='channel';i.type='checkbox';i.id='c-'+c.id;i.disabled=!c.ready||!NAMES[c.service];i.checked=!i.disabled;b.textContent=(NAMES[c.service]||c.service)+' · '+c.name;s.textContent=!c.ready?'Дахин холбоно уу':!NAMES[c.service]?'Дэмжихгүй':c.service==='instagram'?'зураг':'видео';l.append(i,b,s);return l}))
 if(!channels.length)$('channels').textContent='Buffer-т данс алга.'
 $('channels').onchange=()=>{$('privacyBox').hidden=!picked().some(c=>c.service==='youtube')};$('channels').onchange()
}
async function open(){
 note('Buffer-тэй холбогдож байна…');channels=(await call()).channels;localStorage.setItem(KEY,code)
 $('enter').hidden=true;$('desk').hidden=$('leave').hidden=false;list();preview();note('')
}
$('enter').onsubmit=async e=>{e.preventDefault();code=$('passcode').value.trim();$('passcode').value='';try{await open()}catch(x){note(x.message,true)}}
$('leave').onclick=()=>{localStorage.removeItem(KEY);location.reload()}
function result(c){const li=document.createElement('li');li.textContent=NAMES[c.service]+': илгээж байна…';$('results').append(li);return (text,ok,link)=>{li.textContent=NAMES[c.service]+': '+text;li.className=ok?'ok':ok===false?'bad':'';if(link){const a=document.createElement('a');a.href=link;a.target='_blank';a.rel='noopener noreferrer';a.textContent=' Үзэх ↗';li.append(a)}}}
async function follow(id,show){
 for(let i=0;i<10;i++){
  await new Promise(r=>setTimeout(r,i<3?3000:7000))
  const s=await call('?post='+encodeURIComponent(id)).catch(()=>null)
  if(s?.status==='sent')return show('нийтлэгдлээ ✓',true,s.link)
  if(s?.status==='error')return show('нийтлэгдсэнгүй. '+s.error,false)
 }
 show('Buffer хүлээж авсан, нийтлэгдэж байна. Buffer-ээс шалгана уу.')
}
// Each channel is sent once. A channel that took the post is switched off, so pressing again only repeats the failed ones.
$('send').onclick=async()=>{
 if(busy)return
 const to=picked(),text=$('text').value.trim()
 try{
  if(!text)throw Error('Постоо бичнэ үү.');if(!to.length)throw Error('Дансаа сонгоно уу.')
  if(/\[[^\]]+\]/.test(text+headline()+slides().join()))throw Error('[ ] доторх хоосон мэдээллийг бөглөх эсвэл хасна уу.')
  if(when==='later'&&!(new Date($('due').value)>Date.now()+60000))throw Error('Ирээдүйн цаг сонгоно уу.')
 }catch(x){return note(x.message,true)}
 busy=true;document.querySelectorAll('#desk button,#desk input,#desk textarea,#desk select').forEach(x=>x.disabled=true);$('results').replaceChildren()
 const ready={},waits=[]
 for(const c of to){
  const show=result(c)
  try{
   const video=!!clip||c.service!=='instagram',key=c.organization+video
   if(!ready[key]){const file=clip||(video?await film():await blob($('card'),'image/jpeg',.9));note('Файл оруулж байна…');ready[key]=await call('?upload='+encodeURIComponent(c.organization),file)}
   note('Илгээж байна…')
   const p=await call('',{channel:c.id,text,title:$('title').value.trim()||headline(),when,due:when==='later'?new Date($('due').value).toISOString():undefined,privacy:$('privacy').value,...ready[key]})
   c.sent=true
   if(when==='now'){show('Buffer хүлээж авлаа, нийтлэгдэж байна…');waits.push(follow(p.id,show))}else show(when==='draft'?'ноорогт хадгалагдлаа ✓':'товлогдлоо ✓',true)
  }catch(x){show(x.message,false)}
 }
 busy=false;document.querySelectorAll('#desk button,#desk input,#desk textarea,#desk select').forEach(x=>x.disabled=false)
 for(const c of channels){const i=$('c-'+c.id);i.disabled=!c.ready||!NAMES[c.service];if(c.sent){i.checked=false;c.sent=false}}
 preview();note('');await Promise.all(waits)
}
choose('now');{const d=new Date(Date.now()+864e5);d.setMinutes(0);$('due').value=new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,16)}
if(code)open().catch(x=>note(x.message,true))
