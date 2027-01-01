// Stand-in for the server on GitHub Pages. Made-up data, kept in this tab only. No AI runs and nothing is sent anywhere.
(()=>{
const D=window.DEMO,STEP=3000,KEY='aka-demo'
const pad=n=>String(n).padStart(2,'0'),today=()=>new Date(Date.now()+288e5).toISOString().slice(0,10)
const month=back=>{const [y,m]=today().split('-').map(Number),n=y*12+m-1-back;return Math.floor(n/12)+'-'+pad(n%12+1)}
function seed(){
 const now=Date.now()/1000,entries=[],add=(day,kind,amount,category,note='')=>entries.push({id:'e'+entries.length,day,kind,amount,category,note})
 ;[[4200000,2650000],[3900000,2980000],[4600000,2410000],[4100000,3120000],[5200000,2890000],[4800000,2540000]].forEach(([plus,minus],i)=>{
  const m=month(5-i);add(m+'-01','income',plus,'Төсөл','Жишээ орлого')
  ;[['Хүнс',.36],['Түрээс',.3],['Тээвэр',.16],['Өөрийгөө арчлах',.1],['Бусад',.08]].forEach(([c,k])=>(c==='Түрээс'?[1]:[.4,.25,.35]).forEach((part,n)=>{const day=m+'-'+pad(3+n*9+Math.round(k*8));add(day>today()?today():day,'expense',Math.round(minus*k*part),c)}))})
 ;[300000,300000,450000,-250000,600000,500000].forEach((n,i)=>add(month(5-i)+'-01',n<0?'withdraw':'saving',Math.abs(n),n<0||i%2?'Аялал':'Нөөц мөнгө'))
 const mission=(id,brief,team,status,done)=>({id,brief,team,status,quick:true,solo:'',created:'2027-01-01',outputs:D.quick[team].slice(0,done).map((a,i)=>draft(id+i,id,a,brief)),versions:[],redo:[],creative:done>2,step:null})
 return {stopped:false,entries,n:10,missions:[
  mission('m3','Шинэ кофе шопын 30 секундийн видео зохиол гарга.','film','queued',0),
  mission('m2','Хүүхдийн номын дэлгүүрийн вебсайтын бүтэц гарга.','product','approval',0),
  mission('m1','Гар урлалын савангийн нэр, савлагааны санаа гарга.','identity','completed',5)],
  jobs:[{id:'j1',title:'Кофены түүх',platform:'youtube',due:Math.floor(now+86400),state:'scheduled'},{id:'j2',title:'Өглөөний аяга',platform:'instagram',due:Math.floor(now+3*86400),state:'draft'}]}
}
function draft(id,mission,agent,brief){return {id,mission,agent,complete:1,seconds:3,content:'Жишээ ноорог · '+agent+'\n\nДаалгавар: '+brief+'\n\n'+D.duties[agent]+'\n\nЭнэ бол демо. Жинхэнэ системд таны компьютер дээрх AI энд бүрэн ноорог бичнэ.'}}
let s;try{s=JSON.parse(sessionStorage.getItem(KEY))}catch{}
s=s||seed()
const pool=m=>m.solo?(m.solo==='Сүлд'?['Сүлд']:[m.solo,'Сүлд']):m.quick?D.quick[m.team]:D.teams[m.team][1]
// Work moves forward with the clock, one agent at a time, and stops at the same two owner checks as the real app.
function tick(){
 if(s.stopped)return
 for(let guard=0;guard<40;guard++){
  let m=s.missions.find(m=>m.status==='running')
  if(!m){m=[...s.missions].reverse().find(m=>m.status==='queued');if(!m)return;m.status='running';m.step=null;m.from=Date.now()}
  if(!m.step){
   const next=m.redo[0]||pool(m).find(a=>!m.outputs.some(o=>o.agent===a))
   if(!next){m.status='review';continue}
   m.step={agent:next,started:m.from}
  }
  if(Date.now()-m.step.started<STEP)return
  const a=m.step.agent,old=m.outputs.findIndex(o=>o.agent===a),made=draft(++s.n,m.id,a,m.brief)
  if(old>=0){m.versions.push({id:m.outputs[old].id,agent:a});m.outputs[old]=made;made.content='Зассан хувилбар\n'+made.content}else m.outputs.push(made)
  if(m.redo[0]===a)m.redo.shift()
  m.from=m.step.started+STEP;m.step=null
  if(a==='Сондор'&&!m.creative&&!m.solo){m.status='creative_approval'}
 }
}
const fail=(text,code=409)=>{throw Object.assign(Error(text),{code})}
function command(q){
 const m=s.missions.find(m=>m.id===q.get('selected'))||s.missions[0],w=s.missions.find(m=>m.status==='running'),at=w?.step&&{agent:w.step.agent,started:Math.floor(w.step.started/1000)}
 const r={working:at?{mission:w.id,...at}:null,duties:D.duties,stopped:s.stopped,missions:s.missions.map(({id,brief,status,created})=>({id,brief,status,created})),total:s.missions.length,active:m?{id:m.id,brief:m.brief,status:m.status,created:m.created}:null,team:m?.team||null,plan:null,notes:[],outputs:m?.outputs||[],versions:m?.versions||[],pool:m?pool(m):[],quick:!!m?.quick,solo:m?.solo||'',progress:m&&m===w?at:null,teams:D.teams,quick_teams:D.quick,roles:D.roles,mode:'test'}
 const text=JSON.stringify(r);let h=5381;for(let i=0;i<text.length;i++)h=(h*33^text.charCodeAt(i))>>>0
 const version='v'+h;return version===q.get('version')?{version,unchanged:true}:{...r,version}
}
const sum=(list,key)=>{const g={};for(const e of list)g[e[key]]=(g[e[key]]||0)+e.amount;return Object.entries(g).sort((a,b)=>b[1]-a[1]).map(([name,amount])=>({name,amount:String(amount)}))}
const total=list=>list.reduce((n,e)=>n+e.amount,0),of=(m,k)=>s.entries.filter(e=>e.day.startsWith(m)&&e.kind===k)
const saved=day=>{const g={};for(const e of s.entries)if(['saving','withdraw'].includes(e.kind)&&e.day<=day)g[e.category]=(g[e.category]||0)+(e.kind==='saving'?e.amount:-e.amount);return g}
const halfYear=m=>{const [y,n]=m.split('-').map(Number);return [5,4,3,2,1,0].map(b=>{const t=y*12+n-1-b;return Math.floor(t/12)+'-'+pad(t%12+1)})}
const savings=m=>({month:String(total(of(m,'saving'))-total(of(m,'withdraw'))),names:Object.entries(saved(m+'-31')).filter(x=>x[1]).sort((a,b)=>b[1]-a[1]).map(([name,n])=>({name,amount:String(n)})),months:halfYear(m).map(k=>({month:k,total:String(Object.values(saved(k+'-31')).reduce((a,b)=>a+b,0))}))})
function dashboard(m){
 const months=halfYear(m),c=sum(of(m,'expense'),'category'),has=(...x)=>s.missions.filter(m=>x.includes(m.status))
 const rest=c.slice(5).reduce((n,x)=>n+Number(x.amount),0),waiting=has('approval','creative_approval','review','blocked','failed','paused')
 return {months:months.map(k=>({month:k,income:String(total(of(k,'income'))),expense:String(total(of(k,'expense')))})),categories:[...c.slice(0,5),...(rest?[{name:'Бусад ангилал',amount:String(rest)}]:[])],missions:{waiting:waiting.slice(0,5).map(({brief,status})=>({brief,status})),waiting_total:waiting.length,active:has('queued','running').length,completed:has('completed').length},posts:{upcoming:s.jobs,drafts:s.jobs.filter(j=>j.state==='draft').length,problems:[]}}
}
function personal(path,q,body){
 if(path==='overview')return {live:false,stopped:s.stopped,jobs:s.jobs.map(j=>({week:'demo',digest:'',caption:'',...j}))}
 if(path==='dashboard')return dashboard(q.get('month'))
 if(path==='entries'&&!body){const m=q.get('month'),plus=of(m,'income'),minus=of(m,'expense');return {month:m,hidden:s.hidden||[],savings:savings(m),incoming:String(total(plus)),outgoing:String(total(minus)),net:String(total(plus)-total(minus)),income:sum(plus,'category'),expense:sum(minus,'category'),items:s.entries.filter(e=>e.day.startsWith(m)).sort((a,b)=>b.day.localeCompare(a.day)).map(e=>({...e,amount:String(e.amount)}))}}
 if(path==='entries'){const amount=Number(String(body.amount).replace(/[,\s₮]/g,''));if(!(amount>0))fail('Дүнгээ шалгана уу',422);if(body.kind==='withdraw'&&amount>(saved(body.day)[body.category.trim()||'Бусад']||0))fail('Хуримтлалд хүрэлцэхгүй байна',422);const id='e'+ ++s.n;s.hidden=(s.hidden||[]).filter(t=>t.kind!==body.kind||t.name!==(body.category.trim()||'Бусад'));s.entries.unshift({id,day:body.day,kind:body.kind,amount,category:body.category.trim()||'Бусад',note:body.note.trim()});return {id}}
 if(path==='types'){s.hidden=(s.hidden||[]).filter(t=>t.kind!==body.kind||t.name!==body.name);if(body.hidden)s.hidden.push({kind:body.kind,name:body.name});return {ok:true}}
 const gone=path.match(/^entries\/(.+)\/delete$/);if(gone){s.entries=s.entries.filter(e=>e.id!==gone[1]);return {ok:true}}
 fail('Демо хувилбарт энэ үйлдэл ажиллахгүй. Жинхэнэ AKA OS таны компьютер дээр ажиллана.')
}
function answer(path,q,body){
 tick()
 if(path.startsWith('personal/'))return personal(path.slice(9),q,body)
 if(path==='command')return command(q)
 if(path==='control/stop'){s.stopped=true;for(const m of s.missions)if(['queued','running','creative_approval'].includes(m.status)){m.status='paused';m.step=null}return {ok:true}}
 if(path==='control/resume'){s.stopped=false;for(const m of s.missions)if(m.status==='paused')m.status='approval';return {ok:true}}
 if(path==='missions'){
  const rule=Object.entries(D.rules).find(([,r])=>new RegExp(r,'iu').test(body.brief)),team=body.agent?Object.keys(D.teams).find(k=>D.teams[k][1].includes(body.agent)):body.team==='auto'?(rule?rule[0]:'brand'):body.team,id='n'+ ++s.n
  s.missions.unshift({id,brief:body.brief,team,status:'approval',quick:body.quick,solo:body.agent,created:today(),outputs:[],versions:[],redo:[],creative:false,step:null});return {id}
 }
 const [,id,act]=path.match(/^missions\/([^/]+)\/(.+)$/)||[],m=s.missions.find(m=>m.id===id);if(!m)fail('Олдсонгүй',404)
 if(act==='report')return {demo:true,mission:m.brief,agents:m.outputs.map(o=>o.agent)}
 if(/download$/.test(act)){const o=m.outputs.find(o=>String(o.id)===act.split('/')[1]);return o?o.content:'Демо · өмнөх хувилбар'}
 const from={approve:['approval','queued'],creative:['creative_approval','queued'],finalize:['review','completed'],retry:['failed','approval']}[act]
 if(act!=='finalize'&&s.stopped)fail('Систем зогссон')
 if(act==='changes'){if(!['review','creative_approval'].includes(m.status))fail('Төлөв тохирохгүй');m.redo=body.agent==='Сүлд'||m.status!=='review'?[body.agent]:[body.agent,'Сүлд'];m.status='queued';return {ok:true}}
 if(!from||m.status!==from[0])fail('Төлөв тохирохгүй')
 if(act==='creative')m.creative=true
 m.status=from[1];return {ok:true}
}
window.fetch=async(url,o={})=>{
 const u=new URL(url,location.origin);let data,status=200
 try{data=answer(decodeURIComponent(u.pathname.replace(/^\/api\//,'')),u.searchParams,typeof o.body==='string'?JSON.parse(o.body):o.body)}catch(e){data={detail:e.message};status=e.code||500}
 sessionStorage.setItem(KEY,JSON.stringify(s))
 return new Response(typeof data==='string'?data:JSON.stringify(data),{status,headers:{'Content-Type':'application/json'}})
}
// The sample opens without a login. There is no key to type here.
if(!sessionStorage.getItem('aka-handoff'))sessionStorage.setItem('aka-handoff','key=demo')
})()
