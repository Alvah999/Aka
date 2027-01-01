// The 3D office. Everyone is built from simple shapes here; no downloads and no network calls.
import * as T from './vendor/three.min.js'

// Three columns, mirrored left and right. Management sits in the middle at the front.
const ZONES=[
 {name:'Стратеги',x:-9,z:-7.5,color:'#5b7fd6',rug:'#e3eafb',people:['Тэнүүн','Билгүүн','Төгөлдөр','Ухаан','Оюун','Хүсэл','Мэргэн']},
 {name:'Дизайн',x:0,z:-7.5,color:'#8a63e0',rug:'#ece5fd',people:['Сондор','Нандин','Мишээл','Уран','Эгшиг','Марал']},
 {name:'Контент',x:9,z:-7.5,color:'#e0789b',rug:'#fde8ef',people:['Уянга','Хулан','Эрмүүн','Энхжин','Алтан']},
 {name:'Технологи',x:-9,z:.7,color:'#3a9d94',rug:'#def3f0',people:['Солонго','Тулга','Тэнгис','Бат']},
 {name:'Бизнес',x:0,z:.7,color:'#c98a2e',rug:'#fbf0dc',people:['Золбоо','Арвижих','Түшиг','Анударь','Шударга']},
 {name:'Видео ба 3D',x:9,z:.7,color:'#dd6b4d',rug:'#fde7e0',people:['Анир','Огторгуй','Саруул','Дөлгөөн']},
 {name:'Удирдлага',x:0,z:6.2,color:'#6444d8',rug:'#e6dffb',people:['Тэмүүлэн','Сүлд']}]
const SKIN=['#f3cfae','#e9bd97','#dba980','#f6d8bd'],HAIR=['#1f1a1c','#2d2221','#3d2b25','#17181f','#4a342a']
const STATES={working:{icon:'●',color:'#6444d8'},you:{icon:'!',color:'#e08a00'},done:{icon:'✓',color:'#1d8a5b'},warn:{icon:'⚠',color:'#b4552a'},next:{icon:'…',color:'#8a87a0'}}
const BIG=1.28 // Employees and desks are drawn larger than the room scale so faces stay readable.
const still=matchMedia('(prefers-reduced-motion: reduce)').matches

function part(list,geometry,color,x=0,y=0,z=0,rx=0,ry=0,rz=0,sx=1,sy=1,sz=1){
 const g=geometry.index?geometry.toNonIndexed():geometry.clone()
 g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(x,y,z),new T.Quaternion().setFromEuler(new T.Euler(rx,ry,rz)),new T.Vector3(sx,sy,sz)))
 const c=new T.Color(color),n=g.attributes.position.count,a=new Float32Array(n*3)
 for(let i=0;i<n;i++)c.toArray(a,i*3)
 g.setAttribute('color',new T.Float32BufferAttribute(a,3));g.deleteAttribute('uv');list.push(g)
}
const paint=new T.MeshLambertMaterial({vertexColors:true})
function solid(list,cast=true){const m=new T.Mesh(T.mergeGeometries(list),paint);m.castShadow=cast;m.receiveShadow=true;return m}
const ball=new T.SphereGeometry(1,20,14),box=(w,h,d,r=.03)=>new T.RoundedBoxGeometry(w,h,d,2,r),tube=(a,b,h)=>new T.CylinderGeometry(a,b,h,16)

function person(name,index,color){
 const seed=[...name].reduce((n,c)=>n*31+c.codePointAt(0)>>>0,7),skin=SKIN[seed%4],hair=HAIR[(seed>>>3)%5],style=index%5
 const group=new T.Group(),body=[],head=[]
 const shirt='#'+new T.Color(color).offsetHSL(0,0,((seed>>>6)%3-1)*.07).getHexString()
 part(body,new T.CapsuleGeometry(.2,.3,6,16),shirt,0,.8,0,0,0,0,1.12,1,.82)
 part(body,tube(.07,.08,.12),skin,0,1.12,0)
 part(body,new T.TorusGeometry(.095,.025,8,20),'#ffffff',0,1.08,0,Math.PI/2)
 for(const side of [-1,1]){part(body,new T.CapsuleGeometry(.085,.34,4,10),'#3c3b52',side*.11,.52,.2,Math.PI/2);part(body,new T.CapsuleGeometry(.07,.34,4,10),'#3c3b52',side*.11,.27,.42);part(body,box(.13,.08,.24),'#f4f3f8',side*.11,.05,.48)}
 part(head,ball,skin,0,.18,0,0,0,0,.175,.195,.175)
 for(const side of [-1,1]){part(head,ball,'#26233d',side*.062,.19,.158,0,0,0,.02,.026,.014);part(head,ball,skin,side*.173,.17,0,0,0,0,.03,.045,.03);part(head,ball,'#ef9f92',side*.1,.125,.137,0,0,0,.028,.018,.012)}
 part(head,new T.TorusGeometry(.038,.008,6,12,Math.PI),'#a8503f',0,.125,.163,0,0,Math.PI)
 part(head,new T.SphereGeometry(1,20,12,0,Math.PI*2,0,Math.PI*.5),hair,0,.225,-.018,-.28,0,0,.192,.185,.192)
 if(style===1)part(head,ball,hair,0,.45,-.04,0,0,0,.08,.08,.08)
 if(style===2)part(head,new T.CapsuleGeometry(.15,.16,6,14),hair,0,.08,-.085,0,0,0,1.15,1,.6)
 if(style===3)for(let i=0;i<9;i++)part(head,ball,hair,Math.cos(i*.7)*.13,.33+(i%3)*.03,Math.sin(i*.7)*.12-.03,0,0,0,.065,.065,.065)
 if(style===4)part(head,new T.CapsuleGeometry(.045,.22,4,10),hair,0,.1,-.215,.25)
 if((seed>>>4)%3===0){for(const side of [-1,1])part(head,new T.TorusGeometry(.046,.008,6,18),'#26233d',side*.065,.19,.168);part(head,box(.04,.01,.01,.003),'#26233d',0,.195,.172)}
 else if((seed>>>4)%3===1){part(head,new T.TorusGeometry(.2,.016,8,20,Math.PI),'#4b4862',0,.2,0);for(const side of [-1,1])part(head,tube(.05,.05,.04),'#4b4862',side*.195,.18,0,0,0,Math.PI/2)}
 const torso=solid(body),face=solid(head);face.position.y=1.14
 const arms=[-1,1].map(side=>{const a=[];part(a,new T.CapsuleGeometry(.06,.2,4,10),shirt,0,-.13,.02,-.15);part(a,new T.CapsuleGeometry(.05,.2,4,10),skin,-side*.04,-.27,.16,1.35);part(a,ball,skin,-side*.05,-.25,.32,0,0,0,.055,.045,.06);const m=solid(a);m.position.set(side*.27,1.0,0);group.add(m);return m})
 group.add(torso,face)
 return {group,face,arms,seed}
}
function desk(list,x,z,color,seed){
 const wood='#f3e6d6'
 part(list,box(1.34,.06,.66),wood,x,.66,z+.62)
 part(list,box(1.26,.36,.04),'#ffffff',x,.44,z+.92)
 for(const s of [-1,1])part(list,box(.05,.64,.58,.02),'#d9d6e4',x+s*.62,.32,z+.62)
 part(list,box(.5,.02,.32,.01),'#c9c7d6',x,.7,z+.56)
 part(list,box(.52,.5,.08,.04),color,x,.86,z-.27);part(list,box(.5,.08,.46,.04),color,x,.42,z);part(list,tube(.03,.03,.34),'#8a87a0',x,.22,z);part(list,tube(.24,.27,.04),'#8a87a0',x,.04,z)
 const side=seed%2?1:-1
 part(list,tube(.045,.04,.1),color,x+side*.46,.74,z+.5)
 if(seed%3===0){part(list,tube(.06,.045,.1),'#ffffff',x-side*.48,.74,z+.66);part(list,ball,'#5fae7c',x-side*.48,.86,z+.66,0,0,0,.09,.11,.09)}
 else part(list,box(.2,.05,.27,.01),['#f4b860','#8fb8ea','#ef9f92'][seed%3],x-side*.45,.715,z+.66,0,.2*side)
}
function plant(list,x,z,s=1){part(list,tube(.26*s,.2*s,.46*s),'#ffffff',x,.23*s,z);for(let i=0;i<7;i++){const a=i*.9;part(list,ball,i%2?'#4f9d6e':'#6bb587',x+Math.cos(a)*.2*s,(.75+(i%3)*.2)*s,z+Math.sin(a)*.2*s,0,a,.3,.17*s,.3*s,.17*s)}}
function sofa(list,x,z,turn){const m=[];part(m,box(2.2,.34,.85,.1),'#cfc6f3',0,.28,0);part(m,box(2.2,.55,.24,.1),'#bdb1ee',0,.6,-.38);for(const s of [-1,1])part(m,box(.22,.5,.85,.1),'#bdb1ee',s*1.05,.42,0);const g=T.mergeGeometries(m);g.applyMatrix4(new T.Matrix4().makeRotationY(turn).setPosition(x,0,z));list.push(g)}
function sign(text,color){
 const c=document.createElement('canvas');c.width=512;c.height=96;const d=c.getContext('2d');d.font='600 46px "Segoe UI",Arial,sans-serif';d.fillStyle=color;d.textAlign='center';d.textBaseline='middle';d.fillText(text,256,50)
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8
 const m=new T.Mesh(new T.PlaneGeometry(4.2,.79),new T.MeshBasicMaterial({map:t,transparent:true,depthWrite:false}));m.rotation.x=-Math.PI/2;return m
}

export function start(host,{onPick}){
 const scene=new T.Scene(),renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'})
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
 host.append(renderer.domElement);renderer.domElement.setAttribute('aria-hidden','true')
 const tags=document.createElement('div');tags.className='tags';host.append(tags)
 const camera=new T.PerspectiveCamera(30,1,.1,120),controls=new T.OrbitControls(camera,renderer.domElement)
 Object.assign(controls,{enableDamping:!still,enablePan:false,minPolarAngle:.5,maxPolarAngle:1.25,minAzimuthAngle:-.9,maxAzimuthAngle:.9,minDistance:9,maxDistance:80,enableZoom:matchMedia('(pointer:coarse)').matches})
 scene.add(new T.HemisphereLight('#ffffff','#cfc8e4',1.55))
 const sun=new T.DirectionalLight('#fff1de',1.75);sun.position.set(-9,18,12);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.radius=4;sun.shadow.bias=-.0006;sun.shadow.normalBias=.03
 Object.assign(sun.shadow.camera,{left:-18,right:18,top:16,bottom:-16,far:50});scene.add(sun)
 const room=[],people=new Map(),hits=[]
 part(room,box(29,.3,21.6,.14),'#eeeaf5',0,-.16,-.2)
 part(room,box(29,3.3,.24,.08),'#f1eef9',0,1.5,-10.9)
 for(const s of [-1,1]){part(room,box(.24,1.1,21.6,.08),'#f1eef9',s*14.4,.4,-.2);plant(room,s*13.5,-9.9,1.2);plant(room,s*13.5,8.9,1.2);plant(room,s*4.5,-9.9);plant(room,s*3.5,6.6)
  sofa(room,s*9,5.2,0);sofa(room,s*9,8.4,Math.PI);part(room,tube(.7,.7,.08),'#f3e6d6',s*9,.42,6.8);part(room,tube(.08,.3,.4),'#d9d6e4',s*9,.2,6.8)}
 for(const x of [-10.5,-7.2,-3.3,0,3.3,7.2,10.5]){part(room,box(2.3,1.7,.1,.04),'#ffffff',x,1.9,-10.77);part(room,box(2.1,1.5,.1,.03),'#cfe4f8',x,1.9,-10.74);part(room,box(.05,1.5,.12,.01),'#ffffff',x,1.9,-10.72)}
 for(const zone of ZONES){
  const big=zone.people.length>2,w=big?7.8:4.6,d=big?5.9:3.4,cols=Math.min(4,zone.people.length>4?Math.ceil(zone.people.length/2):zone.people.length===4?2:zone.people.length)
  part(room,box(w,.03,d,.01),zone.rug,zone.x,.01,zone.z)
  const title=sign(zone.name,zone.color);title.position.set(zone.x,.05,zone.z+d/2-.32);scene.add(title)
  zone.people.forEach((name,i)=>{
   const row=Math.floor(i/cols),inRow=Math.min(cols,zone.people.length-row*cols),x=zone.x+(i%cols-(inRow-1)/2)*(cols>3?1.87:2.3),z=zone.z+(big?-2.2+row*2.35:-.8)
   const p=person(name,people.size,zone.color);p.group.position.set(x,0,z);p.group.scale.setScalar(BIG);const set=[];desk(set,0,0,zone.color,p.seed);for(const g of set){g.applyMatrix4(new T.Matrix4().makeScale(BIG,BIG,BIG).setPosition(x,0,z));room.push(g)}
   const lid=new T.Mesh(box(.5,.3,.025,.012),new T.MeshLambertMaterial({color:'#dddbe7'}));lid.scale.setScalar(BIG);lid.position.set(x,.85*BIG,z+.74*BIG);lid.rotation.x=.25;scene.add(lid)
   const ring=new T.Mesh(new T.RingGeometry(.72,.86,48),new T.MeshBasicMaterial({transparent:true,opacity:.9}));ring.rotation.x=-Math.PI/2;ring.position.set(x,.045,z);ring.visible=false;scene.add(ring)
   const hit=new T.Mesh(new T.BoxGeometry(1.75,2,1.9),new T.MeshBasicMaterial({visible:false}));hit.position.set(x,1,z+.3);hit.userData.name=name;scene.add(hit);hits.push(hit)
   const tag=document.createElement('div');tag.className='tag3d';tag.hidden=true;tags.append(tag)
   scene.add(p.group);people.set(name,{...p,lid,ring,tag,state:'idle',spot:new T.Vector3(x,1.64*BIG,z)})
  })
 }
 const floor=solid(room);scene.add(floor)
 const paper=new T.Mesh(new T.PlaneGeometry(.42,.54),new T.MeshBasicMaterial({color:'#ffffff',side:T.DoubleSide}));paper.visible=false;scene.add(paper)
 const target=new T.Vector3(0,.4,-.9);let size='',hover='',picked='',flight=null,previous='',dirty=true,last=0,zoom=1
 // Wide screens fit the height of the room, narrow ones its width.
 const reach=()=>Math.max(33,43/camera.aspect)
 function frame(reset){
  const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return false
  if(size!==w+'x'+h||reset){size=w+'x'+h;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix()
   const distance=reach();controls.target.copy(target);camera.position.set(0,distance*.62,distance*.785).add(target);zoom=1;dirty=true}
  return true
 }
 const v=new T.Vector3()
 function place(name){const p=people.get(name);v.copy(p.spot).project(camera);return [(v.x+1)/2*host.clientWidth,(1-v.y)/2*host.clientHeight]}
 function draw(now){
  requestAnimationFrame(draw)
  if(document.hidden||host.offsetParent===null||now-last<32||!frame())return
  last=now;const moved=controls.update(),t=now/1000;let busy=false
  for(const [name,p] of people){
   if(still)continue
   const phase=p.seed%10,w=p.state==='working'
   if(w||p.state==='you'||flight)busy=true
   p.arms.forEach((a,i)=>a.rotation.x=w?Math.sin(t*13+i*2.4)*.09:p.state==='you'&&i===1?-2.5+Math.sin(t*5)*.16:0)
   p.face.rotation.x=w?.16+Math.sin(t*2)*.05:0;p.face.rotation.y=p.state==='idle'?Math.sin(t*.35+phase)*.3:Math.sin(t*.9+phase)*.12
   p.group.position.y=Math.sin(t*1.4+phase)*.006
   if(w)p.ring.scale.setScalar(1+Math.sin(t*4)*.07)
  }
  if(flight){const k=Math.min(1,(now-flight.start)/1500);paper.position.lerpVectors(flight.from,flight.to,k);paper.position.y+=Math.sin(k*Math.PI)*2.2;paper.rotation.set(-.5,k*7,0);if(k===1){paper.visible=false;flight=null}}
  if(still&&!dirty&&!moved)return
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
    p.lid.material.color.set(state==='working'?'#8f74f0':'#dddbe7');p.lid.material.emissive.set(state==='working'?'#6444d8':'#000000')
    label(name)
   }
   if(working&&previous&&working!==previous&&!still){flight={start:performance.now(),from:people.get(previous).spot,to:people.get(working).spot};paper.visible=true}
   if(working||!Object.values(states).includes('next'))previous=working
   dirty=true
  }
 }
}
