// Storage for the finance app: this browser only. Nothing is sent anywhere, and the page's security rules block it too.
const KEY='aka-finance'
const book_=(()=>{
const entries=new Map();let types=[]
const fail=text=>{throw Error(text)},pad=n=>String(n).padStart(2,'0')
const id=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,8)
// Read again before every action, so two open tabs never overwrite each other.
function load(){
 let d;try{d=JSON.parse(localStorage.getItem(KEY)||'{}')}catch{fail('Хадгалсан мэдээлэл гэмтсэн байна. Нөөцөөсөө сэргээнэ үү.')}
 entries.clear();for(const [k,e] of Object.entries(d.entries||{}))entries.set(k,e);types=d.types||[]
}
function save(change){
 const d={entries:Object.fromEntries(entries),types};change(d)
 try{localStorage.setItem(KEY,JSON.stringify(d))}catch{fail('Хадгалж чадсангүй. Хөтчийн хадгалах зай дүүрсэн эсвэл хаалттай байна.')}
 load()
}
const write=job=>job(),list=()=>({doc:k=>({set:e=>save(d=>{d.entries[k]=e})})}),typesDoc=()=>({set:v=>save(d=>{d.types=v.types})})
/* RULES */
async function api(url,body){
 load()
 const [path,query]=url.split('?'),gone=path.match(/^entries\/([^/]+)\/delete$/)
 if(gone){save(d=>{delete d.entries[gone[1]]});return {ok:true}}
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
 const named=new Set(types.map(t=>t.kind+t.name)),more=(Array.isArray(d.types)?d.types:[]).filter(t=>['income','expense'].includes(t?.kind)&&t.name&&!named.has(t.kind+t.name)).map(t=>({kind:t.kind,name:String(t.name).slice(0,40),hidden:!!t.hidden}))
 save(x=>{Object.assign(x.entries,fresh);x.types=[...x.types,...more]});return Object.keys(fresh).length
}
const same=e=>[e.day,e.kind,e.amount,e.category,e.note,e.created].join('|')
return {api,backup,restore,empty:()=>{load();return !entries.size}}
})()
const api=book_.api
