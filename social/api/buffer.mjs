// The only code that knows the Buffer key. The key and the owner's passcode are set in Vercel, never in this repository.
// Nothing is posted unless the owner's own device sends the passcode with the request.
import {createHash,timingSafeEqual} from 'node:crypto'
const env=name=>(process.env[name]||'').trim()
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}})
const fail=(text,status=400)=>{throw Object.assign(Error(text),{status})}
const hash=text=>createHash('sha256').update(text).digest()

async function buffer(query,variables){
 const r=await fetch(env('BUFFER_API_URL')||'https://api.buffer.com',{method:'POST',headers:{Authorization:'Bearer '+env('BUFFER_API_KEY'),'Content-Type':'application/json'},body:JSON.stringify({query,variables}),signal:AbortSignal.timeout(25000)})
 if(r.status===401)fail('Buffer түлхүүр буруу эсвэл хугацаа нь дууссан байна.',502)
 if(r.status===429)fail('Buffer-ийн хязгаарт хүрлээ. Хэсэг хүлээгээд дахин оролдоно уу.',429)
 const d=await r.json().catch(()=>({}))
 if(!d.data||d.errors?.length)fail('Buffer: '+String(d.errors?.[0]?.message||'хариу өгсөнгүй ('+r.status+')').slice(0,300),502)
 return d.data
}
async function channels(){
 const {account}=await buffer('query{account{organizations{id name}}}'),all=[]
 if(!account?.organizations?.length)fail('Buffer түлхүүрт дансаа унших эрх (account) алга. Шинэ түлхүүр үүсгэнэ үү.',502)
 for(const o of account.organizations){
  const d=await buffer('query($input:ChannelsInput!){channels(input:$input){id name displayName service isDisconnected isLocked}}',{input:{organizationId:o.id}})
  for(const c of d.channels)all.push({id:c.id,organization:o.id,name:c.displayName||c.name,service:c.service,ready:!c.isDisconnected&&!c.isLocked})
 }
 return all
}
const TYPES={'image/jpeg':'jpg','image/png':'png','video/mp4':'mp4','video/webm':'webm','video/quicktime':'mov'}
async function upload(request,organization){
 const type=(request.headers.get('content-type')||'').split(';')[0],end=TYPES[type];if(!end)fail('Зураг эсвэл видео файл биш байна.')
 if(!(await channels()).some(c=>c.organization===organization))fail('Buffer данс олдсонгүй.')
 const body=Buffer.from(await request.arrayBuffer());if(!body.length||body.length>4.4e6)fail('Файл 4 MB-аас том байна.',413)
 const b64=text=>Buffer.from(text).toString('base64')
 const r=await fetch((env('BUFFER_UPLOAD_URL')||'https://uploads.buffer.com')+'/uploads',{method:'POST',headers:{Authorization:'Bearer '+env('BUFFER_API_KEY'),'Tus-Resumable':'1.0.0','Content-Type':'application/offset+octet-stream','Upload-Length':String(body.length),'Upload-Metadata':'filename '+b64('aka.'+end)+',organizationId '+b64(organization)},body,signal:AbortSignal.timeout(60000)})
 const d=await r.json().catch(()=>({}))
 if(!r.ok||!d.id)fail(r.status===401||r.status===403?'Buffer түлхүүрт файл оруулах эрх (assets) алга. Шинэ түлхүүр үүсгэнэ үү.':'Buffer файлыг авсангүй ('+r.status+').',502)
 return {asset:d.id,video:type.startsWith('video')}
}
async function post(b){
 const channel=(await channels()).find(c=>c.id===b.channel);if(!channel?.ready)fail('Энэ данс Buffer-т холбогдоогүй байна.')
 const text=String(b.text||'').trim();if(!text||text.length>2200)fail('Бичвэрээ шалгана уу.')
 if(!['now','later','draft'].includes(b.when)||typeof b.asset!=='string'||!b.asset)fail('Хүсэлт дутуу байна.')
 const input={channelId:channel.id,text,schedulingType:'automatic',mode:'addToQueue',assets:[b.video?{video:{id:b.asset}}:{image:{id:b.asset,metadata:{altText:String(b.title||text).slice(0,200)}}}]}
 if(b.when==='now')input.mode='shareNow'
 if(b.when==='draft')input.saveToDraft=true
 if(b.when==='later'){const due=new Date(b.due);if(!(due>Date.now()+60000))fail('Ирээдүйн цаг сонгоно уу.');input.mode='customScheduled';input.dueAt=due.toISOString()}
 if(channel.service==='instagram')input.metadata={instagram:{type:b.video?'reel':'post',shouldShareToFeed:true}}
 if(channel.service==='youtube'){
  if(!b.video)fail('YouTube-д видео хэрэгтэй.')
  const title=String(b.title||'').replace(/[<>]/g,'').trim().slice(0,100);if(!title)fail('YouTube-д гарчиг хэрэгтэй.')
  input.text=text.replace(/[<>]/g,'');input.metadata={youtube:{title,categoryId:'22',privacy:['private','unlisted','public'].includes(b.privacy)?b.privacy:'private',madeForKids:false}}
 }
 const {createPost:r}=await buffer('mutation($input:CreatePostInput!){createPost(input:$input){__typename ... on PostActionSuccess{post{id status dueAt}} ... on MutationError{message}}}',{input})
 if(!r?.post)fail('Buffer: '+String(r?.message||'хүлээж авсангүй').slice(0,300),422)
 return r.post
}
// Buffer sends a moment later, so the owner sees whether the network really took it.
async function status(id){
 const {post:p}=await buffer('query($input:PostInput!){post(input:$input){id status externalLink error{message}}}',{input:{id}})
 return {status:p.status,link:/^https:\/\//.test(p.externalLink||'')?p.externalLink:'',error:p.error?.message||''}
}
export default {async fetch(request){
 try{
  if(!env('BUFFER_API_KEY'))fail('Тохиргоо дутуу: Vercel дээр BUFFER_API_KEY нэмээд дахин байршуулна уу.',503)
  // Hidden dots, a line break or a whole sentence copied instead of the key. The key itself is never shown or logged.
  if(!/^[\x21-\x7e]+$/.test(env('BUFFER_API_KEY')))fail('Vercel дээрх BUFFER_API_KEY түлхүүр биш байна: цэг (••••), зай эсвэл кирилл үсэг орсон. Buffer дээр Copy товчоор хуулж дахин хадгална уу.',503)
  if(env('AKA_PASSCODE').length<12)fail('Тохиргоо дутуу: Vercel дээрх AKA_PASSCODE 12 буюу түүнээс олон тэмдэгттэй байх ёстой.',503)
  const sent=decodeURIComponent((request.headers.get('authorization')||'').replace(/^Bearer /,''))
  if(!timingSafeEqual(hash(sent),hash(env('AKA_PASSCODE')))){await new Promise(r=>setTimeout(r,1000));fail('Нууц үг буруу байна.',401)}
  const q=new URL(request.url,'http://local').searchParams
  if(request.method==='GET')return json(q.get('post')?await status(q.get('post')):{channels:await channels()})
  if(request.method!=='POST')fail('Буруу хүсэлт',405)
  if(q.get('upload'))return json(await upload(request,q.get('upload')))
  return json(await post(await request.json().catch(()=>fail('Буруу хүсэлт'))))
 }catch(e){
  if(!e.status)console.error('publisher',e.name,String(e.cause?.code||''))
  return json({error:e.status?e.message:request.method==='GET'?'Buffer-тэй холбогдож чадсангүй. Дахин оролдоно уу.':'Холболт тасарлаа. Дахин илгээхээсээ өмнө Buffer-ээ шалгана уу.'},e.status||502)
 }
}}
