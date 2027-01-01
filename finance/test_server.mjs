// Test only: serves the built app like Vercel does, with the real sync code and a file instead of Blob storage. node test_server.mjs SITE STORE PORT
import http from 'node:http'
import {createHash} from 'node:crypto'
import {existsSync,readFileSync,writeFileSync} from 'node:fs'
import {serve} from './api/_sync.mjs'
const [,,site,file,port]=process.argv,headers=Object.fromEntries(JSON.parse(readFileSync(site+'/vercel.json')).headers[0].headers.map(h=>[h.key,h.value]))
const tag=t=>'"'+createHash('md5').update(t).digest('hex')+'"',have=()=>existsSync(file)?readFileSync(file,'utf8'):''
const api=serve({read:async()=>have()?{text:have(),etag:tag(have())}:null,write:async(t,etag)=>{if((have()?tag(have()):'')!==etag)return null;writeFileSync(file,t);return tag(t)}})
const types={html:'text/html',js:'text/javascript',css:'text/css',png:'image/png',webmanifest:'application/manifest+json'}
http.createServer(async(q,r)=>{
 const path=new URL(q.url,'http://x').pathname
 if(path==='/api/book'){const a=[];for await(const c of q)a.push(c);const d=await api(new Request('http://x'+q.url,{method:q.method,headers:q.headers,body:a.length?Buffer.concat(a):undefined}));r.writeHead(d.status,{...headers,...Object.fromEntries(d.headers)});return r.end(await d.text())}
 const name=path==='/'?'index.html':path.slice(1)
 try{const f=readFileSync(site+'/'+name);r.writeHead(200,{...headers,'Content-Type':types[name.split('.').pop()]||'text/plain'});r.end(f)}catch{r.writeHead(404);r.end()}
}).listen(Number(port),'127.0.0.1',()=>console.log('ready'))
