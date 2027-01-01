// One command, one finished post. The agents write it here; the owner publishes it with one button in the separate publisher (social/).
const poster=(()=>{
const PUBLISHER='https://aka-social.vercel.app/#post=',box=$('poster')
let shown='',sending=false
const packed=p=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(p)))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')
const link=(p,name)=>'<a class="buffer" data-publish target="_blank" rel="noopener noreferrer" href="'+PUBLISHER+packed(p)+'">'+name+'</a>'
const field=(hint,name)=>'<form class="command"><input id="postLine" maxlength="1000" autocomplete="off" aria-label="'+hint+'" placeholder="'+hint+'"><button class="primary">'+name+'</button></form>'
function draw(){
 const p=AKA.lastPost(),open=p&&p.status!=='completed',now=!p?'':p.id+p.status+(p.step?.agent||'')+(p.pack?1:0)
 if(now===shown&&box.innerHTML)return
 const typed=$('postLine')?.value||'',same=shown.startsWith(p?.id||'-')&&open;shown=now
 if(!open)box.innerHTML=field('Юуны тухай пост хийх вэ?','Пост хийх')+(p?.pack?'<small>Сүүлийн пост: '+esc(p.pack.title)+' · '+link(p.pack,'Дахин нээх ↗')+'</small>':'')
 else if(p.status==='review'&&p.pack)box.innerHTML='<small>Пост бэлэн</small><pre>'+esc(p.pack.text)+'</pre><div class="row center">'+link(p.pack,'Нийтлэх →')+'<button data-drop>Болих</button></div>'+field('Өөрчлөх зүйл байвал бичнэ үү','Засуулах')
 else if(['queued','running'].includes(p.status))box.innerHTML='<div class="row center"><span class="tag gold">'+esc(p.step?.agent||'Баг')+' ажиллаж байна…</span><small>'+esc(p.brief)+'</small></div><small>Хуудсаа нээлттэй байлгаарай.</small>'
 else box.innerHTML='<p>'+(p.status==='paused'?'Систем зогссон. Сэргээгээд үргэлжлүүлнэ үү.':'Пост бэлэн болсонгүй.')+'</p><div class="row center"><button class="primary" data-again>Дахин оролдох</button><button data-drop>Болих</button></div>'
 if(typed&&(!same||p.status!=='review')&&$('postLine'))$('postLine').value=typed
}
async function act(job){if(sending)return;sending=true;$('error').textContent='';try{await job()}catch(e){$('error').textContent=e.message}finally{sending=false;draw()}}
box.onsubmit=e=>{e.preventDefault();const line=$('postLine').value.trim(),p=AKA.lastPost();act(async()=>{await AKA.post(line,p?.status==='review'?p.id:'');if($('postLine'))$('postLine').value=''})}
box.onclick=e=>{
 const p=AKA.lastPost();if(!p)return
 if(e.target.closest('[data-publish]')){navigator.clipboard?.writeText(p.pack.text).catch(()=>{});if(p.status==='review')act(()=>AKA.endPost(p.id))}
 if(e.target.closest('[data-drop]'))act(()=>AKA.endPost(p.id))
 if(e.target.closest('[data-again]'))act(()=>AKA.retryPost(p.id))
}
AKA.ready().then(()=>{draw();setInterval(draw,700)},()=>{})
})()
