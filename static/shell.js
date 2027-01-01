// Shared by every page: header, navigation and the in-memory owner key.
const $=id=>document.getElementById(id)
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const PAGES=[['office','Оффис','index.html'],['missions','Даалгавар','index.html'],['summary','Самбар','personal.html'],['studio','Контент','personal.html'],['calendar','Хуваарь','personal.html'],['finance','Санхүү','personal.html'],['mail','Gmail','personal.html']]
// Start.cmd opens the page with the key in the address fragment, which is never sent to a server and is removed at once.
// Between pages it is handed over through this tab's storage and deleted on arrival, so it is not kept there.
const arrived=new URLSearchParams(location.hash.slice(1)||sessionStorage.getItem('aka-handoff')||'')
sessionStorage.removeItem('aka-handoff')
if(location.hash)history.replaceState(null,'',location.pathname)
document.querySelector('header').innerHTML='<a class="logo" href="index.html"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M2 20 12 3 22 20H10l4-7"/></svg>AKA OS</a><nav id="tabs" aria-label="Үндсэн цэс" hidden>'+PAGES.map(([id,name])=>'<button data-tab="'+id+'">'+name+'</button>').join('')+'</nav><div class="tools" id="tools" hidden></div>'
function go(id){
 const page=PAGES.find(p=>p[0]===id)[2]
 if(page===(location.pathname.split('/').pop()||'index.html'))openTab(id)
 else{sessionStorage.setItem('aka-handoff',new URLSearchParams({key:token,tab:id}));location.href=page}
}
$('tabs').onclick=e=>{const id=e.target.dataset.tab;if(id)go(id)}
document.querySelector('.logo').onclick=e=>{if(token){e.preventDefault();go('office')}}
function mark(id){document.querySelectorAll('#tabs button').forEach(b=>{b.classList.toggle('on',b.dataset.tab===id);if(b.dataset.tab===id){b.setAttribute('aria-current','page');b.scrollIntoView({block:'nearest',inline:'center'})}else b.removeAttribute('aria-current')})}
function duration(s){return s<60?s+' сек':Math.floor(s/60)+' мин '+s%60+' сек'}
