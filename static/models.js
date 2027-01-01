// Employees and furniture, sculpted in code from Three.js geometry. Nothing is downloaded.
import * as T from './vendor/three.min.js'

const SKIN=['#f2c9a5','#e6b48c','#d49e76','#f6d6ba','#c98d64'],HAIR=['#191416','#2b1d1a','#3e2820','#14151c','#573722'],TROUSERS=['#33354a','#4a4655','#2b3a4d','#5a4a42']
const mix=(a,b,t)=>a+(b-a)*t,smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)}

// One material for everything: each vertex carries its colour, and its roughness in the alpha channel.
export const surface=new T.MeshStandardMaterial({vertexColors:true,metalness:0})
surface.onBeforeCompile=s=>{
 s.fragmentShader=s.fragmentShader
  .replace('#include <roughnessmap_fragment>','float roughnessFactor=vColor.a;diffuseColor.a=1.;')
  // A soft light edge, as light catches on cloth and hair.
  .replace('#include <opaque_fragment>','outgoingLight+=diffuseColor.rgb*pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.)*.35*roughnessFactor;\n#include <opaque_fragment>')
}
const colour=new T.Color(),base=new T.Color()
export function add(list,geometry,tone,{at=[0,0,0],turn=[0,0,0],size=[1,1,1],rough=.7,tint}={}){
 const g=geometry.clone(),p=g.attributes.position,n=p.count,a=new Float32Array(n*4)
 if(!g.index)g.setIndex([...Array(n).keys()])
 base.set(tone)
 for(let i=0;i<n;i++){
  colour.copy(base);let r=rough
  if(tint)r=tint(colour,p.getX(i),p.getY(i),p.getZ(i))??r
  a[i*4]=colour.r;a[i*4+1]=colour.g;a[i*4+2]=colour.b;a[i*4+3]=r
 }
 g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(...at),new T.Quaternion().setFromEuler(new T.Euler(...turn)),new T.Vector3(...size)))
 for(const k of Object.keys(g.attributes))if(k!=='position'&&k!=='normal')g.deleteAttribute(k)
 g.setAttribute('color',new T.BufferAttribute(a,4));list.push(g)
}
export function solid(list){const m=new T.Mesh(T.mergeGeometries(list),surface);m.castShadow=m.receiveShadow=true;return m}
const ball=new T.SphereGeometry(1,18,12),bead=new T.SphereGeometry(1,10,7),dot=new T.SphereGeometry(1,6,4)
export const box=(w,h,d,r=.02,s=1)=>new T.RoundedBoxGeometry(w,h,d,s,Math.min(r,w/2.01,h/2.01,d/2.01))
export const tube=(top,bottom,h,s=24)=>new T.CylinderGeometry(top,bottom,h,s)
const lathe=(points,s=40,rows=30)=>new T.LatheGeometry(new T.SplineCurve(points.map(p=>new T.Vector2(...p))).getPoints(rows),s)
// A sphere whose every direction is moved by a function, with smooth normals.
function sculpt(move,w=34,h=24){
 const g=new T.SphereGeometry(1,w,h),p=g.attributes.position
 for(let i=0;i<p.count;i++)p.setXYZ(i,...move(p.getX(i),p.getY(i),p.getZ(i)))
 g.deleteAttribute('uv');g.deleteAttribute('normal');const m=T.mergeVertices(g,1e-5);m.computeVertexNormals();return m
}
const cushion=(()=>{const f=v=>Math.sign(v)*Math.pow(Math.abs(v),.45);return sculpt((x,y,z)=>[f(x)*.5,f(y)*.5,f(z)*.5],24,16)})()
function limb(list,a,b,ra,rb,tone,rough=.9){
 const A=new T.Vector3(...a),B=new T.Vector3(...b),d=B.clone().sub(A),turn=new T.Euler().setFromQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),d.clone().normalize()))
 const thin=Math.max(ra,rb)<.03,joint=thin?dot:bead
 add(list,new T.CylinderGeometry(rb,ra,d.length(),thin?6:12,1,true),tone,{at:A.clone().lerp(B,.5).toArray(),turn:[turn.x,turn.y,turn.z],rough})
 add(list,joint,tone,{at:a,size:[ra,ra,ra],rough});add(list,joint,tone,{at:b,size:[rb,rb,rb],rough})
}

// ---------- head and hair share one skull shape, so the hairline always fits
const skull=(x,y,z,k=1)=>{const low=Math.max(0,-y);return [x*.17*(1-.2*low*low)*k,y*.198*k,(z*(z<0?.182:.17)+.014*low*(z>0?1:0))*k]}
const headShape=sculpt((x,y,z)=>skull(x,y,z))
const HAIRCUTS=[
 {front:.5,side:.05,back:-.5,volume:(a,y,x,z)=>.11+.1*Math.max(0,y)*Math.max(0,z+.3)+.012*Math.sin(a*20+y*9)},
 {front:.55,side:.12,back:-.45,volume:(a,y)=>.07+.012*Math.sin(a*26)},
 {front:.48,side:-.72,back:-.98,volume:(a,y)=>.13+.24*Math.max(0,-y)+.01*Math.sin(a*24)},
 {front:.45,side:.0,back:-.5,volume:(a,y,x,z)=>.23+.055*(Math.sin(x*13+1)*Math.sin(y*12)+Math.sin(z*13)*Math.sin(x*9+y*7))},
 {front:.52,side:.02,back:-.6,volume:(a,y)=>.085+.011*Math.sin(a*24)},
 {front:.4,side:.0,back:-.5,lean:.24,volume:(a,y,x)=>.12+.08*Math.max(0,y)+.05*x+.012*Math.sin(x*26+y*5)}]
function hairShape(c){
 return sculpt((x,y,z)=>{
  const a=Math.atan2(x,z),s=Math.abs(a),line=mix(mix(c.front+(c.lean||.05)*Math.sin(a*1.6),c.side,smooth(.62,1.15,s)),c.back,smooth(1.6,2.3,s))
  return skull(x,y,z,mix(.9,1+c.volume(a,y,x,z),smooth(-.05,.09,y-line)))
 },50,30)
}
const cuts=HAIRCUTS.map(hairShape),bun=sculpt((x,y,z)=>{const k=1+.05*Math.sin(Math.atan2(x,z)*9+y*5);return [x*.18*k,y*.17,z*.18*k]},26,12)
function head(list,skin,hair,style,seed){
 const warm=new T.Color('#e8786c'),O=.18
 add(list,headShape,skin,{at:[0,O,0],rough:.52,tint:(c,x,y,z)=>{if(z<0)return;const d=Math.min(Math.hypot(x-.098,y+.05,z-.13),Math.hypot(x+.098,y+.05,z-.13));c.lerp(warm,.42*Math.exp(-d*d/.0016))}})
 add(list,cuts[style],hair,{at:[0,O,0],rough:.42,tint:(c,x,y)=>{c.offsetHSL(0,0,.03*Math.max(0,y/.2))}})
 for(const s of [-1,1]){
  add(list,bead,skin,{at:[s*.168,.172,-.008],size:[.02,.04,.028],turn:[0,s*.35,0],rough:.55});add(list,bead,warm.clone().lerp(new T.Color(skin),.6),{at:[s*.179,.172,-.001],size:[.01,.023,.015],rough:.6})
  add(list,new T.CapsuleGeometry(.0068,.036,2,6),hair,{at:[s*.066,.266,.147],turn:[.25,s*.35,Math.PI/2+s*-.16],rough:.8})
 }
 add(list,bead,skin,{at:[0,.158,.172],size:[.019,.02,.02],rough:.48,tint:c=>{c.lerp(warm,.16)}})
 add(list,bead,skin,{at:[0,.183,.163],size:[.012,.03,.013],rough:.5})
 // A smile with a lower lip.
 add(list,new T.TorusGeometry(.038,.0055,5,12,Math.PI*.8),'#8e3a34',{at:[0,.137,.16],turn:[.12,0,Math.PI*1.1],rough:.5})
 add(list,bead,warm.clone().lerp(new T.Color(skin),.45),{at:[0,.092,.166],size:[.02,.006,.007],rough:.4})
 if(style===1){add(list,bun,hair,{at:[0,.43,-.07],size:[.48,.42,.48],rough:.42});add(list,new T.TorusGeometry(.045,.012,6,14),'#e0789b',{at:[0,.375,-.055],turn:[Math.PI/2-.3,0,0]})}
 if(style===4){let y=.3,z=-.2;for(let i=0;i<7;i++){const r=.058-Math.abs(i-2)*.007;add(list,bead,hair,{at:[.03+i*.018,y,z],size:[r,r*1.25,r],rough:.42});y-=.058;z+=i<2?-.012:.014}add(list,new T.TorusGeometry(.042,.012,6,14),'#f4b860',{at:[.03,.31,-.185],turn:[.5,0,0]})}
 const extra=seed%4
 if(extra===0){for(const s of [-1,1]){add(list,new T.TorusGeometry(.043,.0052,6,24),'#2a2433',{at:[s*.064,.2,.182],turn:[0,s*.12,0],size:[1,.9,1],rough:.25});limb(list,[s*.107,.21,.172],[s*.172,.2,.0],.0045,.0045,'#2a2433',.25)}add(list,new T.TorusGeometry(.02,.0048,8,14,Math.PI),'#2a2433',{at:[0,.2,.187],rough:.25})}
 if(extra===1){add(list,new T.TorusGeometry(.212,.014,8,26,Math.PI),'#3b3947',{at:[0,.19,-.01],rough:.35});for(const s of [-1,1]){add(list,tube(.052,.052,.035),'#3b3947',{at:[s*.2,.175,0],turn:[0,0,Math.PI/2],rough:.35});add(list,new T.TorusGeometry(.038,.016,10,24),'#6b6780',{at:[s*.182,.175,0],turn:[0,Math.PI/2,0]})}limb(list,[.2,.15,.03],[.11,.095,.17],.005,.005,'#3b3947',.4);add(list,bead,'#26242f',{at:[.1,.092,.178],size:[.014,.011,.011]})}
}
function eyes(list,hair){
 for(const s of [-1,1]){
  const x=s*.063
  add(list,ball,'#fdfbff',{at:[x,0,.146],size:[.033,.034,.021],turn:[0,s*.3,0],rough:.18})
  add(list,bead,'#4b2c1e',{at:[x*.97,-.001,.1585],size:[.021,.024,.0115],turn:[0,s*.25,0],rough:.12})
  add(list,bead,'#0d0a0e',{at:[x*.96,-.001,.1645],size:[.0125,.015,.0075],rough:.08})
  add(list,dot,'#ffffff',{at:[x*.96+.0075,.0095,.171],size:[.0052,.0058,.003],rough:.05})
  add(list,new T.TorusGeometry(.033,.0048,4,12,Math.PI*.86),'#1c1315',{at:[x,.001,.1615],turn:[-.12,s*.3,.22-s*.14],size:[1,1.02,1],rough:.6})
 }
}

// ---------- body
const OUTLINE=[[.001,.47],[.15,.47],[.178,.53],[.176,.64],[.178,.76],[.192,.88],[.193,.96],[.165,1.03],[.105,1.075],[.07,1.09]],torso=lathe(OUTLINE,36,20)
const outline=new T.SplineCurve(OUTLINE.map(p=>new T.Vector2(...p))).getPoints(200)
// A piece of cloth lying on the chest, between two edges given as functions of height.
function patch(low,high,left,right,lift){
 const g=new T.PlaneGeometry(1,1,6,18),p=g.attributes.position
 for(let i=0;i<p.count;i++){const y=mix(low,high,p.getY(i)+.5),x=mix(left(y),right(y),p.getX(i)+.5),r=(outline.find(q=>q.y>=y)||outline[200]).x;p.setXYZ(i,x,y,.8*Math.sqrt(Math.max(0,r*r-(x/1.13)**2))+lift)}
 g.computeVertexNormals();return g
}
const open=y=>.004+Math.max(0,y-.7)*.2,shirt=patch(.7,1.07,y=>-open(y),open,.004),lapel=[-1,1].map(s=>{const inner=y=>s*open(y)*.96,outer=y=>s*(open(y)+.05*smooth(.7,.92,y)*(1-.45*smooth(1,1.07,y)));return s<0?patch(.7,1.07,outer,inner,.011):patch(.7,1.07,inner,outer,.011)})
export function person(name,index,color){
 let seed=[...name].reduce((n,c)=>n*31+c.codePointAt(0)>>>0,7)
 const skin=SKIN[seed%5],hair=HAIR[(seed>>>3)%5],outfit=(index+(seed>>>5))%4,body=[],face=[],look=[]
 const cloth='#'+new T.Color(color).offsetHSL(0,outfit===1?-.12:0,[0,-.13,.05,.17][outfit]).getHexString(),dark='#'+new T.Color(cloth).offsetHSL(0,0,-.09).getHexString(),legs=TROUSERS[(seed>>>7)%4]
 const white='#f7f4f2'
 add(body,torso,cloth,{size:[1.13,1,.8],rough:.95})
 for(const s of [-1,1])add(body,bead,cloth,{at:[s*.192,.985,0],size:[.082,.078,.082],rough:.95})
 add(body,tube(.056,.066,.15),skin,{at:[0,1.115,0],rough:.55})
 if(outfit===0){add(body,new T.TorusGeometry(.078,.019,8,24),dark,{at:[0,1.085,0],turn:[Math.PI/2,0,0],size:[1,.9,1],rough:1});add(body,new T.TorusGeometry(.172,.02,6,28),dark,{at:[0,.5,0],turn:[Math.PI/2,0,0],size:[1.14,.82,1],rough:1});add(body,box(.05,.018,.01,.004),white,{at:[.085,.93,.145],turn:[-.15,.4,0]})}
 if(outfit===1){add(body,shirt,white,{rough:.9});for(const l of lapel)add(body,l,dark,{rough:.9});for(const s of [-1,1]){add(body,box(.05,.065,.02,.008),white,{at:[s*.042,1.075,.064],turn:[-.5,s*.5,s*.5]})}add(body,bead,'#2a2433',{at:[0,.68,.144],size:[.011,.011,.006],rough:.3});}
 if(outfit===2){add(body,new T.TorusGeometry(.1,.045,10,26),dark,{at:[0,1.06,-.035],turn:[Math.PI/2+.35,0,0],size:[1.1,.95,1],rough:1});for(const s of [-1,1]){limb(body,[s*.035,1.03,.108],[s*.04,.88,.158],.0055,.0055,white,.7);add(body,dot,'#c9c7d6',{at:[s*.04,.872,.16],size:[.008,.013,.008],rough:.3})}add(body,box(.2,.1,.03,.014),dark,{at:[0,.66,.128],rough:1})}
 if(outfit===3){for(const s of [-1,1])add(body,box(.068,.05,.018,.007),cloth,{at:[s*.046,1.072,.066],turn:[-.55,s*.5,s*.42],rough:.9});add(body,box(.026,.36,.01,.004),cloth,{at:[0,.84,.15],turn:[-.03,0,0],rough:.9});for(let i=0;i<4;i++)add(body,dot,white,{at:[0,.97-i*.085,.156-(i===0?.012:0)],size:[.0075,.0075,.004],rough:.3});add(body,box(.006,.06,.006,.002),'#e9e6f0',{at:[-.09,.9,.14]})}
 for(const s of [-1,1]){limb(body,[s*.09,.5,.03],[s*.11,.5,.4],.088,.07,legs);limb(body,[s*.11,.49,.41],[s*.11,.13,.44],.066,.05,legs);add(body,bead,'#f4f2f6',{at:[s*.11,.065,.5],size:[.055,.05,.11],rough:.5});add(body,box(.105,.03,.22,.014),'#ffffff',{at:[s*.11,.022,.5],rough:.6})}
 head(face,skin,hair,index%6,seed);eyes(look,hair)
 const group=new T.Group(),top=solid(face),eye=solid(look);top.position.y=1.15;eye.position.y=.2;eye.castShadow=false;top.add(eye)
 const arms=[-1,1].map(s=>{
  const a=[],elbow=[s*.055,-.215,.07],wrist=[-s*.05,-.235,.33]
  limb(a,[0,0,0],elbow,.074,.056,cloth,.95);limb(a,elbow,wrist.map((v,i)=>mix(elbow[i],v,.86)),.056,.043,cloth,.95)
  add(a,new T.TorusGeometry(.036,.0115,6,16),outfit===1?white:dark,{at:wrist.map((v,i)=>mix(elbow[i],v,.87)),turn:[0,-s*.38,0],rough:1})
  limb(a,wrist.map((v,i)=>mix(elbow[i],v,.8)),wrist,.029,.026,skin,.55)
  const [x,y,z]=wrist;add(a,bead,skin,{at:[x-s*.008,y,z+.035],size:[.036,.019,.043],turn:[.15,-s*.2,0],rough:.55})
  for(let f=0;f<4;f++){const fx=x-s*.008+(f-1.5)*.0175;limb(a,[fx,y-.002,z+.066],[fx-s*.004,y-.02,z+.108-Math.abs(f-1.4)*.007],.0098,.0082,skin,.55)}
  limb(a,[x-s*.036,y-.004,z+.025],[x-s*.053,y-.018,z+.062],.0105,.0088,skin,.55)
  if(s>0&&seed%3===0)add(a,new T.TorusGeometry(.033,.009,5,14),'#2a2433',{at:wrist,turn:[0,-.38,0],rough:.3})
  const m=solid(a);m.position.set(s*.212,.985,.005);group.add(m);return m})
 group.add(solid(body),top)
 return {group,face:top,eye,arms,seed}
}

// ---------- furniture
const WOOD='#e5c39b',METAL='#b9b7c6'
export function desk(list,color,seed){
 const z=.62,side=seed%2?1:-1
 add(list,box(1.36,.045,.68,.018),WOOD,{at:[0,.672,z],rough:.42});add(list,box(1.34,.012,.66,.005),'#c39a70',{at:[0,.645,z],rough:.6})
 add(list,box(1.2,.34,.022,.008),'#fbfafc',{at:[0,.455,z+.27],rough:.5})
 for(const s of [-1,1]){limb(list,[s*.6,.64,z-.26],[s*.64,.02,z-.29],.019,.014,METAL,.25);limb(list,[s*.6,.64,z+.26],[s*.64,.02,z+.3],.019,.014,METAL,.25)}
 add(list,box(.3,.4,.5,.02),'#fbfafc',{at:[-side*.44,.42,z-.02],rough:.45});for(let i=0;i<3;i++)add(list,box(.12,.012,.014,.005),METAL,{at:[-side*.44,.55-i*.12,z-.275],rough:.25})
 // Laptop base with keyboard; the lid is its own object so that it can glow.
 add(list,box(.48,.016,.32,.007),'#c6c5d1',{at:[0,.703,z-.06],rough:.3});add(list,box(.41,.006,.14,.003),'#33313f',{at:[0,.711,z-.0],rough:.6});for(let r=0;r<4;r++)add(list,new T.BoxGeometry(.38,.006,.022),'#4b4859',{at:[0,.715,z-.05+r*.032],rough:.6});add(list,box(.14,.003,.075,.001),'#b5b3c2',{at:[0,.712,z-.15],rough:.25})
 const mug=[side*.43,.695,z-.1];add(list,lathe([[.001,0],[.036,.001],[.043,.012],[.044,.09],[.041,.092],[.038,.085],[.037,.078]],18,9),color,{at:mug,rough:.22});add(list,tube(.037,.037,.003),'#4a2b1c',{at:[mug[0],mug[1]+.076,mug[2]],rough:.15});add(list,new T.TorusGeometry(.026,.007,5,12),color,{at:[mug[0]+side*.05,mug[1]+.047,mug[2]],size:[.9,1,1],rough:.22})
 const x=-side*.46
 if(seed%3===0){add(list,lathe([[.001,0],[.045,0],[.06,.05],[.065,.09],[.056,.092],[.05,.08]],16,8),'#fdfcfa',{at:[x,.695,z+.08],rough:.35});add(list,tube(.054,.054,.01),'#5b4030',{at:[x,.775,z+.08],rough:1});leaves(list,x,.77,z+.08,.28,11,seed)}
 else if(seed%3===1){['#f0a94e','#7aa7e0','#e5857a'].forEach((c,i)=>{const t=(i-1)*.14+side*.2,y=.712+i*.036;add(list,box(.2,.03,.27,.005),c,{at:[x,y,z+.05],turn:[0,t,0],rough:.6});add(list,box(.19,.022,.262,.002),'#fbf6ec',{at:[x+.007,y,z+.053],turn:[0,t,0],rough:.95})})}
 else{add(list,tube(.07,.075,.016),'#45425a',{at:[x,.703,z+.12],rough:.35});limb(list,[x,.71,z+.12],[x+side*.02,.93,z+.2],.008,.008,'#45425a',.3);limb(list,[x+side*.02,.93,z+.2],[x+side*.07,1.04,z+.06],.008,.008,'#45425a',.3);add(list,tube(.022,.062,.085),color,{at:[x+side*.075,1.02,z+.03],turn:[-.5,0,-side*.3],rough:.3});add(list,box(.13,.012,.17,.004),'#fbf6ec',{at:[x+side*.05,.702,z-.1],turn:[0,side*.3,0]})}
 // Office chair
 add(list,cushion,color,{at:[0,.875,-.255],size:[.52,.56,.11],turn:[-.08,0,0],rough:.95});add(list,cushion,color,{at:[0,.415,.01],size:[.54,.13,.52],rough:.95})
 limb(list,[0,.4,-.2],[0,.72,-.305],.022,.022,'#55526a',.3);limb(list,[0,.36,0],[0,.11,0],.026,.034,METAL,.2)
 for(let i=0;i<5;i++){const a=i*Math.PI*.4+.3,c=Math.cos(a)*.3,d=Math.sin(a)*.3;limb(list,[0,.1,0],[c,.07,d],.028,.017,'#55526a',.3);add(list,tube(.032,.032,.035,16),'#2f2d3b',{at:[c,.033,d],turn:[Math.PI/2,a,0],rough:.4})}
 for(const s of [-1,1]){limb(list,[s*.29,.43,-.08],[s*.3,.62,-.08],.014,.014,'#55526a',.3);add(list,box(.06,.03,.24,.014),'#3d3a4d',{at:[s*.3,.635,-.04],rough:.7})}
}
function leaves(list,x,y,z,size,count,seed=1){
 const leaf=sculpt((a,b,c)=>{const t=(b+1)/2;return [a*.2*Math.sin(Math.PI*Math.min(1,t*.92+.06)),t,c*.035+.32*t*t]},8,7)
 for(let i=0;i<count;i++){
  const a=i*2.4+seed,tilt=.12+.75*(i/count),s=size*(1-.35*(i/count))
  const g=leaf.clone();g.applyMatrix4(new T.Matrix4().makeRotationX(tilt))
  add(list,g,['#3f8f5f','#57a873','#2f7a52','#6db981'][i%4],{at:[x,y,z],turn:[0,a,0],size:[s,s,s],rough:.45,tint:(c,_,h)=>{c.offsetHSL(0,0,-.05+.09*h)}})
 }
}
export function plant(list,x,z,s=1){
 add(list,lathe([[.001,0],[.17,0],[.2,.06],[.245,.38],[.25,.44],[.225,.445],[.215,.4]],24,10),'#fbf8f5',{at:[x,.06*s,z],size:[s,s,s],rough:.4})
 for(let i=0;i<3;i++){const a=i*2.1;limb(list,[x+Math.cos(a)*.13*s,.09*s,z+Math.sin(a)*.13*s],[x+Math.cos(a)*.17*s,0,z+Math.sin(a)*.17*s],.018*s,.012*s,WOOD,.5)}
 add(list,tube(.215*s,.215*s,.02),'#573d2e',{at:[x,.46*s,z],rough:1});leaves(list,x,.45*s,z,1.15*s,17,x)
}
export function sofa(list,x,z,turn){
 const m=[],tone='#b3a4e6',deep='#9d8cd8',put=(w,h,d,a,b,c,t=tone,r=[0,0,0])=>add(m,cushion,t,{at:[a,b,c],size:[w,h,d],turn:r,rough:1})
 put(2.2,.3,.86,0,.27,0,deep);for(const s of [-1,1]){put(1,.22,.72,s*.47,.46,.06);put(1,.5,.24,s*.47,.72,-.27,tone,[-.16,0,0]);put(.24,.52,.9,s*1.05,.45,0,deep);for(const d of [-.32,.32])limb(m,[s*.95,.16,d],[s*1,0,d*1.06],.026,.016,'#a67c52',.4)}
 put(.36,.34,.14,.66,.72,-.06,'#f4c77b',[-.3,-.35,.15]);put(.34,.32,.14,-.7,.71,-.06,'#fbf6ff',[-.3,.4,-.12])
 const g=T.mergeGeometries(m);g.applyMatrix4(new T.Matrix4().makeRotationY(turn).setPosition(x,0,z));list.push(g)
}
export function table(list,x,z){
 add(list,tube(.7,.68,.045,56),WOOD,{at:[x,.42,z],rough:.35});for(let i=0;i<3;i++){const a=i*2.094+.5;limb(list,[x+Math.cos(a)*.35,.4,z+Math.sin(a)*.35],[x+Math.cos(a)*.52,0,z+Math.sin(a)*.52],.026,.017,'#b98d61',.45)}
 add(list,box(.3,.02,.4,.004),'#7aa7e0',{at:[x-.2,.453,z+.1],turn:[0,.4,0],rough:.35});add(list,box(.28,.02,.38,.004),'#f4b8a8',{at:[x-.18,.473,z+.08],turn:[0,.1,0],rough:.35})
 add(list,lathe([[.001,0],[.06,0],[.075,.06],[.045,.14],[.05,.17]],16,8),'#fbf8f5',{at:[x+.25,.443,z-.12],rough:.3});leaves(list,x+.25,.58,z-.12,.3,8,x)
}
