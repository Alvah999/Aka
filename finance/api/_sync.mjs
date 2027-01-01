// One owner's book, as locked text. The first passcode used becomes the owner's; the server sees neither it nor what is written.
import {createHash,timingSafeEqual} from 'node:crypto'
const MAX=3e6,KEEP=60000
const say=(d,status=200)=>new Response(JSON.stringify(d),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}})
const hash=t=>createHash('sha256').update(t).digest('hex'),match=(a,b)=>a.length===b.length&&timingSafeEqual(Buffer.from(a),Buffer.from(b))
// store: read() gives {etag,text} or null, write(text,etag) gives the new etag or null when someone else was first.
export function serve(store){
 // Remembered for a minute, so strangers' guesses do not use up the free storage requests.
 let known=null
 async function load(){const f=await store.read();if(!f){known=null;return null}const d=JSON.parse(f.text);known={auth:d.auth,salt:d.salt,until:Date.now()+KEEP};return {...d,etag:f.etag}}
 return async request=>{
  try{
   const token=(request.headers.get('authorization')||'').replace(/^Bearer /,''),fresh=()=>known&&known.until>Date.now()
   if(request.method==='GET'&&!token){if(!fresh())await load();return say({salt:known?.salt||''})}
   if(!/^[0-9a-f]{64}$/.test(token))return say({error:'Нууц үг буруу байна.'},401)
   const auth=hash(token),wrong=()=>say({error:'Нууц үг буруу байна.'},401)
   if(fresh()&&!match(known.auth,auth))return wrong()
   if(request.method==='GET'){
    const d=await load();if(!d)return say({etag:'',data:''})
    if(!match(d.auth,auth))return wrong()
    return say(decodeURIComponent(request.headers.get('x-have')||'')===d.etag?{same:true}:{etag:d.etag,data:d.data})
   }
   if(request.method!=='PUT')return say({error:'Буруу хүсэлт'},405)
   const raw=await request.text();if(raw.length>MAX)return say({error:'Бичилт хэт олон болсон байна. Нөөцөө аваад хуучнаа устгана уу.'},413)
   let b;try{b=JSON.parse(raw)}catch{}
   if(typeof b?.etag!=='string'||!/^[0-9a-f]{32}$/.test(b.salt)||!/^[A-Za-z0-9+/]+=*$/.test(b.data||''))return say({error:'Буруу хүсэлт'},400)
   if(b.etag&&!fresh()){const d=await load();if(d&&!match(d.auth,auth))return wrong()}
   const etag=await store.write(JSON.stringify({auth,salt:b.etag&&known?known.salt:b.salt,data:b.data}),b.etag)
   if(!etag)return say({error:'Өөр төхөөрөмж түрүүлж хадгаллаа.'},409)
   known={auth,salt:b.etag&&known?known.salt:b.salt,until:Date.now()+KEEP};return say({etag})
  }catch(e){console.error('book',e?.name,e?.message?.slice(0,200));return say({error:'Сервер түр ажиллахгүй байна. Бичсэн зүйл тань энэ төхөөрөмжид хадгалагдсан.'},500)}
 }
}
