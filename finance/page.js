// The parts only the stand-alone app has: backup, restore, offline use and the home screen.
const phone=matchMedia('(pointer:coarse)').matches,installed=matchMedia('(display-mode:standalone)').matches||navigator.standalone===true
const apple=/iPhone|iPad/.test(navigator.userAgent)||(/Macintosh/.test(navigator.userAgent)&&navigator.maxTouchPoints>1)
$('backup').onclick=()=>run(async()=>{$('sync').close()
 const name='AKA-sanhuu-'+ub(Date.now()/1000).slice(0,10)+'.json',file=new File([book_.backup()],name,{type:'application/json'})
 if(phone&&navigator.canShare?.({files:[file]})){try{await navigator.share({files:[file]})}catch(e){if(e.name!=='AbortError')throw Error('Хуваалцаж чадсангүй. Дахин оролдоно уу.')}return}
 const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000)
})
$('restore').onclick=()=>{$('sync').close();$('file').click()}
$('file').onchange=()=>run(async()=>{
 const f=$('file').files[0];if(!f)return
 const n=book_.restore(await f.text());$('file').value='';await loadEntries();hint()
 $('undo').textContent=n?n+' бичилт нэмэгдлээ':'Шинэ бичилт алга'
})
function hint(){$('hint').hidden=installed||!(apple||book_.empty());$('hint').textContent=apple?'Эхлээд Share → Add to Home Screen дараад, дэлгэц дээрх дүрсээс нь нээж бичээрэй. Дараа нь «Холбох» дарж төхөөрөмжүүдээ нэгтгээрэй.':'«Холбох» дарвал бичсэн зүйл тань бүх төхөөрөмжид тань ижил байна.'}
hint()
// An app left open overnight moves on to the new day, unless another date was picked.
let day=$('entryDay').value
document.addEventListener('visibilitychange',()=>{
 if(document.hidden)return
 const now=ub(Date.now()/1000).slice(0,10);if(now===day)return
 if($('entryDay').value===day)$('entryDay').value=now
 if($('month').value===day.slice(0,7)){$('month').value=now.slice(0,7);run(loadEntries)}
 day=now
})
addEventListener('storage',e=>{if(e.key===KEY)loadEntries().catch(()=>{})})
navigator.storage?.persist?.().catch(()=>{})
// Looks for a new version when the app is opened again, and every hour.
navigator.serviceWorker?.register('sw.js').then(r=>{const look=()=>{if(!document.hidden)r.update().catch(()=>{})};document.addEventListener('visibilitychange',look);setInterval(look,36e5)}).catch(()=>{})
run(loadEntries).then(sync.start)
