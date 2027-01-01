// Test only: serves the publisher like Vercel does, and a pretend Buffer that follows the documented rules. Nothing leaves this computer.
import http from 'node:http'
import {readFile} from 'node:fs/promises'
const here=new URL('.',import.meta.url),headers=Object.fromEntries(JSON.parse(await readFile(new URL('vercel.json',here))).headers[0].headers.map(h=>[h.key,h.value]))
const posts=[],assets={};let refuse=''
const body=async r=>{const a=[];for await(const c of r)a.push(c);return Buffer.concat(a)}
const reply=(r,d,s=200)=>{r.writeHead(s,{'Content-Type':'application/json'});r.end(JSON.stringify(d))}
const mock=http.createServer(async(q,r)=>{
 const raw=await body(q);if(q.headers.authorization!=='Bearer test-key')return reply(r,{},401)
 if(q.url==='/uploads'){
  const meta=Object.fromEntries(q.headers['upload-metadata'].split(',').map(x=>x.split(' ')).map(([k,v])=>[k,Buffer.from(v,'base64').toString()]))
  if(q.headers['tus-resumable']!=='1.0.0'||q.headers['content-type']!=='application/offset+octet-stream'||Number(q.headers['upload-length'])!==raw.length||meta.organizationId!=='org1')return reply(r,{},400)
  const id='a'+(Object.keys(assets).length+1);assets[id]={name:meta.filename,size:raw.length,head:raw.subarray(0,12).toString('latin1')};return reply(r,{id,status:'ready'},201)
 }
 const {query,variables:v}=JSON.parse(raw)
 if(query.includes('organizations'))return reply(r,{data:{account:{organizations:[{id:'org1',name:'x'}]}}})
 if(query.includes('channels('))return reply(r,{data:{channels:[['ig','instagram'],['yt','youtube'],['li','linkedin']].map(([id,service])=>({id,name:'<b>'+id+'</b>',displayName:null,service,isDisconnected:false,isLocked:false}))}})
 if(query.includes('createPost(')){
  const i=v.input,a=i.assets[0],id=(a.image||a.video)?.id
  if(refuse===i.channelId)return reply(r,{data:{createPost:{__typename:'InvalidInputError',message:'Not allowed here'}}})
  if(!assets[id]||i.channelId==='ig'&&!i.metadata?.instagram?.type||i.channelId==='yt'&&(!a.video||!i.metadata.youtube.title))return reply(r,{errors:[{message:'bad input'}]})
  posts.push(i);return reply(r,{data:{createPost:{__typename:'PostActionSuccess',post:{id:'p'+posts.length,status:'scheduled'}}}})
 }
 if(query.includes('post('))return reply(r,{data:{post:{id:v.input.id,status:'sent',externalLink:'https://example.com/'+v.input.id,error:null}}})
 reply(r,{errors:[{message:'unknown query'}]})
}).listen(0,'127.0.0.1')
await new Promise(r=>mock.on('listening',r))
process.env.BUFFER_API_URL=process.env.BUFFER_UPLOAD_URL='http://127.0.0.1:'+mock.address().port
const {default:api}=await import('./api/buffer.mjs')
const site=http.createServer(async(q,r)=>{
 if(q.url.startsWith('/test/')){const [,,what,value]=q.url.split('/');if(what==='refuse')refuse=value||'';if(what==='key')process.env.BUFFER_API_KEY=decodeURIComponent(value);if(what==='setup')Object.assign(process.env,{BUFFER_API_KEY:'test-key',AKA_PASSCODE:'correct horse нууц'});return reply(r,{posts,assets})}
 if(q.url.startsWith('/api/buffer')){const b=await body(q),a=await api.fetch(new Request('http://local'+q.url,{method:q.method,headers:q.headers,body:b.length?b:undefined}));r.writeHead(a.status,{...headers,...Object.fromEntries(a.headers)});return r.end(Buffer.from(await a.arrayBuffer()))}
 const name=q.url==='/'?'index.html':q.url.slice(1)
 try{const f=await readFile(new URL(name,here));r.writeHead(200,{...headers,'Content-Type':{html:'text/html',js:'text/javascript',css:'text/css',png:'image/png'}[name.split('.').pop()]});r.end(f)}catch{r.writeHead(404);r.end()}
}).listen(0,'127.0.0.1',()=>console.log(site.address().port))
