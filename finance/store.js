// Storage for the finance app. Everything is kept in this browser first, so it works without internet; sync.js keeps the devices the same.
const KEY='aka-finance'
const book_=(()=>{
const entries=new Map();let types=[],gone={},changed=()=>{}
const fail=text=>{throw Error(text)},pad=n=>String(n).padStart(2,'0')
const id=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,8)
// Read again before every action, so two open tabs never overwrite each other.
function load(){
 let d;try{d=JSON.parse(localStorage.getItem(KEY)||'{}')}catch{fail('Хадгалсан мэдээлэл гэмтсэн байна. Нөөцөөсөө сэргээнэ үү.')}
 entries.clear();for(const [k,e] of Object.entries(d.entries||{}))entries.set(k,e);types=d.types||[];gone=d.gone||{}
}
function save(change,quiet){
 const d={entries:Object.fromEntries(entries),types,gone};change(d)
 try{localStorage.setItem(KEY,JSON.stringify(d))}catch{fail('Хадгалж чадсангүй. Хөтчийн хадгалах зай дүүрсэн эсвэл хаалттай байна.')}
 load();if(!quiet)changed()
}
const write=job=>job(),list=()=>({doc:k=>({set:e=>save(d=>{d.entries[k]=e})})}),typesDoc=()=>({set:v=>save(d=>{const old=new Set(d.types.map(t=>JSON.stringify(t)));d.types=v.types.map(t=>old.has(JSON.stringify(t))?t:{...t,at:Date.now()})})})
/* RULES */
async function api(url,body){
 load()
 const [path,query]=url.split('?'),away=path.match(/^entries\/([^/]+)\/delete$/)
 if(away){save(d=>{delete d.entries[away[1]];d.gone[away[1]]=Date.now()});return {ok:true}}
 return answer(path,new URLSearchParams(query),body)
}
function backup(){
 load();return JSON.stringify({saved:today(),app:'AKA Санхүү',entries:[...entries].map(([id,e])=>({id,...e,amount:text(e.amount)})),types},null,1)
}
// Takes this app's own backup or the one from AKA OS. The same file can be read twice without doubling anything.
function restore(raw){
 let d;try{d=JSON.parse(raw)}catch{}
 if(!Array.isArray(d?.entries))fail('Энэ нь AKA-ийн нөөц файл биш байна.')
 load();const have=new Set([...entries.values()].map(same)),fresh={}
 for(const e of d.entries){
  const amount=/^\d+(\.\d{1,2})?$/.test(e?.amount)?Math.round(Number(e.amount)*100):0
  if(!(amount>0&&amount<=1e15)||!/^[12]\d{3}-(0[1-9]|1[0-2])-\d\d$/.test(e.day)||!['income','expense','saving','withdraw'].includes(e.kind))fail('Нөөц файлд буруу бичилт байна. Юу ч өөрчлөгдсөнгүй.')
  const row={day:e.day,kind:e.kind,amount,category:String(e.category||'Бусад').slice(0,40),note:String(e.note||'').slice(0,200),created:Number(e.created)||0}
  if(!have.has(same(row))){have.add(same(row));fresh[id()]=row}
 }
 const named=new Set(types.map(t=>t.kind+t.name)),more=(Array.isArray(d.types)?d.types:[]).filter(t=>['income','expense'].includes(t?.kind)&&t.name&&!named.has(t.kind+t.name)).map(t=>({kind:t.kind,name:String(t.name).slice(0,40),hidden:!!t.hidden,at:Number(t.at)||0}))
 save(x=>{Object.assign(x.entries,fresh);x.types=[...x.types,...more]});return Object.keys(fresh).length
}
const same=e=>[e.day,e.kind,e.amount,e.category,e.note,e.created].join('|')
// Two devices' books in one, the same result in either order. A deleted entry stays deleted; one restored from the same backup on both is kept once.
function merge(a,b){
 const gone={...a.gone};for(const [k,t] of Object.entries(b.gone||{}))gone[k]=Math.max(t,gone[k]||0)
 const all={...a.entries,...b.entries},entries={},seen=new Set()
 for(const k of Object.keys(all).sort()){const e=all[k],mark=same(e);if(gone[k])continue;if(e.created&&seen.has(mark)){gone[k]=e.created;continue}seen.add(mark);entries[k]=e}
 const types=new Map();for(const t of [...(a.types||[]),...(b.types||[])]){const k=t.kind+'|'+t.name,o=types.get(k);if(!o||(t.at||0)>(o.at||0)||(t.at||0)===(o.at||0)&&!t.hidden)types.set(k,t)}
 return {entries,gone,types:[...types.values()].sort((x,y)=>(x.at||0)-(y.at||0)||(x.kind+x.name<y.kind+y.name?-1:1))}
}
const plain=v=>Array.isArray(v)?v.map(plain):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,plain(v[k])])):v
const canon=d=>JSON.stringify(plain({entries:d.entries||{},gone:d.gone||{},types:d.types||[]}))
const whole=()=>{load();return {entries:Object.fromEntries(entries),types,gone}}
// Adds what the other devices wrote. Says whether anything here changed.
function take(other){const mine=whole(),both=merge(mine,other);if(canon(both)===canon(mine))return false;save(d=>Object.assign(d,both),true);return true}
return {api,backup,restore,whole,take,canon,onChange:f=>{changed=f},empty:()=>{load();return !entries.size}}
})()
const api=book_.api
