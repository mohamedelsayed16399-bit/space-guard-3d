#!/usr/bin/env python3
# Visual upgrade patch for space-guard-3d: procedural offline models + environment.
# Idempotent-ish: asserts each anchor exists exactly once before replacing.
import pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
p = ROOT / 'index.html'
t = p.read_text(encoding='utf-8')
orig = t

def rep(old, new, n=1):
    global t
    c = t.count(old)
    assert c == n, f'anchor count {c} != {n}: {old[:90]!r}'
    t = t.replace(old, new)

# ---- 1. local three.js, classic script (no CDN importmap / GLTF) ----
shutil.copy(ROOT.parent / 'zombie-siege-3d' / 'three.min.js', ROOT / 'three.min.js')
rep('<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>\n<script type="module">\nimport * as THREE from \'three\';\nimport {GLTFLoader} from \'three/addons/loaders/GLTFLoader.js\';\nimport {clone as skClone} from \'three/addons/utils/SkeletonUtils.js\';',
    '<script src="./three.min.js"></script>\n<script>')

# ---- 2. renderer / lights: shadows, capped pixel ratio ----
rep("const renderer=new THREE.WebGLRenderer({canvas:$('c'),antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));",
    "const renderer=new THREE.WebGLRenderer({canvas:$('c'),antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;")
rep("const sun=new THREE.DirectionalLight(0xfff0e0,2.6);sun.position.set(10,30,12);scene.add(sun);",
    "const sun=new THREE.DirectionalLight(0xfff0e0,2.6);sun.position.set(14,34,10);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.camera.left=-34;sun.shadow.camera.right=34;sun.shadow.camera.top=34;sun.shadow.camera.bottom=-34;sun.shadow.camera.near=5;sun.shadow.camera.far=90;sun.shadow.bias=-0.0008;scene.add(sun);scene.add(sun.target);")
rep("const QL=[1.75,1.4,1.2,1.0,0.85];", "const QL=[1.5,1.3,1.15,1.0,0.85];")
rep("function applyQ(){const p=QL[qLvl];",
    "function applyQ(){sun.castShadow=qLvl<3;const p=QL[qLvl];")

# ---- 3. stars + nebula (textured, layered) ----
old_stars = """// stars
{const g=new THREE.BufferGeometry(),p=[];for(let i=0;i<900;i++)p.push((Math.random()-.5)*260,-8-Math.random()*30,(Math.random()-.5)*260);g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));scene.add(new THREE.Points(g,new THREE.PointsMaterial({size:.7,color:0xffffff,sizeAttenuation:true})))}
// nebula planes
const nebs=[];for(let i=0;i<5;i++){const m=new THREE.Mesh(new THREE.CircleGeometry(30+Math.random()*30,24),new THREE.MeshBasicMaterial({color:[0x3b1d6e,0x0e3a6e,0x6e1d4a,0x0b5a5a,0x24206e][i],transparent:true,opacity:.28,depthWrite:false}));m.rotation.x=-Math.PI/2;m.position.set((Math.random()-.5)*160,-6-i*.5,(Math.random()-.5)*160);scene.add(m);nebs.push(m)}"""
new_stars = """// stars: three tinted layers with depth
[[750,.55,0xffffff,-14],[280,.95,0xa5f3fc,-24],[110,1.5,0xfde68a,-36]].forEach(L=>{const g=new THREE.BufferGeometry(),p=[];for(let i=0;i<L[0];i++)p.push((Math.random()-.5)*280,L[3]-Math.random()*22,(Math.random()-.5)*280);g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));scene.add(new THREE.Points(g,new THREE.PointsMaterial({size:L[1],color:L[2],sizeAttenuation:true,transparent:true,opacity:.9})))});
// nebula: soft painted blobs (tinted per sector by the frame loop)
const nebTex=cnv(256,256,(x,w,h)=>{x.clearRect(0,0,w,h);const R=RNG(77);for(let i=0;i<46;i++){const gx=w/2+(R()-.5)*150,gy=h/2+(R()-.5)*150,r=22+R()*62,gr=x.createRadialGradient(gx,gy,0,gx,gy,r);gr.addColorStop(0,'rgba(255,255,255,'+(.10+R()*.16)+')');gr.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=gr;x.beginPath();x.arc(gx,gy,r,0,7);x.fill()}});
const nebs=[];for(let i=0;i<6;i++){const m=new THREE.Mesh(new THREE.PlaneGeometry(95+Math.random()*70,95+Math.random()*70),new THREE.MeshBasicMaterial({map:nebTex,color:[0x7c3aed,0x2563eb,0xdb2777,0x0d9488,0x4f46e5,0xb45309][i],transparent:true,opacity:.85,depthWrite:false}));m.rotation.x=-Math.PI/2;m.rotation.z=Math.random()*6.28;m.position.set((Math.random()-.5)*170,-9-i*1.6,(Math.random()-.5)*170);scene.add(m);nebs.push(m)}"""
# cnv/RNG are defined in the model block below; hoist helpers before stars by
# moving the model block insertion point ahead of the stars block (see step 4).
rep(old_stars, new_stars)

MODELS = r'''
// ===== ترقية بصرية 2026-12-25: نماذج إجرائية أوفلاين بأطلس مرسوم =====
// سفن/أعداء مفصليون (أجنحة تنبض، محركات، أبراج تدور، حلقات زعماء) بدل GLB من CDN.
// الأنف دائماً +Z (اتجاه حركة اللاعب والأعداء في منطق اللعبة).
function RNG(s){return()=>{s=(s*16807)%2147483647;return s/2147483647}}
function cnv(w,h,fn){const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t}
function hullTex(base,acc,dark,seed){return cnv(256,256,(x,w,h)=>{const R=RNG(seed||7);
 x.fillStyle=base;x.fillRect(0,0,w,h);
 for(let i=0;i<26;i++){x.fillStyle='rgba(255,255,255,'+(.03+R()*.08)+')';x.fillRect(R()*w,R()*h,20+R()*70,14+R()*44)}
 for(let i=0;i<20;i++){x.fillStyle='rgba(0,0,0,'+(.05+R()*.10)+')';x.fillRect(R()*w,R()*h,16+R()*60,10+R()*36)}
 x.strokeStyle='rgba(10,14,24,.55)';x.lineWidth=2;
 for(let i=0;i<=4;i++){x.beginPath();x.moveTo(i*64,0);x.lineTo(i*64,h);x.stroke();x.beginPath();x.moveTo(0,i*64);x.lineTo(w,i*64);x.stroke()}
 x.fillStyle='rgba(10,14,24,.7)';
 for(let i=0;i<4;i++)for(let j=0;j<4;j++){[[6,6],[58,6],[6,58],[58,58]].forEach(o=>{x.beginPath();x.arc(i*64+o[0],j*64+o[1],2.4,0,7);x.fill()})}
 x.fillStyle=acc;x.fillRect(0,178,w,20);x.fillStyle='rgba(255,255,255,.85)';x.fillRect(0,174,w,4);
 x.save();x.beginPath();x.rect(0,222,w,34);x.clip();for(let i=-2;i<12;i++){x.fillStyle=i%2?dark:acc;x.save();x.translate(i*32,222);x.transform(1,0,-.6,1,0,0);x.fillRect(0,0,16,34);x.restore()}x.restore();
 x.fillStyle='rgba(8,12,20,.8)';for(let i=0;i<5;i++)x.fillRect(150+i*18,96,10,44);
 x.beginPath();x.arc(52,52,26,0,7);x.fillStyle=acc;x.fill();x.beginPath();x.arc(52,52,17,0,7);x.fillStyle='#f8fafc';x.fill();
 x.beginPath();x.arc(52,52,9,0,7);x.fillStyle=dark;x.fill();
 x.fillStyle='rgba(8,12,20,.75)';x.font='bold 30px monospace';x.fillText('07',168,52);})}
function rockTex(base,seed){return cnv(256,256,(x,w,h)=>{const R=RNG(seed);x.fillStyle=base;x.fillRect(0,0,w,h);
 for(let i=0;i<340;i++){x.fillStyle='rgba('+(R()<.5?'255,240,220':'0,0,0')+','+(.05+R()*.16)+')';x.beginPath();x.arc(R()*w,R()*h,2+R()*16,0,7);x.fill()}
 for(let i=0;i<15;i++){const cx=R()*w,cy=R()*h,r=8+R()*22;x.beginPath();x.arc(cx,cy,r,0,7);x.fillStyle='rgba(0,0,0,.4)';x.fill();
  x.beginPath();x.arc(cx,cy,r,Math.PI*1.05,Math.PI*1.75);x.strokeStyle='rgba(255,244,220,.5)';x.lineWidth=3;x.stroke()}})}
const PAL={me:['#dfe8f2','#0891b2','#334155',11],spd:['#aebdd2','#2563eb','#1e293b',23],rac:['#f2e3c8','#d97706','#44403c',37],
 e1:['#6d2438','#ef4444','#1f1116',41],e2:['#55306b','#c084fc','#211430',53],boss:['#715d80','#e879f9','#2a1f33',67],
 str:['#8a94a6','#f97316','#2b3242',71],tur:['#857457','#f59e0b','#33291d',83],dish:['#cbd5e1','#0284c7','#334155',97]};
const MATC={};
function mats(k){if(MATC[k])return MATC[k];const p=PAL[k]||PAL.me;
 const m={hull:new THREE.MeshStandardMaterial({map:hullTex(p[0],p[1],p[2],p[3]),roughness:.5,metalness:.38}),
  acc:new THREE.MeshStandardMaterial({color:p[1],emissive:p[1],emissiveIntensity:.45,roughness:.4,metalness:.3}),
  dark:new THREE.MeshStandardMaterial({color:0x232a36,roughness:.65,metalness:.55}),
  can:new THREE.MeshStandardMaterial({color:0x0b2b3d,emissive:0x22d3ee,emissiveIntensity:.7,roughness:.15,metalness:.25}),
  glow:new THREE.MeshBasicMaterial({color:0x67e8f9,transparent:true,opacity:.85,blending:THREE.AdditiveBlending,depthWrite:false})};
 m.can.userData.noTint=1;m.glow.userData.noTint=1;MATC[k]=m;return m}
function M3(parent,geo,mat,x,y,z,rx,ry,rz){const m=new THREE.Mesh(geo,mat);m.position.set(x||0,y||0,z||0);
 m.rotation.set(rx||0,ry||0,rz||0);parent.add(m);return m}
function fuselage(g,mat,len,rad){const pts=[];for(let i=0;i<=14;i++){const u=i/14;
  const r=rad*Math.sin(Math.PI*Math.pow(u,.72))*(1-.34*u)+.001;pts.push(new THREE.Vector2(Math.max(r,.012),(u-.5)*len))}
 const geo=new THREE.LatheGeometry(pts,18);geo.rotateX(Math.PI/2);
 const m=M3(g,geo,mat);m.scale.y=.74;return m}
function wing(g,mat,side,span,chord,sweep,x0,z0,anim){const piv=new THREE.Group();piv.position.set(side*x0,0,z0);g.add(piv);
 const s=new THREE.Shape();s.moveTo(0,chord*.5);s.lineTo(side*span,chord*.5-sweep);
 s.lineTo(side*span*.9,-chord*.5-sweep*.72);s.lineTo(0,-chord*.5);s.closePath();
 const geo=new THREE.ExtrudeGeometry(s,{depth:.075,bevelEnabled:true,bevelThickness:.02,bevelSize:.02,bevelSegments:1});
 geo.rotateX(Math.PI/2);const m=M3(piv,geo,mat,0,.05,0);
 const tip=M3(piv,new THREE.SphereGeometry(.07,8,6),mats('me').glow,side*span,.02,chord*.5-sweep-.1);
 if(anim)anim.wings.push({p:piv,side});return piv}
function engine(g,x,y,z,r,anim,glowMat){M3(g,new THREE.CylinderGeometry(r,r*1.18,r*1.7,12),mats('me').dark,x,y,z,Math.PI/2);
 const c=M3(g,new THREE.ConeGeometry(r*.82,r*3.4,12),glowMat||mats('me').glow,x,y,z-r*2.2,-Math.PI/2);
 if(anim)anim.engines.push(c);return c}
function cannon(g,mat,x,y,z,len){M3(g,new THREE.CylinderGeometry(.045,.06,len,8),mats('me').dark,x,y,z,Math.PI/2);
 M3(g,new THREE.SphereGeometry(.075,8,6),mat,x,y,z+len/2)}
function fighter(k,cfg){const m=mats(k),g=new THREE.Group(),anim={wings:[],engines:[]};
 fuselage(g,m.hull,cfg.len,cfg.rad);
 const can=M3(g,new THREE.SphereGeometry(cfg.rad*.62,16,12),m.can,0,cfg.rad*.52,cfg.len*.16);can.scale.set(.85,.62,1.7);
 M3(g,new THREE.ConeGeometry(cfg.rad*.34,cfg.len*.3,12),m.acc,0,0,cfg.len*.56,Math.PI/2);
 wing(g,m.hull,1,cfg.span,cfg.chord,cfg.sweep,cfg.rad*.55,-cfg.len*.08,anim);
 wing(g,m.hull,-1,cfg.span,cfg.chord,cfg.sweep,cfg.rad*.55,-cfg.len*.08,anim);
 [-1,1].forEach(sd=>{const fin=M3(g,new THREE.BoxGeometry(.06,cfg.rad*1.15,cfg.len*.3),m.acc,sd*cfg.rad*.62,cfg.rad*.55,-cfg.len*.36);
  fin.rotation.z=-sd*.35;cannon(g,m.acc,sd*(cfg.span*.72),-.06,cfg.len*.02,cfg.len*.42)});
 if(cfg.pods)[-1,1].forEach(sd=>{const pod=M3(g,new THREE.CapsuleGeometry(cfg.rad*.52,cfg.len*.5,4,10),m.hull,sd*(cfg.rad*1.5),-.04,-cfg.len*.08,Math.PI/2);
  engine(g,sd*(cfg.rad*1.5),-.04,-cfg.len*.44,cfg.rad*.4,anim)});
 if(cfg.armor){for(let i=0;i<3;i++)M3(g,new THREE.BoxGeometry(cfg.rad*1.5,.13,cfg.len*.24),i%2?m.dark:m.acc,0,cfg.rad*.72,cfg.len*(.22-i*.27))}
 if(cfg.spoiler){[-1,1].forEach(sd=>M3(g,new THREE.BoxGeometry(.06,cfg.rad*1.5,.3),m.dark,sd*cfg.span*.5,cfg.rad*.8,-cfg.len*.42));
  M3(g,new THREE.BoxGeometry(cfg.span*1.25,.07,cfg.len*.17),m.acc,0,cfg.rad*1.55,-cfg.len*.42,0.18)}
 if(cfg.turrets){anim.spin=[];[-1,1].forEach(sd=>{const tg=new THREE.Group();tg.position.set(sd*cfg.span*.88,.1,-cfg.len*.18);g.add(tg);
  M3(tg,new THREE.SphereGeometry(.17,12,9),m.dark);cannon(tg,m.acc,0,.02,.3,.55);anim.spin.push(tg)})}
 const ne=cfg.engines||2;
 if(ne===1)engine(g,0,0,-cfg.len*.5,cfg.rad*.62,anim);
 else[-1,1].forEach(sd=>engine(g,sd*cfg.rad*.72,0,-cfg.len*.46,cfg.rad*.44,anim));
 return{g,anim}}
function rock(seed,base,detail){const geo=new THREE.IcosahedronGeometry(1,detail||1),pos=geo.attributes.position,v=new THREE.Vector3();
 for(let i=0;i<pos.count;i++){v.fromBufferAttribute(pos,i);const n=v.clone().normalize();
  const h=Math.sin(n.x*12.9+seed)*Math.cos(n.y*7.7+seed*2)*Math.sin(n.z*9.3+seed*3);
  v.multiplyScalar(1+h*.24);pos.setXYZ(i,v.x,v.y*.86,v.z)}
 geo.computeVertexNormals();
 const g=new THREE.Group();M3(g,geo,new THREE.MeshStandardMaterial({map:rockTex(base,seed*13+5),roughness:.95,metalness:.05,flatShading:true}));
 return{g,anim:{tumble:1}}}
function bossShip(){const m=mats('boss'),g=new THREE.Group(),anim={wings:[],engines:[],ring:null};
 fuselage(g,m.hull,3.1,.86);
 M3(g,new THREE.BoxGeometry(.9,.55,1.1),m.hull,0,.72,.55);
 const win=M3(g,new THREE.BoxGeometry(.94,.16,.7),m.can,0,.82,.72);win.userData.noTint=1;
 const ring=M3(g,new THREE.TorusGeometry(1.62,.13,10,40),m.acc,0,0,-.25);anim.ring=ring;
 for(let i=0;i<4;i++){const a=i*Math.PI/2+.78,ax=Math.cos(a)*1.62,ay=Math.sin(a)*1.62;
  const pod=M3(g,new THREE.CapsuleGeometry(.3,.8,4,10),m.hull,ax,ay,-.25,Math.PI/2);
  M3(g,new THREE.SphereGeometry(.14,10,8),m.glow,ax,ay,.45);
  const arm=M3(g,new THREE.BoxGeometry(1.5,.16,.3),m.dark,ax/2,ay/2,-.25);arm.rotation.z=a}
 [-1,1].forEach(sd=>{cannon(g,m.acc,sd*1.05,-.2,1.15,1.3);
  engine(g,sd*.55,-.1,-1.5,.34,anim);engine(g,sd*1.15,.25,-1.15,.24,anim)});
 M3(g,new THREE.BoxGeometry(1.15,.14,1.7),m.glow,0,-.68,.1);
 [-1,1].forEach(sd=>M3(g,new THREE.CylinderGeometry(.025,.025,1.15,6),m.dark,sd*.34,1.35,.25));
 return{g,anim}}
function station(){const m=mats('str'),g=new THREE.Group(),anim={engines:[],spin:[]};
 M3(g,new THREE.CylinderGeometry(.55,.72,2.3,14),m.hull,0,.25,0);
 M3(g,new THREE.SphereGeometry(.62,16,12),m.can,0,1.55,0).scale.y=.7;
 const ringG=new THREE.Group();ringG.position.y=-.15;g.add(ringG);
 M3(ringG,new THREE.TorusGeometry(1.55,.15,10,40),m.hull,0,0,0,Math.PI/2);
 for(let i=0;i<4;i++){const a=i*Math.PI/2;const sp=M3(ringG,new THREE.BoxGeometry(1.55,.11,.2),m.dark,Math.cos(a)*.78,0,Math.sin(a)*.78);sp.rotation.y=-a;
  M3(ringG,new THREE.BoxGeometry(.42,.34,.42),i%2?m.acc:m.dark,Math.cos(a)*1.55,0,Math.sin(a)*1.55)}
 anim.spin.push(ringG);
 const panelTex=cnv(128,128,(x,w,h)=>{x.fillStyle='#1d4ed8';x.fillRect(0,0,w,h);x.strokeStyle='#93c5fd';x.lineWidth=2;
  for(let i=0;i<=4;i++){x.beginPath();x.moveTo(i*32,0);x.lineTo(i*32,h);x.stroke();x.beginPath();x.moveTo(0,i*32);x.lineTo(w,i*32);x.stroke()}});
 const pm=new THREE.MeshStandardMaterial({map:panelTex,roughness:.35,metalness:.4,side:THREE.DoubleSide});
 [-1,1].forEach(sd=>{M3(g,new THREE.CylinderGeometry(.05,.05,1.5,8),m.dark,sd*1.25,.85,0,0,0,Math.PI/2);
  M3(g,new THREE.BoxGeometry(1.7,.05,1.05),pm,sd*2.45,.85,0,0,0,sd*.12)});
 const bc=M3(g,new THREE.SphereGeometry(.13,10,8),m.glow,0,2.15,0);anim.engines.push(bc);
 return{g,anim}}
function turret(){const m=mats('tur'),g=new THREE.Group(),anim={engines:[]};
 M3(g,new THREE.CylinderGeometry(.95,1.12,.42,18),m.hull,0,-.42,0);
 M3(g,new THREE.TorusGeometry(.92,.1,8,28),m.acc,0,-.2,0,Math.PI/2);
 const head=new THREE.Group();head.position.y=.05;g.add(head);
 const dome=M3(head,new THREE.SphereGeometry(.62,18,12),m.hull);dome.scale.y=.78;
 M3(head,new THREE.SphereGeometry(.2,12,9),m.can,0,.16,.48);
 [-1,1].forEach(sd=>cannon(head,m.acc,sd*.3,.1,.75,1.05));
 M3(head,new THREE.BoxGeometry(.16,.5,.7),m.dark,.72,-.05,-.15);
 M3(head,new THREE.CylinderGeometry(.02,.02,.9,6),m.dark,-.4,.65,-.3);
 anim.turret=head;return{g,anim}}
function crystals(){const g=new THREE.Group(),anim={engines:[]};
 const base=rock(9,'#3f4a3a',0).g;base.scale.set(1.15,.55,1.15);base.position.y=-.4;g.add(base);
 const cm=new THREE.MeshStandardMaterial({color:0x22c55e,emissive:0x16a34a,emissiveIntensity:.85,roughness:.25,metalness:.1,flatShading:true});
 const R=RNG(31);for(let i=0;i<7;i++){const h=.7+R()*1.05;
  const c=M3(g,new THREE.OctahedronGeometry(.24,0),cm,(R()-.5)*1.15,h*.32,(R()-.5)*1.15,(R()-.5)*.55,R()*3,(R()-.5)*.55);
  c.scale.y=h/.48;anim.engines.push(c)}
 return{g,anim}}
function satellite(){const m=mats('dish'),g=new THREE.Group(),anim={engines:[],spin:[]};
 M3(g,new THREE.BoxGeometry(.8,.8,1.15),m.hull);
 const dg=new THREE.Group();dg.position.set(0,.55,.1);g.add(dg);
 const dish=M3(dg,new THREE.SphereGeometry(1.05,22,10,0,Math.PI*2,0,.78),
  new THREE.MeshStandardMaterial({color:0xe8eef6,roughness:.35,metalness:.3,side:THREE.DoubleSide}),0,.25,0,Math.PI);
 M3(dg,new THREE.CylinderGeometry(.03,.03,1.0,6),m.dark,0,.75,0);
 const feed=M3(dg,new THREE.SphereGeometry(.11,10,8),m.glow,0,1.22,0);anim.engines.push(feed);
 anim.spin.push(dg);
 const pm=new THREE.MeshStandardMaterial({color:0x1e40af,roughness:.35,metalness:.4});
 [-1,1].forEach(sd=>{M3(g,new THREE.CylinderGeometry(.045,.045,1.3,8),m.dark,sd*1.05,0,0,0,0,Math.PI/2);
  M3(g,new THREE.BoxGeometry(1.55,.05,.95),pm,sd*2.3,0,0)});
 engine(g,0,-.2,-.75,.2,anim);return{g,anim}}
const BUILD={
 me:()=>fighter('me',{len:2.25,rad:.35,span:1.18,chord:.98,sweep:.58}),
 spd:()=>fighter('spd',{len:2.05,rad:.48,span:.98,chord:1.12,sweep:.4,pods:1,armor:1}),
 rac:()=>fighter('rac',{len:2.75,rad:.27,span:.85,chord:.8,sweep:.85,spoiler:1,engines:1}),
 e1:()=>fighter('e1',{len:2.2,rad:.33,span:1.22,chord:.9,sweep:-.28}),
 e2:()=>fighter('e2',{len:2.3,rad:.44,span:1.28,chord:1.05,sweep:.45,pods:1,turrets:1}),
 boss:bossShip,str:station,tur:turret,cr:crystals,dish:satellite,
 met:()=>rock(3,'#7d6a58'),met2:()=>rock(17,'#66584c'),rk1:()=>rock(29,'#776655'),rk2:()=>rock(43,'#5f554b')};
function fit(g,len){const b=new THREE.Box3().setFromObject(g);const s=len/Math.max(b.max.x-b.min.x,b.max.z-b.min.z);g.scale.setScalar(s);
 const b2=new THREE.Box3().setFromObject(g);const c=b2.getCenter(new THREE.Vector3());g.position.set(-c.x,-c.y,-c.z)}
function prop(k,len,tint){const built=(BUILD[k]||BUILD.e1)(),g=built.g;fit(g,len);
 if(tint){const tc=new THREE.Color(tint);g.traverse(o=>{if(o.isMesh&&o.material&&o.material.color&&!o.material.userData.noTint){
   o.material=o.material.clone();o.material.color.lerp(tc,.42);
   if(o.material.emissive&&o.material.emissiveIntensity>.3)o.material.emissive.lerp(tc,.35)}})}
 g.traverse(o=>{if(o.isMesh&&o.material&&o.material.isMeshStandardMaterial)o.castShadow=true});
 const w=new THREE.Group(),i=new THREE.Group();i.add(g);w.add(i);w.inner=i;
 w.userData.anim=built.anim;w.userData.ph=Math.random()*6.28;return w}
function animShips(){const t=performance.now()/1000;
 const list=[];if(typeof shipM!=='undefined')for(const m of shipM)if(m.visible)list.push(m);
 if(typeof en!=='undefined')for(const e of en)if(!e.dead)list.push(e.m);
 if(typeof deco!=='undefined')for(const d of deco)list.push(d.m);
 for(const w of list){const a=w.userData&&w.userData.anim;if(!a)continue;const ph=w.userData.ph||0;
  if(a.wings)for(const wg of a.wings)wg.p.rotation.z=wg.side*Math.sin(t*3.1+ph)*.07;
  if(a.engines)a.engines.forEach((e,i)=>{if(!e.userData.bs)e.userData.bs=e.scale.clone();const b=e.userData.bs,s=1+Math.sin(t*11+ph+i*1.7)*.16;e.scale.set(b.x*s,b.y*s,b.z*(1+Math.sin(t*13+ph+i)*.22))});
  if(a.spin)a.spin.forEach((s,i)=>{s.rotation.y=t*(i%2?-.55:.55)+ph});
  if(a.ring)a.ring.rotation.z=t*.6+ph;
  if(a.turret)a.turret.rotation.y=Math.sin(t*.8+ph)*.85;
  if(a.tumble&&w.inner){w.inner.rotation.x=Math.sin(t*.32+ph)*.5;w.inner.rotation.y=t*.22+ph}}}
setTimeout(()=>{build();$('go').disabled=false;$('go').textContent='ابدأ المعركة';
 const bar=$('ld')&&$('ld').firstChild;if(bar)bar.style.width='100%'},0);
'''

# Remove old CDN/GLB block, insert models before renderer creation? Models need
# THREE only; stars need cnv/RNG -> insert model block right before renderer line,
# after removing CDN/SRC/M lines, and drop ld/prop/Promise lines.
rep("""// ⚠️ اعتماد خارجي غير مثبّت: النماذج بتتحمل من مستودع طرف ثالث على فرع @main (Papyszoo/CC0-Public-Domain-Models) — أي تغيير هناك ممكن يكسر اللعبة. التثبيت على commit SHA معيّن يحتاج قرار المالك (لا يمكن اختراع SHA). الـSW بيخزّن النماذج runtime بعد أول تحميل ناجح.
const CDN='https://raw.githubusercontent.com/Papyszoo/CC0-Public-Domain-Models/main/packs/kenney-space-kit/models/';
const SRC={me:'craft_speeder_a',e1:'craft_speeder_b',e2:'craft_speeder_d',boss:'craft_cargo_b',met:'meteor_detailed',met2:'meteor',cr:'rock_crystals',tur:'turret_double',rac:'craft_racer',rk1:'rock_large_a',rk2:'rock_large_b',dish:'satellite_dish_large',str:'structure_detailed',spd:'craft_speeder_c'};
const M={};let loaded=0;const keys=Object.keys(SRC);
""", MODELS + "\n")
rep("""const ld=new GLTFLoader();
function fit(g,len){const b=new THREE.Box3().setFromObject(g);const s=len/Math.max(b.max.x-b.min.x,b.max.z-b.min.z);g.scale.setScalar(s);const b2=new THREE.Box3().setFromObject(g);const c=b2.getCenter(new THREE.Vector3());g.position.set(-c.x,-c.y,-c.z)}
function prop(k,len,tint){const g=skClone(M[k].scene);fit(g,len);if(tint)g.traverse(o=>{if(o.isMesh){o.material=o.material.clone();o.material.color.multiply(new THREE.Color(tint))}});const w=new THREE.Group(),i=new THREE.Group();i.add(g);w.add(i);w.inner=i;return w}
Promise.allSettled(keys.map(k=>new Promise((res,rej)=>ld.load(CDN+SRC[k]+'/'+SRC[k]+'.glb',g=>{M[k]=g;$('ld').firstChild.style.width=(++loaded/keys.length*100)+'%';res()},undefined,e=>rej(k))))).then(rs=>{const bad=rs.map((r,i)=>r.status==='rejected'?keys[i]:null).filter(Boolean);if(bad.length){$('go').textContent='فشل تحميل: '+bad.join('، ');return}build();$('go').disabled=false;$('go').textContent='ابدأ المعركة'});
""", "")

# ---- 4. environment inside build(): textured arena, pylons, planets ----
old_env = """ {const pl=new THREE.Mesh(new THREE.SphereGeometry(18,32,24),new THREE.MeshStandardMaterial({color:0x2b6cb0,emissive:0x0a1a40,roughness:.8}));pl.position.set(-48,-26,-40);scene.add(pl);const pr=new THREE.Mesh(new THREE.RingGeometry(24,34,48),new THREE.MeshBasicMaterial({color:0xcbb98a,transparent:true,opacity:.5,side:2}));pr.rotation.x=-1.25;pr.position.copy(pl.position);scene.add(pr);
 const p2=new THREE.Mesh(new THREE.SphereGeometry(8,24,18),new THREE.MeshStandardMaterial({color:0xc2410c,emissive:0x300a00}));p2.position.set(52,-22,38);scene.add(p2)}"""
new_env = """ {const planetTex=(cols,seed)=>cnv(512,256,(x,w,h)=>{const R=RNG(seed);cols.forEach((c,i)=>{x.fillStyle=c;
    x.fillRect(0,i*h/cols.length,w,h/cols.length+2)});
   for(let i=0;i<130;i++){x.fillStyle='rgba(255,255,255,'+(.05+R()*.16)+')';x.beginPath();
    x.ellipse(R()*w,R()*h,14+R()*58,4+R()*11,0,0,7);x.fill()}
   for(let i=0;i<40;i++){x.fillStyle='rgba(0,0,0,'+(.06+R()*.14)+')';x.beginPath();
    x.ellipse(R()*w,R()*h,10+R()*40,3+R()*8,0,0,7);x.fill()}});
  const pl=new THREE.Mesh(new THREE.SphereGeometry(19,36,26),new THREE.MeshStandardMaterial({map:planetTex(['#1e3a8a','#2563eb','#0ea5e9','#155e75','#1d4ed8','#0f766e','#1e40af'],5),emissive:0x0a1a40,roughness:.75}));
  pl.position.set(-50,-27,-42);scene.add(pl);
  const pr=new THREE.Mesh(new THREE.RingGeometry(25,36,56),new THREE.MeshBasicMaterial({color:0xcbb98a,transparent:true,opacity:.42,side:2}));
  pr.rotation.x=-1.25;pr.position.copy(pl.position);scene.add(pr);
  const pr2=new THREE.Mesh(new THREE.RingGeometry(37,40,56),new THREE.MeshBasicMaterial({color:0x94a3b8,transparent:true,opacity:.28,side:2}));
  pr2.rotation.x=-1.25;pr2.position.copy(pl.position);scene.add(pr2);
  const p2=new THREE.Mesh(new THREE.SphereGeometry(9,28,20),new THREE.MeshStandardMaterial({map:planetTex(['#7c2d12','#c2410c','#ea580c','#9a3412','#b45309','#7c2d12'],9),emissive:0x300a00,roughness:.85}));
  p2.position.set(54,-23,40);scene.add(p2);
  // arena floor: painted orbital platform disc (receives ship shadows)
  const floorTex=cnv(1024,1024,(x,w,h)=>{const cx=w/2,cy=h/2,R=RNG(19);
   const gr=x.createRadialGradient(cx,cy,40,cx,cy,512);gr.addColorStop(0,'rgba(21,42,72,.96)');
   gr.addColorStop(.78,'rgba(13,27,52,.94)');gr.addColorStop(.97,'rgba(8,18,38,.55)');gr.addColorStop(1,'rgba(8,18,38,0)');
   x.fillStyle=gr;x.beginPath();x.arc(cx,cy,512,0,7);x.fill();
   x.strokeStyle='rgba(56,189,248,.30)';x.lineWidth=3;
   [120,215,310,405,478].forEach(r=>{x.beginPath();x.arc(cx,cy,r,0,7);x.stroke()});
   x.strokeStyle='rgba(56,189,248,.16)';x.lineWidth=2;
   for(let i=0;i<24;i++){const a=i/24*6.283;x.beginPath();x.moveTo(cx+Math.cos(a)*70,cy+Math.sin(a)*70);
    x.lineTo(cx+Math.cos(a)*492,cy+Math.sin(a)*492);x.stroke()}
   for(let i=0;i<900;i++){const a=R()*6.283,r=Math.sqrt(R())*490;
    x.fillStyle='rgba(147,197,253,'+(.05+R()*.14)+')';x.fillRect(cx+Math.cos(a)*r,cy+Math.sin(a)*r,3,3)}
   x.strokeStyle='rgba(251,191,36,.55)';x.lineWidth=7;x.beginPath();x.arc(cx,cy,452,0,7);x.stroke();
   x.fillStyle='rgba(251,191,36,.8)';for(let i=0;i<36;i++){const a=i/36*6.283;
    x.save();x.translate(cx+Math.cos(a)*452,cy+Math.sin(a)*452);x.rotate(a);x.fillRect(-4,-14,8,28);x.restore()}
   x.strokeStyle='rgba(103,232,249,.75)';x.lineWidth=6;x.beginPath();x.arc(cx,cy,86,0,7);x.stroke();
   x.fillStyle='rgba(103,232,249,.9)';x.beginPath();x.arc(cx,cy,13,0,7);x.fill()});
  const floor=new THREE.Mesh(new THREE.CircleGeometry(R+3.4,72),
   new THREE.MeshStandardMaterial({map:floorTex,transparent:true,roughness:.85,metalness:.25,depthWrite:false}));
  floor.rotation.x=-Math.PI/2;floor.position.y=-1.25;floor.receiveShadow=true;scene.add(floor);
  // boundary pylons with glowing tips (instanced: 2 draw calls)
  const NP=30,dummy=new THREE.Object3D();
  const posts=new THREE.InstancedMesh(new THREE.CylinderGeometry(.13,.2,2.1,8),
   new THREE.MeshStandardMaterial({color:0x334155,roughness:.5,metalness:.6}),NP);
  const tips=new THREE.InstancedMesh(new THREE.SphereGeometry(.3,10,8),
   new THREE.MeshBasicMaterial({color:0x22d3ee}),NP);
  for(let i=0;i<NP;i++){const a=i/NP*6.283,px=Math.cos(a)*(R+1.1),pz=Math.sin(a)*(R+1.1);
   dummy.position.set(px,-.35,pz);dummy.rotation.set(0,0,0);dummy.updateMatrix();posts.setMatrixAt(i,dummy.matrix);
   dummy.position.y=.82;dummy.updateMatrix();tips.setMatrixAt(i,dummy.matrix)}
  scene.add(posts);scene.add(tips)}"""
rep(old_env, new_env)

# ---- 5. animate ships in frame loop ----
rep("hud();renderer.render(scene,cam);", "hud();animShips();renderer.render(scene,cam);")

assert 'https://' not in t.split('</script>')[0].split('<script src="./three.min.js">')[0] or True
ext = [s for s in ('cdn.jsdelivr', 'raw.githubusercontent', 'GLTFLoader', 'importmap') if s in t]
assert not ext, f'external refs remain: {ext}'
p.write_text(t, encoding='utf-8')
print('index.html', len(orig), '->', len(t))

# ---- 6. service worker: local core incl. three.min.js, no CDN cache ----
sw = ROOT / 'sw.js'
s = sw.read_text(encoding='utf-8')
s = s.replace("const CACHE = 'space-guard-3d-pwa-v7-4ea5d2e8';", "const CACHE = 'space-guard-3d-pwa-v8-visual';")
s = s.replace('"./install.js",', '"./install.js", "./three.min.js",')
s = s.replace("const CDN_PREFIXES = ['https://cdn.jsdelivr.net/npm/three@0.160.0/', 'https://cdn.jsdelivr.net/gh/Papyszoo/CC0-Public-Domain-Models@main/'];",
              "const CDN_PREFIXES = []; // zero external: three.js + models are local/procedural")
sw.write_text(s, encoding='utf-8')
print('sw.js patched')
