// The 3D office: room, light, camera and live state. The employees and furniture are in models.js.
import * as T from './vendor/three.min.js'
import {add,box,desk,person,plant,sofa,solid,table,tube} from './models.js'

// Three columns, mirrored left and right. Management sits in the middle at the front.
const ZONES=[
 {name:'Стратеги',x:-9,z:-7.5,color:'#5b7fd6',rug:'#e3eafb',people:['Тэнүүн','Билгүүн','Төгөлдөр','Ухаан','Оюун','Хүсэл','Мэргэн']},
 {name:'Дизайн',x:0,z:-7.5,color:'#8a63e0',rug:'#ece5fd',people:['Сондор','Нандин','Мишээл','Уран','Эгшиг','Марал']},
 {name:'Контент',x:9,z:-7.5,color:'#e0789b',rug:'#fde8ef',people:['Уянга','Хулан','Эрмүүн','Энхжин','Алтан']},
 {name:'Технологи',x:-9,z:.7,color:'#3a9d94',rug:'#def3f0',people:['Солонго','Тулга','Тэнгис','Бат']},
 {name:'Бизнес',x:0,z:.7,color:'#c98a2e',rug:'#fbf0dc',people:['Золбоо','Арвижих','Түшиг','Анударь','Шударга']},
 {name:'Видео ба 3D',x:9,z:.7,color:'#dd6b4d',rug:'#fde7e0',people:['Анир','Огторгуй','Саруул','Дөлгөөн']},
 {name:'Удирдлага',x:0,z:6.2,color:'#6444d8',rug:'#e6dffb',people:['Тэмүүлэн','Сүлд']}]
const STATES={working:{icon:'●',color:'#6444d8'},you:{icon:'!',color:'#e08a00'},done:{icon:'✓',color:'#1d8a5b'},warn:{icon:'⚠',color:'#b4552a'},next:{icon:'…',color:'#8a87a0'}}
const BIG=1.28 // Employees and desks are drawn larger than the room scale so faces stay readable.
const still=matchMedia('(prefers-reduced-motion: reduce)').matches

// Painted textures
function paint(w,h,draw,repeat){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;if(repeat){t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(...repeat)}return t}
const random=(n=7)=>()=>(n=n*16807%2147483647)/2147483647
const oak=()=>paint(1024,1024,d=>{
 const r=random();for(let row=0;row<8;row++){let x=-r()*400;while(x<1024){const w=330+r()*260,y=row*128;d.fillStyle='hsl('+(31+r()*4)+','+(25+r()*6)+'%,'+(70+r()*5)+'%)';d.fillRect(x,y,w,128)
  for(let i=0;i<26;i++){d.strokeStyle='rgba(122,82,46,'+(.03+r()*.07)+')';d.lineWidth=1+r()*2;const q=y+r()*128,k=(r()-.5)*16;d.beginPath();d.moveTo(x,q);d.bezierCurveTo(x+w*.3,q+k,x+w*.7,q-k,x+w,q);d.stroke()}
  d.fillStyle='rgba(92,60,34,.34)';d.fillRect(x,y,2,128);d.fillRect(x,y,w,2);x+=w}}},[5,4])
const carpet=(color,w,h)=>paint(w*96,h*96,d=>{
 const W=w*96,H=h*96,r=random(11);d.beginPath();d.roundRect(3,3,W-6,H-6,44);d.clip();d.fillStyle=color;d.fillRect(0,0,W,H)
 for(let i=0;i<W*H/22;i++){d.fillStyle=r()>.5?'rgba(255,255,255,.2)':'rgba(70,50,110,.055)';d.fillRect(r()*W,r()*H,3,2)}
 d.strokeStyle='rgba(255,255,255,.85)';d.lineWidth=5;d.beginPath();d.roundRect(20,20,W-40,H-40,30);d.stroke()})
const view=()=>paint(512,384,d=>{
 const g=d.createLinearGradient(0,0,0,384);g.addColorStop(0,'#8fc3f2');g.addColorStop(.65,'#dcefff');g.addColorStop(1,'#fff3e0');d.fillStyle=g;d.fillRect(0,0,512,384)
 d.fillStyle='rgba(255,255,255,.85)';for(const [x,y,k] of [[120,90,1],[370,130,.8]])for(const [a,b,c] of [[0,0,34],[36,6,26],[-34,8,24],[12,-16,26]]){d.beginPath();d.arc(x+a*k,y+b*k,c*k,0,7);d.fill()}
 for(const [c,y,k] of [['#a9c7dd',265,28],['#8db5a4',305,20]]){d.fillStyle=c;d.beginPath();d.moveTo(0,384);for(let x=0;x<=512;x+=8)d.lineTo(x,y+Math.sin(x*.015+k)*k+Math.sin(x*.04)*6);d.lineTo(512,384);d.fill()}})
const shade=()=>paint(128,128,d=>{const g=d.createRadialGradient(64,64,6,64,64,64);g.addColorStop(0,'rgba(48,32,58,.55)');g.addColorStop(.5,'rgba(48,32,58,.26)');g.addColorStop(1,'rgba(48,32,58,0)');d.fillStyle=g;d.fillRect(0,0,128,128)})
const mark=()=>paint(128,128,d=>{d.strokeStyle='#fff';d.lineWidth=12;d.lineJoin='round';d.beginPath();d.moveTo(16,104);d.lineTo(64,20);d.lineTo(112,104);d.lineTo(54,104);d.lineTo(74,68);d.stroke()})
function flat(w,h,material,x,y,z,order){const m=new T.Mesh(new T.PlaneGeometry(w,h),material);m.rotation.x=-Math.PI/2;m.position.set(x,y,z);m.renderOrder=order;return m}

function sign(text,color){
 const c=document.createElement('canvas');c.width=512;c.height=96;const d=c.getContext('2d');d.font='600 46px "Segoe UI",Arial,sans-serif';d.fillStyle=color;d.textAlign='center';d.textBaseline='middle';d.fillText(text,256,50)
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8
 const m=new T.Mesh(new T.PlaneGeometry(4.2,.79),new T.MeshBasicMaterial({map:t,transparent:true,depthWrite:false}));m.rotation.x=-Math.PI/2;m.renderOrder=4;return m
}

export function start(host,{onPick}){
 const scene=new T.Scene(),renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'})
 // Full quality needs a graphics card. Without one, or when frames come slowly, the office steps down by itself.
 const gl=renderer.getContext(),info=gl.getExtension('WEBGL_debug_renderer_info'),software=/swiftshader|llvmpipe|basic render|software/i.test(info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):'')
 let pause=32,slow=0,level=0
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
 host.append(renderer.domElement);renderer.domElement.setAttribute('aria-hidden','true')
 const tags=document.createElement('div');tags.className='tags';host.append(tags)
 const camera=new T.PerspectiveCamera(30,1,.1,120),controls=new T.OrbitControls(camera,renderer.domElement)
 Object.assign(controls,{enableDamping:!still,enablePan:false,minPolarAngle:.5,maxPolarAngle:1.25,minAzimuthAngle:-.9,maxAzimuthAngle:.9,minDistance:9,maxDistance:80,enableZoom:matchMedia('(pointer:coarse)').matches})
 // Soft studio light from all sides, a warm sun through the room, and colours kept true to the design.
 renderer.toneMapping=T.NeutralToneMapping;renderer.toneMappingExposure=1
 if(!software){const studio=new T.PMREMGenerator(renderer);scene.environment=studio.fromScene(new T.RoomEnvironment(),.04).texture;scene.environmentIntensity=.36;studio.dispose()}
 controls.addEventListener('change',()=>dirty=true)
 scene.add(new T.HemisphereLight('#ffffff','#d9c8c4',.42))
 const fine=!matchMedia('(pointer:coarse)').matches,sun=new T.DirectionalLight('#ffecd6',2.45);sun.position.set(-9,18,12);sun.castShadow=true;sun.shadow.mapSize.setScalar(fine?4096:2048);sun.shadow.radius=3;sun.shadow.bias=-.0004;sun.shadow.normalBias=.025
 Object.assign(sun.shadow.camera,{left:-18,right:18,top:14,bottom:-14,near:4,far:44});scene.add(sun);renderer.shadowMap.autoUpdate=false
 // The screen of whoever is working lights their face.
 const glow=new T.PointLight('#a88bff',0,2.4,1.5);scene.add(glow)
 const room=[],people=new Map(),hits=[],spots=[],dim=(x,z,w,d)=>{const g=new T.PlaneGeometry(w,d);g.rotateX(-Math.PI/2);g.translate(x,.024,z);spots.push(g)}
 add(room,box(29,.3,21.6,.06),'#d9c3a8',{at:[0,-.16,-.2],rough:.6})
 const boards=flat(28.9,21.5,new T.MeshStandardMaterial({map:oak(),roughness:.5}),0,.002,-.2,0);boards.receiveShadow=true;scene.add(boards)
 add(room,box(29,3.3,.24,.05),'#f6f1f4',{at:[0,1.5,-10.9],rough:.95});add(room,box(28.6,.85,.06,.015),'#e3dbf3',{at:[0,.43,-10.76],rough:.8});add(room,box(28.6,.06,.1,.02),'#ffffff',{at:[0,.87,-10.74],rough:.5});add(room,box(28.6,.14,.1,.02),'#ffffff',{at:[0,.07,-10.73],rough:.5})
 for(const s of [-1,1]){add(room,box(.24,1.1,21.6,.05),'#f6f1f4',{at:[s*14.4,.4,-.2],rough:.95});add(room,box(.1,.14,21.2,.02),'#ffffff',{at:[s*14.25,.07,-.2],rough:.5})
  for(const [x,z,k] of [[13.5,-9.9,1.2],[13.5,8.9,1.2],[4.5,-9.9,1],[3.5,6.6,1]]){plant(room,s*x,z,k);dim(s*x,z,1.2*k,1.2*k)}
  sofa(room,s*9,5.2,0);sofa(room,s*9,8.4,Math.PI);table(room,s*9,6.8);dim(s*9,5.2,3,1.6);dim(s*9,8.4,3,1.6);dim(s*9,6.8,1.7,1.7)}
 const sky=new T.MeshBasicMaterial({map:view(),toneMapped:false})
 for(const x of [-10.5,-7.2,-3.3,0,3.3,7.2,10.5]){
  const pane=new T.Mesh(new T.PlaneGeometry(2.1,1.5),sky);pane.position.set(x,1.95,-10.765);scene.add(pane)
  for(const s of [-1,1]){add(room,box(2.34,.11,.14,.02),'#ffffff',{at:[x,1.95+s*.79,-10.73],rough:.4});add(room,box(.11,1.68,.14,.02),'#ffffff',{at:[x+s*1.1,1.95,-10.73],rough:.4})}
  add(room,box(.05,1.5,.08,.012),'#ffffff',{at:[x,1.95,-10.73],rough:.4});add(room,box(2.5,.06,.3,.02),'#ffffff',{at:[x,1.12,-10.66],rough:.4})
 }
 const badge=mark()
 for(const zone of ZONES){
  const big=zone.people.length>2,w=big?7.8:4.6,d=big?5.9:3.4,cols=Math.min(4,zone.people.length>4?Math.ceil(zone.people.length/2):zone.people.length===4?2:zone.people.length)
  const rug=flat(w,d,new T.MeshStandardMaterial({map:carpet(zone.rug,w,d),transparent:true,roughness:1,depthWrite:false}),zone.x,.014,zone.z,1);rug.receiveShadow=true;scene.add(rug)
  const title=sign(zone.name,zone.color);title.position.set(zone.x,.05,zone.z+d/2-.32);scene.add(title)
  zone.people.forEach((name,i)=>{
   const row=Math.floor(i/cols),inRow=Math.min(cols,zone.people.length-row*cols),x=zone.x+(i%cols-(inRow-1)/2)*(cols>3?1.87:2.3),z=zone.z+(big?-2.2+row*2.35:-.8)
   const p=person(name,people.size,zone.color);p.group.position.set(x,0,z);p.group.scale.setScalar(BIG);const set=[];desk(set,zone.color,p.seed);dim(x,z+.8,2.3,1.5);dim(x,z,1.15,1.1);for(const g of set){g.applyMatrix4(new T.Matrix4().makeScale(BIG,BIG,BIG).setPosition(x,0,z));room.push(g)}
   const lid=new T.Mesh(box(.48,.31,.014,.006),new T.MeshStandardMaterial({color:'#c6c5d1',roughness:.3,metalness:.25})),logo=new T.Mesh(new T.PlaneGeometry(.085,.085),new T.MeshBasicMaterial({map:badge,transparent:true,color:'#8f8ca3',toneMapped:false}))
   lid.scale.setScalar(BIG);lid.position.set(x,.862*BIG,z+.755*BIG);lid.rotation.x=.24;lid.castShadow=lid.receiveShadow=true;logo.position.z=.0085;lid.add(logo);scene.add(lid)
   const ring=new T.Mesh(new T.RingGeometry(.72,.86,48),new T.MeshBasicMaterial({transparent:true,opacity:.9}));ring.rotation.x=-Math.PI/2;ring.position.set(x,.045,z);ring.renderOrder=3;ring.visible=false;scene.add(ring)
   const hit=new T.Mesh(new T.BoxGeometry(1.75,2,1.9),new T.MeshBasicMaterial({visible:false}));hit.position.set(x,1,z+.3);hit.userData.name=name;scene.add(hit);hits.push(hit)
   const tag=document.createElement('div');tag.className='tag3d';tag.hidden=true;tags.append(tag)
   scene.add(p.group);people.set(name,{...p,lid,logo,ring,tag,state:'idle',spot:new T.Vector3(x,1.64*BIG,z)})
  })
 }
 scene.add(solid(room))
 const contact=new T.Mesh(T.mergeGeometries(spots),new T.MeshBasicMaterial({map:shade(),transparent:true,depthWrite:false,toneMapped:false}));contact.renderOrder=2;scene.add(contact)
 const paper=new T.Mesh(new T.PlaneGeometry(.42,.54),new T.MeshBasicMaterial({color:'#ffffff',side:T.DoubleSide}));paper.visible=false;scene.add(paper)
 const target=new T.Vector3(0,.4,-.9);let size='',hover='',picked='',flight=null,previous='',dirty=true,last=0,zoom=1,frames=0
 // Wide screens fit the height of the room, narrow ones its width.
 const reach=()=>Math.max(33,43/camera.aspect)
 function frame(reset){
  const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return false
  if(size!==w+'x'+h||reset){const keep=size==='changed'&&!reset;size=w+'x'+h;renderer.setSize(w,h);dirty=true;if(keep)return true;camera.aspect=w/h;camera.updateProjectionMatrix()
   const distance=reach();controls.target.copy(target);camera.position.set(0,distance*.62,distance*.785).add(target);zoom=1;dirty=true}
  return true
 }
 function ease(to){
  slow=0;level=to;renderer.setPixelRatio(to>1?.75:1);pause=to>1?700:50
  if(to>1){sun.castShadow=false;scene.environment=null;scene.traverse(o=>{if(o.isHemisphereLight)o.intensity=1.3})}
  size=size&&'changed'
 }
 if(software)ease(2)
 const v=new T.Vector3()
 function place(name){const p=people.get(name);v.copy(p.spot).project(camera);return [(v.x+1)/2*host.clientWidth,(1-v.y)/2*host.clientHeight]}
 function draw(now){
  requestAnimationFrame(draw)
  if(document.hidden||host.offsetParent===null){last=0;return}
  if(now-last<(dirty?32:pause)||!frame())return
  slow=last&&!dirty&&now-last>pause+45?slow+1:Math.max(0,slow-.5);last=now;if(slow>7&&level<2)ease(level+1)
  const moved=controls.update(),t=now/1000;let busy=false
  for(const [name,p] of people){
   if(still)continue
   const phase=p.seed%10,w=p.state==='working'
   if(w||p.state==='you'||flight)busy=true
   p.arms.forEach((a,i)=>a.rotation.x=w?Math.sin(t*13+i*2.4)*.09:p.state==='you'&&i===1?-2.5+Math.sin(t*5)*.16:0)
   p.face.rotation.x=w?.04+Math.sin(t*2)*.05:-.13;p.face.rotation.y=p.state==='idle'?Math.sin(t*.35+phase)*.3:Math.sin(t*.9+phase)*.12
   p.group.position.y=Math.sin(t*1.4+phase)*.006
   p.eye.scale.y=(t+phase*1.7)%(3.4+phase*.21)<.13?.08:1
   if(w)p.ring.scale.setScalar(1+Math.sin(t*4)*.07)
  }
  if(flight){const k=Math.min(1,(now-flight.start)/1500);paper.position.lerpVectors(flight.from,flight.to,k);paper.position.y+=Math.sin(k*Math.PI)*2.2;paper.rotation.set(-.5,k*7,0);if(k===1){paper.visible=false;flight=null}}
  if(still&&!dirty&&!moved)return
  // Shadows are the costly part: redraw them often only while someone moves.
  if(dirty||++frames%(busy?2:15)===0)renderer.shadowMap.needsUpdate=true
  renderer.render(scene,camera);dirty=false
  for(const [name,p] of people)if(!p.tag.hidden){const [x,y]=place(name);p.tag.style.transform='translate(-50%,-100%) translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)'}
 }
 function label(name){
  const p=people.get(name),s=STATES[p.state],show=!!s||name===hover||name===picked;p.tag.hidden=!show;if(!show)return
  p.tag.className='tag3d '+p.state+(name===picked?' picked':'');p.tag.textContent=(s?s.icon+' ':'')+name;dirty=true
 }
 const ray=new T.Raycaster(),at=new T.Vector2();let down=null
 function under(e){const r=renderer.domElement.getBoundingClientRect();at.set((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2);ray.setFromCamera(at,camera);return ray.intersectObjects(hits)[0]?.object.userData.name||''}
 renderer.domElement.addEventListener('pointermove',e=>{if(e.buttons||e.pointerType==='touch')return;const n=under(e);if(n===hover)return;const old=hover;hover=n;if(old)label(old);if(n)label(n);renderer.domElement.style.cursor=n?'pointer':'grab'})
 renderer.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY])
 renderer.domElement.addEventListener('pointerup',e=>{if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<6){const n=under(e);if(n)onPick(n)}down=null})
 requestAnimationFrame(draw)
 return {
  people:[...people.keys()],
  info:()=>({triangles:renderer.info.render.triangles,calls:renderer.info.render.calls,level}),
  place,
  pick(name){const old=picked;picked=name;if(old)label(old);if(name)label(name)},
  zoom(step){if(!step)return frame(true);zoom=Math.min(3.2,Math.max(.8,zoom*step));const p=people.get(picked),d=camera.position.clone().sub(controls.target).normalize();if(p&&step>1)controls.target.lerp(p.spot,.5);camera.position.copy(controls.target).addScaledVector(d,reach()/zoom);dirty=true},
  update(states){
   let working=''
   for(const [name,p] of people){
    const state=states[name]||'idle';if(state==='working')working=name
    if(p.state===state)continue
    p.state=state;const s=STATES[state]
    p.ring.visible=!!s;if(s)p.ring.material.color.set(s.color);p.ring.scale.setScalar(1)
    p.logo.material.color.set(state==='working'?'#b49bff':'#8f8ca3')
    label(name)
   }
   if(working&&previous&&working!==previous&&!still){flight={start:performance.now(),from:people.get(previous).spot,to:people.get(working).spot};paper.visible=true}
   if(working||!Object.values(states).includes('next'))previous=working
   const at=working&&people.get(working).lid.position;glow.intensity=at?.9:0;if(at)glow.position.set(at.x,at.y+.16,at.z-.3)
   dirty=true
  }
 }
}
