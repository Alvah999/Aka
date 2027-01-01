// Keeps the app's own files on the device, so it opens without internet. It leaves the sync requests alone.
const CACHE='aka-finance-VERSION',FILES=[/* FILES */]
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting())))
// A new version replaces the old one and shows itself: pages still open on the old version are loaded again.
self.addEventListener('activate',e=>e.waitUntil((async()=>{
 const old=(await caches.keys()).filter(n=>n.startsWith('aka-finance-')&&n!==CACHE);await Promise.all(old.map(n=>caches.delete(n)));await self.clients.claim()
 // Not waited for: the reload itself needs this worker to be active.
 if(old.length)for(const c of await self.clients.matchAll({type:'window'}))c.navigate(c.url).catch(()=>{})
})()))
self.addEventListener('fetch',e=>{
 if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin||new URL(e.request.url).pathname.startsWith('/api/'))return
 e.respondWith(caches.open(CACHE).then(c=>c.match(e.request.mode==='navigate'?'./':e.request)).then(hit=>hit||fetch(e.request)))
})
