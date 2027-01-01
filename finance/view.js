// The finance page: one card to type in, one summary under it. Savings count as an outcome unless the switch is off.
const tugrik=n=>Number(n).toLocaleString('mn-MN')+' ₮'
const KINDS={expense:['Хүнс','Тээвэр','Өөрийгөө арчлах'],income:['Цалин']},SAVE='Хуримтлал',OTHER='Бусад'
const shiftMonth=(m,by)=>{const n=Number(m.slice(0,4))*12+Number(m.slice(5))-1+by;return Math.floor(n/12)+'-'+String(n%12+1).padStart(2,'0')}
let mode='',book=null,only='',full=false,turn=0
let counted=true;try{counted=localStorage.getItem('aka-finance-counted')!=='no'}catch{}
const SAVED='*saving',put=s=>Math.max(0,s)
// One tap on a type saves.
function chips(){
 const kind=$('entryKind').value;$('kinds').dataset.on=kind;$('kept').hidden=kind!=='saving'
 $('kinds').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.kind===kind))
 if(kind==='saving'){$('chips').classList.remove('editing');$('chips').innerHTML='<button type="button" class="save" data-save="saving"><i aria-hidden="true">+</i>Нэмэх</button><button type="button" class="take" data-save="withdraw"><i aria-hidden="true">−</i>Авах</button>';return}
 const types=(book?.now.types||[]).filter(t=>t.kind===kind),gone=new Set(types.filter(t=>t.hidden).map(t=>t.name))
 const used=book?[...book.now.items,...book.before.items].filter(i=>i.kind===kind).map(i=>i.category):[]
 const names=[...new Set([...KINDS[kind],...types.filter(t=>!t.hidden).map(t=>t.name),...used])].filter(c=>c!==OTHER&&!gone.has(c))
 const chip=c=>'<button type="button" data-category="'+esc(c)+'">'+esc(c)+'</button>'
 const mini=(id,sign,label,on)=>'<button type="button" class="mini'+(on?' on':'')+'" id="'+id+'" aria-label="'+label+'" title="'+label+'" aria-pressed="'+!!on+'">'+sign+'</button>'
 $('chips').classList.toggle('editing',mode==='delete')
 $('chips').innerHTML=mode==='delete'?names.map(c=>'<button type="button" data-hide="'+esc(c)+'" aria-label="Устгах: '+esc(c)+'">'+esc(c)+'<i aria-hidden="true">×</i></button>').join('')+mini('removeType','✓','Болсон',true):
  [...names,OTHER].map(chip).join('')+
  '<span class="minis">'+(mode==='add'?'<span class="new"><input id="newType" maxlength="40" placeholder="Шинэ төрөл" aria-label="Шинэ төрлийн нэр" autocomplete="off" enterkeyhint="done">'+mini('saveType','✓','Төрөл нэмэх',true)+'</span>':mini('addType','+','Төрөл нэмэх'))+(names.length?mini('removeType','−','Төрөл устгах'):'')+'</span>'
}
chips()
$('entryDay').value=ub(Date.now()/1000).slice(0,10);$('month').value=$('entryDay').value.slice(0,7)
$('entryAmount').oninput=e=>{const i=e.target;if(i.selectionStart!==i.value.length)return;const [whole,...rest]=i.value.replace(/[^\d.]/g,'').split('.');i.value=whole.replace(/\B(?=(\d{3})+$)/g,',')+(rest.length?'.'+rest.join('').slice(0,2):'')}
async function loadEntries(){
 const m=$('month').value,mine=++turn;if(!m)return
 const [now,before,year]=await Promise.all([api('entries?month='+m),api('entries?month='+shiftMonth(m,-1)),api('dashboard?month='+m)])
 if(mine!==turn)return
 book={now,before,months:year.months.map(x=>({month:x.month,income:Number(x.income),spent:Number(x.expense),saving:Number(x.saving)}))};only='';full=false;chips();showBook(m)
}
function showBook(m){
 $('savedTotal').textContent=tugrik(book.now.savings.total)
 $('counted').setAttribute('aria-checked',counted)
 // Taking more out of savings than was put in is not income: it only makes the balance larger.
 const r=book.now,saving=counted?Number(r.savings.month):0,plus=Number(r.incoming),minus=Number(r.outgoing)+put(saving),net=Number(r.net)-saving
 const past=Number(book.before.outgoing)+(counted?put(Number(book.before.savings.month)):0),months=book.months.map(x=>({...x,expense:x.spent+(counted?put(x.saving):0)}))
 const growth=counted?r.savings.months.map(x=>({month:x.month,saving:Number(x.total)})):[]
 const tile=(name,value,note,id)=>'<div class="box">'+name+'<b'+(id?' id="'+id+'"':'')+' title="'+tugrik(value)+'">'+(value<0?'−':'')+compact(Math.abs(value))+' ₮</b><small>'+(note||'&nbsp;')+'</small></div>'
 const tiles='<div class="tiles">'+tile('Орлого',plus,change(plus,Number(book.before.incoming)))+tile('Үлдэгдэл',net,saving<0?'Хуримтлалаас +'+compact(-saving):plus&&net>0?'Орлогын '+Math.round(net/plus*100)+'% үлдсэн':'','net')+tile('Зарлага',minus,saving>0?'Хуримтлал '+Math.round(saving/minus*100)+'%':change(minus,past))+'</div>'
 if(!months.some(x=>x.income||x.expense)&&!growth.some(x=>x.saving)){$('ledger').innerHTML=tiles+'<p class="muted empty">Дүнгээ бичээд төрлөө дарахад график энд гарна.</p>';return}
 const shown=[...r.expense.slice(0,7).map(c=>({name:c.name,amount:Number(c.amount),pick:c.name})),...(saving>0?[{name:SAVE,amount:saving,pick:SAVED}]:[])].sort((a,b)=>b.amount-a.amount),rest=r.expense.slice(7).reduce((n,c)=>n+Number(c.amount),0),top=shown[0]?.amount||1
 const bar=(name,n,pick)=>'<button class="bar" '+(pick?'data-only="'+esc(pick)+'"':'disabled')+'><div><span>'+esc(name)+'</span><span>'+compact(n)+' ₮ · '+Math.round(n/minus*100)+'%</span></div><span class="fill '+(pick===SAVED?'saving':'expense')+'" style="width:'+Math.min(100,100*n/top)+'%"></span></button>'
 $('ledger').innerHTML=tiles+'<div class="box"><h3 id="paceTitle"></h3><div class="legend"><small><span class="key expense"></span>Энэ сар</small><small id="past"><span class="key before"></span>Өмнөх сар</small></div><div class="chart" id="pace"></div></div>'+
 '<div class="pair"><div class="box"><h3>Юунд зарцуулсан бэ</h3><div class="fill-height bars">'+(shown.map(c=>bar(c.name,c.amount,c.pick)).join('')+(rest?bar('Бусад ангилал',rest):'')||'<p class="muted empty">Зарлага алга</p>')+'</div></div>'+
 '<div class="box"><h3>Сүүлийн 6 сар</h3><div class="fill-height"><div class="legend"><small><span class="key income"></span>Орлого</small><small><span class="key expense"></span>Зарлага</small></div><div class="chart" id="half"></div></div></div></div>'+(growth.some(x=>x.saving)?'<div class="box"><h3>Хуримтлалын өсөлт</h3><div class="chart" id="growth"></div></div>':'')+'<div class="box" id="items"></div>'
 drawPace(m);drawMonths(months,$('half'));if($('growth'))drawMonths(growth,$('growth'),[['saving',SAVE,'#12876a']])
 showItems()
}
const isSaving=i=>i.kind==='saving'||i.kind==='withdraw'
function showItems(){
 const all=book.now.items.filter(i=>(counted||!isSaving(i))&&(!only||(only===SAVED?isSaving(i):i.category===only&&i.kind==='expense'))),list=full||only?all:all.slice(0,6)
 $('ledger').querySelectorAll('[data-only]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.only===only))
 $('items').innerHTML='<h3>'+(only?esc(only===SAVED?SAVE:only)+' <button type="button" class="link" data-only="">× Бүгд</button>':'Бичилт')+'</h3>'+(list.map(i=>'<div class="item entry"><span><small>'+Number(i.day.slice(8))+'</small> '+esc(words(i.kind,i.category))+(i.note?' <small>'+esc(i.note)+'</small>':'')+'</span><span><b'+(isSaving(i)?' class="kept"':'')+'>'+sign(i.kind)+tugrik(i.amount)+'</b><button type="button" class="remove" data-delete="'+esc(i.id)+'" aria-label="Устгах">×</button></span></div>').join('')||'<p class="muted empty">Энэ сард бичилт алга</p>')+(list.length<all.length?'<button type="button" class="link" data-all>Бүгдийг харах · '+all.length+'</button>':'')
}
// Spending added up day by day, against the month before.
function drawPace(m){
 const host=$('pace'),today=ub(Date.now()/1000).slice(0,10),length=x=>new Date(Date.UTC(+x.slice(0,4),+x.slice(5),0)).getUTCDate()
 const climb=(items,days)=>{const d=Array(days).fill(0),s=Array(days).fill(0);for(const i of items){const at=Number(i.day.slice(8))-1,n=Number(i.amount);if(i.kind==='expense')d[at]+=n;else if(counted&&isSaving(i))s[at]+=i.kind==='saving'?n:-n}let n=0,k=0;return d.map((x,i)=>{n+=x;k+=s[i];return n+put(k)})}
 const last=Math.max(...book.now.items.filter(i=>i.kind==='expense'||counted&&isSaving(i)).map(i=>Number(i.day.slice(8))),0)
 const end=today.startsWith(m)?Math.max(Number(today.slice(8)),last):m<today.slice(0,7)?length(m):last
 const now=climb(book.now.items,length(m)).slice(0,end),old=climb(book.before.items,length(shiftMonth(m,-1))),days=Math.max(length(m),old.length),past=old.at(-1)?old:[]
 const same=old[Math.min(end,old.length)-1]||0,spent=now.at(-1)||0,gap=same?Math.round((spent-same)/same*100):0
 $('paceTitle').textContent=!same?'Зарлагын явц':gap===0?'Зарлага өмнөх сарын мөн үетэй ижил':'Зарлага өмнөх сарын мөн үеэс '+Math.abs(gap)+'% '+(gap>0?'их':'бага')
 $('past').hidden=!past.length
 const peak=Math.max(spent,old.at(-1));if(!peak){host.innerHTML='<p class="muted empty">Зарлага алга</p>';return}
 const W=Math.max(280,host.clientWidth),H=210,left=58,right=10,base=H-26,top=12,step=scale(peak),x=d=>left+(W-left-right)*d/(days-1),y=v=>base-(base-top)*v/(step*3)
 const path=list=>list.map((v,i)=>(i?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)).join('')
 host.innerHTML='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc($('paceTitle').textContent)+'. Энэ сар '+tugrik(spent)+', өмнөх сар нийт '+tugrik(old.at(-1))+'">'+axis(W,left,y,step)+
 [1,10,20,days].map(d=>'<text x="'+x(d-1)+'" y="'+(H-6)+'" text-anchor="'+(d===days?'end':'middle')+'">'+d+'</text>').join('')+(past.length?'<path d="'+path(past)+'" class="line before"/>':'')+(now.length?'<path d="'+path(now)+'L'+x(now.length-1)+' '+base+'L'+left+' '+base+'z" class="area"/><path d="'+path(now)+'" class="line"/><circle cx="'+x(now.length-1)+'" cy="'+y(spent)+'" r="5" class="dot"/>':'')+'<line class="cross" y1="'+top+'" y2="'+base+'" hidden/></svg><div class="tip" hidden></div>'
 const svg=host.firstChild,tip=host.lastChild,cross=svg.querySelector('.cross'),hide=()=>{tip.hidden=true;cross.setAttribute('hidden','')}
 svg.onpointermove=svg.onpointerdown=e=>{const r=svg.getBoundingClientRect(),k=Math.max(0,Math.min(days-1,Math.round(((e.clientX-r.left)*W/r.width-left)/(W-left-right)*(days-1))))
  tip.innerHTML=(k+1)+'-ний өдөр хүртэл'+(k<now.length?'<br><i class="expense"></i><b>'+tugrik(now[k])+'</b> Энэ сар':'')+(k<past.length?'<br><i class="before"></i><b>'+tugrik(old[k])+'</b> Өмнөх сар':'')
  tip.hidden=false;cross.removeAttribute('hidden');cross.setAttribute('x1',x(k));cross.setAttribute('x2',x(k));tip.style.left=Math.max(0,Math.min(host.clientWidth-tip.offsetWidth,x(k)*r.width/W-tip.offsetWidth/2))+'px';tip.style.top='-34px'}
 svg.onpointerleave=hide
}
function told(text,undo){
 $('undo').innerHTML='<span>'+esc(text)+'</span><button type="button" class="link">Буцаах</button>';clearTimeout(told.timer);told.timer=setTimeout(()=>$('undo').innerHTML='',8000)
 $('undo').lastChild.onclick=()=>run(async()=>{$('undo').innerHTML='';await undo();await loadEntries()})
}
const addEntry=(kind,amount,day,category,note)=>api('entries',{kind,amount:String(amount),day,category,note})
const words=(kind,name)=>kind==='saving'||kind==='withdraw'?(kind==='saving'?'Хуримтлалд нэмсэн':'Хуримтлалаас авсан')+(name===SAVE?'':' · '+name):name
const sign=kind=>kind==='income'||kind==='withdraw'?'+':'−'
// Amount, then one tap.
const record=(kind,category,field,day,note)=>run(async()=>{
 const amount=field.value
 if(!amount.trim()){field.classList.add('need');setTimeout(()=>{field.classList.remove('need');field.focus()},0);throw Error('Эхлээд дүнгээ бичнэ үү.')}
 const {id}=await addEntry(kind,amount,day.value,category,note.value)
 $('month').value=day.value.slice(0,7);field.value=note.value='';await loadEntries()
 told(words(kind,category)+' · '+sign(kind)+amount+' ₮',()=>api('entries/'+id+'/delete',{}))
})
const setType=(kind,name,hidden)=>api('types',{kind,name,hidden})
const hideType=name=>{const kind=$('entryKind').value;run(async()=>{await setType(kind,name,true);await loadEntries();told('Устгасан төрөл: '+name,()=>setType(kind,name,false))})}
const addType=()=>{const name=$('newType').value.trim();if(!name){mode='';chips();return}
 run(async()=>{if(name===SAVE)throw Error('Хуримтлалыг дээрх «Хуримтлал» товчоор бичнэ.');if(name===OTHER)throw Error('«'+name+'» төрөл аль хэдийн байна.');await setType($('entryKind').value,name,false);mode='';await loadEntries()})}
// Enter closes the phone keyboard, so the types are in view.
$('entry').onsubmit=e=>{e.preventDefault();if(document.activeElement?.id==='newType')addType();else document.activeElement?.blur()}
$('entry').onkeydown=e=>{if(e.target.id!=='newType')return;if(e.key==='Enter'){e.preventDefault();addType()}if(e.key==='Escape'){mode='';chips();$('addType').focus()}}
$('entry').onclick=e=>{const b=e.target.closest('button');if(!b)return
 if(b.dataset.save)record(b.dataset.save,SAVE,$('entryAmount'),$('entryDay'),$('entryNote'))
 else if(b.id==='addType'){mode='add';chips();$('newType').focus()}
 else if(b.id==='saveType')addType()
 else if(b.id==='removeType'){mode=mode==='delete'?'':'delete';chips();$('removeType')?.focus()}
 else if(b.dataset.hide)hideType(b.dataset.hide)
 else if(b.dataset.category)record($('entryKind').value,b.dataset.category,$('entryAmount'),$('entryDay'),$('entryNote'))}
$('kinds').onclick=e=>{const b=e.target.closest('[data-kind]');if(!b)return;$('entryKind').value=b.dataset.kind;mode='';chips();$('entryAmount').focus()}
$('counted').onclick=()=>{counted=!counted;try{localStorage.setItem('aka-finance-counted',counted?'yes':'no')}catch{}only='';full=false;if(book)showBook($('month').value)}
$('month').onchange=()=>run(loadEntries)
$('prevMonth').onclick=()=>{$('month').value=shiftMonth($('month').value,-1);run(loadEntries)}
$('nextMonth').onclick=()=>{$('month').value=shiftMonth($('month').value,1);run(loadEntries)}
$('ledger').onclick=e=>{
 const b=e.target.closest('button');if(!b)return
 if(b.hasAttribute('data-all')){full=true;showItems()}
 else if(b.hasAttribute('data-only')){only=only===b.dataset.only?'':b.dataset.only;showItems();if(only)$('items').scrollIntoView({block:'nearest',behavior:'smooth'})}
 else if(b.dataset.delete){const i=book.now.items.find(x=>x.id===b.dataset.delete);run(async()=>{await api('entries/'+i.id+'/delete',{});await loadEntries();told('Устгасан: '+words(i.kind,i.category),()=>addEntry(i.kind,i.amount,i.day,i.category,i.note))})}
}
