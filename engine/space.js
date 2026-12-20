// The space shots of the first Fermi film, built only when a video uses them.
import * as THREE from 'three';
const W=1080,H=1920;
let seed=1950;const R=()=>{seed=seed+0x6D2B79F5|0;let x=Math.imul(seed^seed>>>15,1|seed);x=x+Math.imul(x^x>>>7,61|x)^x;return((x^x>>>14)>>>0)/4294967296};
const G=()=>Math.sqrt(-2*Math.log(1-R()))*Math.cos(6.28318*R());
const cl=x=>Math.min(1,Math.max(0,x)),ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,u)=>a+(b-a)*u;
const cam=(fov=45)=>new THREE.PerspectiveCamera(fov,W/H,.001,3000);
const NOISE=`float h3(vec3 p){p=fract(p*.1031+.37);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*n3(p);p=p*2.03+7.1;a*=.5;}return s;}`;
const DOT=`float d=length(gl_PointCoord-.5)*2.;float a=exp(-d*d*4.)*smoothstep(1.,.7,d);`;

function points(pos,col,size,{scale=1,max=40,min=1.2,gal=false}={}){
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(pos),3));
  g.setAttribute('aCol',new THREE.BufferAttribute(new Float32Array(col),3));g.setAttribute('aSize',new THREE.BufferAttribute(new Float32Array(size),1));
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    uniforms:{uScale:{value:scale},uMax:{value:max},uMin:{value:min},uGain:{value:1},uWave:{value:-1},uO:{value:new THREE.Vector3()}},
    vertexShader:`attribute vec3 aCol;attribute float aSize;uniform float uScale,uMax,uMin,uGain,uWave;uniform vec3 uO;varying vec3 c;
    void main(){vec4 mv=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mv;float s=aSize*uScale*1000./-mv.z;
    gl_PointSize=clamp(s,uMin,uMax);c=aCol*uGain*min(1.,s/uMin);
    if(uWave>=0.){float e=uWave+(fract(sin(dot(position.xz,vec2(12.9,78.2)))*43758.5)-.5)*1.3-distance(position,uO);
      float on=smoothstep(0.,.25,e),edge=on*exp(-max(e,0.)*1.4);c=mix(c*.6,vec3(1.,.46,.1)*dot(c,vec3(.95)),on*.9)+vec3(1.,.62,.2)*edge*1.4*length(c);}}`,
    fragmentShader:`varying vec3 c;void main(){${DOT}gl_FragColor=vec4(c*a,1.);}`});
  const p=new THREE.Points(g,m);p.frustumCulled=false;return p}
function stars(n,r0,r1,s=1){const p=[],c=[],z=[];for(let i=0;i<n;i++){const u=2*R()-1,a=6.2832*R(),r=mix(r0,r1,R()),q=Math.sqrt(1-u*u),b=.3+Math.pow(R(),5)*3,k=R();
  p.push(r*q*Math.cos(a),r*u,r*q*Math.sin(a));c.push(b*mix(.7,1,k),b*.85,b*mix(1.1,.65,k));z.push(s*(1+2.5*Math.pow(R(),8)))}return points(p,c,z,{scale:r1/1000*2.2,max:9})}

function galaxy(){ // radius 10 units = 50,000 light-years
  const p=[],c=[],z=[];
  for(let i=0;i<330000;i++){const bulge=i<60000;let r,a,y,col,b;
    if(bulge){r=Math.abs(G())*1.15;a=6.2832*R();y=G()*.42*Math.exp(-r*.45);b=.085;col=[1,.74,.45]}
    else{r=1+9*Math.pow(R(),.8);if(R()<.15)r=10*Math.sqrt(R());const arm=i%4,main=arm<2;
      const spread=(main?.17:.22)+(R()<.3?.5:0);a=arm*Math.PI/2+Math.log(r)/Math.tan(.24)+G()*spread;r+=G()*.22;y=G()*.09*(1+.5*Math.exp(-r/3));
      b=(main?.62:.36)*Math.exp(-r*.05)*(.5+R());const k=cl(r/8)*.8+R()*.2;col=[mix(1,.5,k),mix(.78,.68,k),mix(.55,1.15,k)];
      if(R()<.012){col=[1.5,.35,.55];b*=2}else if(R()<.006){col=[1,1.2,1.7];b*=3}}
    p.push(r*Math.cos(a),y,r*Math.sin(a));c.push(col[0]*b,col[1]*b,col[2]*b);z.push(.016+.02*R())}
  const o=points(p,c,z,{scale:2.4,max:26,min:1.6});const grp=new THREE.Group();grp.add(o);
  const cv=document.createElement('canvas');cv.width=cv.height=256;const x=cv.getContext('2d'),gr=x.createRadialGradient(128,128,0,128,128,128);
  gr.addColorStop(0,'rgba(255,225,180,.5)');gr.addColorStop(.18,'rgba(255,180,110,.17)');gr.addColorStop(.5,'rgba(120,120,200,.05)');gr.addColorStop(1,'rgba(0,0,0,0)');x.fillStyle=gr;x.fillRect(0,0,256,256);
  const t=new THREE.CanvasTexture(cv);t.colorSpace=THREE.SRGBColorSpace;const s=new THREE.Sprite(new THREE.SpriteMaterial({map:t,blending:THREE.AdditiveBlending,depthWrite:false}));s.scale.set(9,9,1);grp.add(s);
  grp.userData={u:o.material.uniforms,glow:s};return grp}

function planet(kind,r=1,seg=96){const m=new THREE.ShaderMaterial({uniforms:{uSun:{value:new THREE.Vector3(1,.3,.5).normalize()},uT:{value:0},uDoom:{value:-1},uKind:{value:kind},uSeed:{value:R()*50}},
  vertexShader:`varying vec3 o,n,w;void main(){o=normalize(position);n=normalize(mat3(modelMatrix)*normal);w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:NOISE+`varying vec3 o,n,w;uniform vec3 uSun;uniform float uT,uDoom,uKind,uSeed;
  void main(){vec3 N=normalize(n),V=normalize(cameraPosition-w);float l=dot(N,uSun),day=smoothstep(-.08,.35,l);vec3 c;
  if(uKind<.5){float f=fbm(o*3.+uSeed),g=fbm(o*11.+uSeed);c=mix(vec3(.11,.10,.095),vec3(.27,.235,.21),f*.8+g*.4)*(.75+.4*smoothstep(.35,.6,g));c*=max(l,0.)*1.3+.01;gl_FragColor=vec4(c,1.);return;}
  float land=smoothstep(.5,.53,fbm(o*2.1+uSeed)),d=fbm(o*8.+3.);vec3 sea=vec3(.012,.07,.2),gr=mix(vec3(.05,.15,.05),vec3(.32,.25,.13),smoothstep(.35,.62,d));
  c=mix(sea,gr,land);c=mix(c,vec3(.8),smoothstep(.8,.9,abs(o.y)+d*.12));float cl=smoothstep(.47,.72,fbm(o*3.4+vec3(uT*.02,fbm(o*5.),0.)));c=mix(c,vec3(.85),cl*.9);
  vec3 Hh=normalize(uSun+V);c+=(1.-land)*(1.-cl)*pow(max(dot(N,Hh),0.),60.)*.7;c*=day*(uKind>1.5?.45:.85);
  if(uKind>1.5){float q=fbm(o*34.+uSeed),net=smoothstep(.5,.66,q)*smoothstep(.38,.6,fbm(o*6.+9.));float sp=smoothstep(.52,.8,h3(floor(o*170.)));
    float e=uDoom-(distance(o,normalize(vec3(.25,.25,1.)))+fbm(o*4.)*.7-.3);float dead=smoothstep(0.,.06,e),burn=exp(-pow((e-.04)*7.,2.));
    float city=net*(.25+sp*1.6)*smoothstep(.45,.5,land+.2)*(1.-day);c+=vec3(1.5,.82,.34)*city*1.9*(1.-dead)+vec3(1.9,.28,.05)*burn*(.1+net*1.5)*(1.-day);}
  float f=pow(1.-max(dot(N,V),0.),3.);c+=vec3(.2,.5,1.)*f*(smoothstep(-.25,.5,l)*(uKind>1.5?.45:.75)+(uKind>1.5?.10:.0));gl_FragColor=vec4(c,1.);}`});
  return new THREE.Mesh(new THREE.SphereGeometry(r,seg,seg/2),m)}

// night sky backdrop with a Milky Way band, drawn behind silhouettes
function sky(angle,glow,band=1){const m=new THREE.ShaderMaterial({depthWrite:false,depthTest:false,uniforms:{uA:{value:angle},uG:{value:new THREE.Color(glow)},uB:{value:band},uT:{value:0}},
  vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy*2.,1.,1.);}`,
  fragmentShader:NOISE+`varying vec2 v;uniform float uA,uB,uT;uniform vec3 uG;void main(){vec2 p=(v-.5)*vec2(1.,1.7778);p+=uT*vec2(.0016,.0008);
  vec2 q=vec2(p.x*cos(uA)+p.y*sin(uA),-p.x*sin(uA)+p.y*cos(uA));float w=fbm(vec3(q*3.,1.))-.5;float b=exp(-pow((q.y+w*.16)/.17,2.));
  float dust=smoothstep(.42,.66,fbm(vec3(q*vec2(3.5,8.),4.)))*exp(-pow((q.y+w*.2)/.075,2.));
  vec3 c=vec3(.004,.007,.017)+uB*b*(.35+fbm(vec3(q*7.,2.)))*mix(vec3(.05,.07,.15),vec3(.3,.19,.12),exp(-pow(q.y/.09,2.)-pow(q.x/.5,2.)))*(1.-.88*dust);
  c+=uG*1.6*exp(-max(v.y-.2,0.)*6.);
  for(int i=0;i<3;i++){float s=140.+float(i)*130.;vec2 g=p*s,id=floor(g);float r=h3(vec3(id,float(i)+3.));vec2 o=fract(g)-.5-(vec2(h3(vec3(id,7.)),h3(vec3(id,8.)))-.5)*.6;
    float th=mix(.985,.93,b*uB)+float(i)*.0;c+=step(th,r)*exp(-dot(o,o)*38.)*pow(h3(vec3(id,9.)),5.)*2.2*vec3(.85,.93,1.15);}
  gl_FragColor=vec4(c,1.);}`});const q=new THREE.Mesh(new THREE.PlaneGeometry(1,1),m);q.frustumCulled=false;q.renderOrder=-1;return q}
const BLACK=new THREE.MeshBasicMaterial({color:0x010204,side:THREE.DoubleSide});
function shape(fn,z=0){const s=new THREE.Shape();fn(s);const m=new THREE.Mesh(new THREE.ShapeGeometry(s,24),BLACK);m.position.z=z;return m}
function ridge(f,z=0){return shape(s=>{s.moveTo(-8,-12);for(let x=-8;x<=8;x+=.04)s.lineTo(x,f(x));s.lineTo(8,-12)},z)}
function person(h){const g=new THREE.Group(),a=(w,hh,x,y,r=0,rad=w/2)=>{const m=new THREE.Mesh(new THREE.CapsuleGeometry(rad,hh,6,16),BLACK);m.position.set(x,y,0);m.rotation.z=r;m.scale.z=.4;g.add(m)};
  a(.12,.36,-.065,.24,.04);a(.12,.36,.065,.24,-.04);a(.25,.24,0,.64);a(.075,.34,-.155,.6,-.12);a(.075,.34,.155,.6,.12);
  const hd=new THREE.Mesh(new THREE.SphereGeometry(.083,24,16),BLACK);hd.scale.y=1.2;hd.position.set(0,.96,0);g.add(hd);g.scale.setScalar(h);return g}
function ringTex(dash){const cv=document.createElement('canvas');cv.width=cv.height=256;const x=cv.getContext('2d');x.strokeStyle='#fff';x.lineWidth=dash?5:9;if(dash)x.setLineDash([14,10]);x.beginPath();x.arc(128,128,112,0,7);x.stroke();return new THREE.CanvasTexture(cv)}

const S={},MAKE=[
[['hook', 'time', 'far'],()=>{const s=new THREE.Scene(),g=galaxy(),c=cam(42);s.add(g,stars(2600,60,120));S.hook={s,c,up(t,u){g.rotation.y=-.5+t*.018;const d=mix(27,17.5,u*u*(3-2*u)*.6+u*.4),e=mix(.80,.62,u);c.position.set(0,Math.sin(e)*d,Math.cos(e)*d);c.up.set(.32,.95,0).normalize();c.lookAt(0,-.4,0)}};
 const c2=cam(42),O=new THREE.Vector3(3.6,0,3.8);S.time={s,c:c2,up(t,u){g.rotation.y=.3;const x=g.userData.u;x.uO.value.copy(O);x.uWave.value=15*Math.pow(ss(.12,.95,u),1.25)-.6*(u<.12);c2.position.set(0,33,5);c2.up.set(0,0,-1);c2.lookAt(0,0,.6)},off(){g.userData.u.uWave.value=-1}};
 const c3=cam(42),sun=new THREE.Vector3(2.9,0,4.3),b=new THREE.Group();const ball=new THREE.Mesh(new THREE.SphereGeometry(.02,48,32),new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
   vertexShader:`varying vec3 n,v;void main(){vec4 m=modelViewMatrix*vec4(position,1.);n=normalMatrix*normal;v=-m.xyz;gl_Position=projectionMatrix*m;}`,fragmentShader:`varying vec3 n,v;void main(){float f=pow(1.-abs(dot(normalize(n),normalize(v))),1.8);gl_FragColor=vec4(vec3(.15,.75,1.)*(f*1.6+.10),1.);}`}));
 const tag=new THREE.Sprite(new THREE.SpriteMaterial({map:ringTex(),color:0x59d8ff,transparent:true,depthTest:false}));b.add(ball,tag);b.position.copy(sun);b.visible=false;s.add(b);
 S.far={s,c:c3,up(t,u){b.visible=true;g.rotation.y=0;const k=ss(0,.86,u),d=26*Math.pow(.15/26,k),e=mix(1.25,.95,k);const f=sun.clone().multiplyScalar(ss(0,.45,u));c3.position.set(f.x,f.y+Math.sin(e)*d,f.z+Math.cos(e)*d);c3.up.set(0,1,0);c3.lookAt(f);
   tag.scale.setScalar(d*.075);tag.material.opacity=1-ss(.5,.72,u);const x=g.userData.u;x.uGain.value=mix(1,.8,k);g.userData.glow.material.opacity=1-k},off(){b.visible=false;g.userData.u.uGain.value=1;g.userData.glow.material.opacity=1}}}],
[['stars'],()=>{const s=new THREE.Scene(),c=cam(60),p=[],co=[],z=[];for(let i=0;i<26000;i++){p.push((R()-.5)*90,(R()-.5)*130,-R()*260);const b=.7+3*Math.pow(R(),3),k=R();co.push(b*mix(.65,1.1,k),b*.85,b*mix(1.2,.6,k));z.push(.11+.2*Math.pow(R(),4))}
 s.add(points(p,co,z,{scale:1,max:34,min:1.5}));const tx=ringTex(),rs=[];for(let i=0;i<46;i++){const m=new THREE.Sprite(new THREE.SpriteMaterial({map:tx,color:0x4fe3c1,transparent:true,depthWrite:false}));const zz=-32-R()*95;m.position.set((R()-.5)*-zz*.62,(R()-.5)*-zz*1.05,zz);m.userData.a=R();rs.push(m);s.add(m);
   const q=points([m.position.x,m.position.y,zz],[.5,1.6,1.25],[.2],{max:20,min:3});s.add(q)}
 S.stars={s,c,up(t,u,T){const on=T.caps[2].a-T.start;c.position.set(0,0,mix(6,-17,u));c.lookAt(0,0,-300);for(const m of rs){const a=ss(0,.35,t-on-m.userData.a*1.7);m.material.opacity=a*.95;m.scale.setScalar((c.position.z-m.position.z)*.05*mix(1.9,1,a))}}}}],
[['ask'],()=>{const s=new THREE.Scene(),c=cam(40);const k=sky(.95,'#16335c',1.5);s.add(k);const f=x=>-2.0+.16*Math.sin(x*1.1+.4)+.05*Math.sin(x*3.1)+.012*Math.sin(x*17)-.05*x*x*.3;s.add(ridge(f));const m=person(.5);m.position.set(.3,f(.3)-.01,.02);s.add(m);c.position.set(0,0,7);
 S.ask={s,c,up(t){k.material.uniforms.uT.value=t}}}],
[['rare'],()=>{const s=new THREE.Scene(),c=cam(40),P=[],sun=new THREE.Vector3(-.7,.6,.65).normalize();for(let y=-4;y<=4;y++)for(let x=-2;x<=2;x++){const live=x===0&&y===0,m=planet(live?1:0,.40+(live?.04:R()*.07),48);m.material.uniforms.uSun.value=sun;m.position.set(x*1.25,y*1.25,0);m.rotation.y=R()*6;P.push(m);s.add(m)}s.add(stars(1500,60,120));
 S.rare={s,c,up(t,u){for(const m of P)m.rotation.y+=0;c.position.set(0,0,mix(12.5,6.6,ss(0,1,u)))}}}],
[['doom'],()=>{const s=new THREE.Scene(),c=cam(40),m=planet(2,1.55,160);m.material.uniforms.uSeed.value=12.3;m.material.uniforms.uSun.value=new THREE.Vector3(-.75,.45,-.55).normalize();m.position.y=.25;s.add(m,stars(1800,60,120));c.position.set(0,0,7);
 S.doom={s,c,up(t,u){m.rotation.y=1.2+t*.03;m.material.uniforms.uDoom.value=mix(-.35,2.5,ss(.1,.95,u))}}}],
[['hide'],()=>{const s=new THREE.Scene(),c=cam(50),L=[];s.add(stars(1600,60,120,.8));for(let i=0;i<44;i++){const p=points([(R()-.5)*5.2,(R()-.5)*8.6+.6,-R()*3],[2.2,1.35,.5],[.13+R()*.13],{max:120,min:4});p.userData.o=i/44;L.push(p);s.add(p)}c.position.set(0,0,9);
 S.hide={s,c,up(t,u){for(const p of L)p.material.uniforms.uGain.value=1-ss(0,.07,u-.12-p.userData.o*.68)}}}],
[['listen'],()=>{const s=new THREE.Scene(),c=cam(40),k=sky(1.25,'#1b4a66',.75);s.add(k);const f=x=>-1.75+.05*Math.sin(x*1.7)+.015*Math.sin(x*9);s.add(ridge(f,.5));
 const rim=new THREE.MeshStandardMaterial({color:0xb4b8bd,roughness:.75,metalness:0,side:THREE.DoubleSide});const pts=[];for(let i=0;i<=24;i++){const r=i/24*1.12;pts.push(new THREE.Vector2(r,r*r*.30))}
 const D=new THREE.Group();D.add(new THREE.Mesh(new THREE.LatheGeometry(pts,72),rim));const bar=(a,b,r)=>{const v=new THREE.Vector3().subVectors(b,a),m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,v.length(),10),rim);m.position.copy(a).addScaledVector(v,.5);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),v.normalize());return m};
 const F=new THREE.Vector3(0,1.05,0);for(let i=0;i<3;i++){const a=i*2.094+.5;D.add(bar(new THREE.Vector3(Math.cos(a)*.95,.27,Math.sin(a)*.95),F,.014))}const fb=new THREE.Mesh(new THREE.CylinderGeometry(.07,.05,.14,16),rim);fb.position.copy(F);D.add(fb);
 D.position.set(-.15,-.35,0);D.rotation.set(.62,0,-.5);s.add(D);const V=(x,y,z=0)=>new THREE.Vector3(x,y,z);s.add(bar(V(-.15,-.38),V(-.15,-.95),.1));for(const x of[-.55,.25])for(const z of[-.3,.3])s.add(bar(V(-.15,-.8),V(x,-1.85,z),.028));
 const l=new THREE.DirectionalLight(0xa9c6f5,1.7);l.position.set(3.2,.9,.5);const l2=new THREE.DirectionalLight(0xffa566,.35);l2.position.set(-3,-.6,2);s.add(l,l2,new THREE.AmbientLight(0x22334d,.5));const m=person(.24);m.position.set(.75,f(.75)-.005,.5);s.add(m);
 S.listen={s,c,up(t,u){k.material.uniforms.uT.value=t;c.position.set(0,mix(-.55,-.1,ss(0,1,u)),7)}}}],
[['home'],()=>{const s=new THREE.Scene(),c=cam(40),m=planet(1,1,160);m.material.uniforms.uSun.value=new THREE.Vector3(.86,.35,-.12).normalize();m.material.uniforms.uSeed.value=4.2;const st=stars(5000,400,900);const p=points([0,0,0],[1,1.7,2.8],[1],{max:17,min:17});s.add(m,st,p);
 S.home={s,c,up(t,u){m.rotation.y=2+t*.04;m.material.uniforms.uT.value=t;const k=ss(0,.9,u),d=3.9*Math.pow(260/3.9,k);c.position.set(0,0,d);c.lookAt(0,0,0);p.material.uniforms.uGain.value=ss(60,200,d)}}}]];
export function film(id,dur,rings){if(!S[id]){seed=1950;MAKE.find(m=>m[0].includes(id))[1]()}const X=S[id],T={start:0,dur,caps:[0,0,{a:rings?dur*.4:1e6}]};
 return{sc:X.s,cam:X.c,bloom:.45,fixed:1,up(l){for(const k in S)S[k].off?.();X.up(l,l/dur,T)}}}
export {sky,ss,mix,cl,points as fpoints,stars as fstars};
