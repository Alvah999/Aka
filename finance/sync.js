// Keeps this book the same on every device. It is locked here with the passcode before it is sent: the server only ever holds unreadable text.
const sync=(()=>{
const KEEP='aka-finance-sync',hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join(''),bytes=h=>Uint8Array.from(h.match(/../g)||[],x=>parseInt(x,16))
const to64=b=>{let s='';for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(s)},from64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
let state='off',timer=0,busy=null,again=false
const link=()=>{try{return JSON.parse(localStorage.getItem(KEEP))}catch{return null}},keep=x=>x?localStorage.setItem(KEEP,JSON.stringify(x)):localStorage.removeItem(KEEP)
const patch=p=>{const me=link();if(me)keep({...me,...p})}
const NAMES={off:'Холбох',on:'Шинэчлэгдсэн',wait:'Хүлээгдэж байна',bad:'Дахин холбох'}
function show(s){state=s;$('cloud').dataset.state=s;$('cloud').lastChild.textContent=NAMES[s]}
async function call(method,token,body){
 let r;try{r=await fetch('api/book',{method,cache:'no-store',headers:{...(token?{Authorization:'Bearer '+token}:{}),...(body?{'Content-Type':'application/json'}:{}),...(method==='GET'&&token&&link()?.etag?{'X-Have':encodeURIComponent(link().etag)}:{})},body:body&&JSON.stringify(body)})}catch{throw Object.assign(Error('Интернэтгүй байна. Холбогдоход өөрөө шинэчлэгдэнэ.'),{code:0})}
 const d=await r.json().catch(()=>({}));if(!r.ok)throw Object.assign(Error(d.error||'Сервер хариу өгсөнгүй. Дараа дахин оролдоно.'),{code:r.status});return d
}
async function keys(pass,salt){
 const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(pass.normalize('NFC')),'PBKDF2',false,['deriveBits'])
 const b=hex(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:bytes(salt),iterations:600000},base,512));return {token:b.slice(0,64),key:b.slice(64),salt}
}
const aes=key=>crypto.subtle.importKey('raw',bytes(key),'AES-GCM',false,['encrypt','decrypt'])
async function lock(key,text){const iv=crypto.getRandomValues(new Uint8Array(12)),d=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv},await aes(key),new TextEncoder().encode(text))),all=new Uint8Array(12+d.length);all.set(iv);all.set(d,12);return to64(all)}
async function unlock(key,data){const b=from64(data);return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:b.subarray(0,12)},await aes(key),b.subarray(12))))}
// Sends what is new here first. When another device was faster, its entries are added and it is sent again.
async function round(){
 for(let n=0;n<5;n++){
  const me=link();if(!me)return
  let pulled=null
  if(!me.etag||!me.dirty){
   const got=await call('GET',me.token)
   if(!got.same){pulled=got.data?await unlock(me.key,got.data):{};if(book_.take(pulled)&&mode!=='add')await loadEntries().catch(()=>{});patch({etag:got.etag})}
   if(got.same||pulled&&got.data&&book_.canon(pulled)===book_.canon(book_.whole())){if(!link()?.dirty||pulled){patch({dirty:false});return}continue}
  }
  const sent=book_.canon(book_.whole()),now=link();if(!now)return
  try{const {etag}=await call('PUT',me.token,{etag:now.etag||'',salt:me.salt,data:await lock(me.key,sent)});patch({etag,dirty:book_.canon(book_.whole())!==sent});if(!link()?.dirty)return}
  catch(e){if(e.code!==409)throw e;patch({etag:''})}
 }
}
async function go(){
 if(!link())return show('off')
 if(busy){again=true;return busy}
 busy=(async()=>{try{do{again=false;await (navigator.locks?navigator.locks.request(KEEP,round):round())}while(again);show(link()?'on':'off')}catch(e){show(e.code===401?'bad':'wait');throw e}finally{busy=null}})()
 return busy
}
const soon=(ms=1200)=>{clearTimeout(timer);timer=setTimeout(()=>go().catch(()=>{}),ms)}
book_.onChange(()=>{const me=link();if(!me)return;keep({...me,dirty:true});show('wait');soon()})
document.addEventListener('visibilitychange',()=>{if(link())(document.hidden?link().dirty&&soon(0):soon(0))})
addEventListener('online',()=>soon(0))
setInterval(()=>{if(!document.hidden&&link())soon(0)},90000)

// The window
let salt=''
const note=(text,bad)=>{$('syncNote').textContent=text;$('syncNote').classList.toggle('bad',!!bad)}
async function open(){
 const on=!!link()&&state!=='bad';note('');$('syncForm').hidden=true;$('syncNow').hidden=!on;$('unlink').hidden=!link();$('syncTitle').textContent='Төхөөрөмжүүд';$('pass').value=$('again').value=''
 $('syncText').textContent=on?'Энэ төхөөрөмж холбогдсон. Бичсэн зүйл бусад төхөөрөмжид тань өөрөө шинэчлэгдэнэ.':'Шалгаж байна…';if(!$('sync').open)$('sync').showModal()
 if(on)return
 try{
  const d=await call('GET','');salt=d.salt||'';$('again').hidden=!!salt;$('again').required=!salt;$('pass').autocomplete=salt?'current-password':'new-password';$('syncForm').hidden=false
  $('syncText').textContent=salt?'Нөгөө төхөөрөмж дээрээ зохиосон нууц үгээ оруулна уу.':'10 буюу түүнээс олон тэмдэгттэй нууц үг зохионо уу. Бусад төхөөрөмж дээрээ яг үүнийг оруулна. Мартвал сэргээх боломжгүй тул хадгалаарай.'
 }catch(e){$('syncText').textContent='';note(e.message,true)}
}
$('cloud').onclick=open;$('syncClose').onclick=()=>$('sync').close()
$('syncForm').onsubmit=async e=>{
 e.preventDefault();const pass=$('pass').value,button=$('syncForm').lastElementChild
 if(pass.length<10)return note('Нууц үг 10 буюу түүнээс олон тэмдэгттэй байх ёстой.',true)
 if(!salt&&pass!==$('again').value)return note('Хоёр нууц үг адилхан биш байна.',true)
 button.disabled=true;note('Холбож байна…')
 try{
  const me=await keys(pass,salt||hex(crypto.getRandomValues(new Uint8Array(16))))
  // Checked before it is remembered, so a mistyped passcode changes nothing.
  if(salt)await call('GET',me.token);else await call('PUT',me.token,{etag:'',salt:me.salt,data:await lock(me.key,book_.canon(book_.whole()))})
  keep({...me,etag:'',dirty:true});await go();await open()
 }catch(x){if(x.code===409){await open();note('Өөр төхөөрөмж түрүүлж холбогдлоо. Түүний нууц үгийг оруулна уу.',true)}else note(x.message,true)}finally{button.disabled=false}
}
$('syncNow').onclick=async()=>{note('Шинэчилж байна…');try{await go();note('Бүгд шинэ байна.')}catch(e){note(e.message,true);if(e.code===401)open()}}
$('unlink').onclick=()=>{keep(null);show('off');$('sync').close()}
show(link()?'wait':'off')
return {start:()=>link()&&soon(0)}
})()
