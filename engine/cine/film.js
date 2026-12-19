// The film: reads window.DATA (written by engine/cine.py) and draws any moment of it.
import * as THREE from "three";
import {EffectComposer} from "./lib/postprocessing/EffectComposer.js"; import {RenderPass} from "./lib/postprocessing/RenderPass.js"; import {UnrealBloomPass} from "./lib/postprocessing/UnrealBloomPass.js"; import {ShaderPass} from "./lib/postprocessing/ShaderPass.js";
import {W,H,FOV,D0,cl,ss,mix,eo,io,spring,rnd,NOISE,mouth,paint,foot,panel,rr,say,glow,dust,word,STY} from "./kit.js";
THREE.ColorManagement.enabled=false;
const D=window.DATA,INK="#241a2b",put=(m,x,y,z=0,s)=>{m.position.set(x,y,z);if(s)m.scale.setScalar(s);return m},G=(...a)=>{const g=new THREE.Group();g.add(...a);return g};
const gr=s=>[...new Intl.Segmenter("th",{granularity:"grapheme"}).segment(s)].map(q=>q.segment),typed=(s,p)=>{const g=gr(s);return g.slice(0,Math.ceil(cl(p)*g.length)).join("")};
const fit=(x,rows,f,w,h,max)=>{let px=Math.min(max||1e3,h/rows.length*.72);x.font=`100px ${f}`;const m=Math.max(1,...rows.map(r=>x.measureText(r).width));return Math.min(px,w/m*100)};
export async function build(canvas){
 const R=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});R.setSize(W,H,false);R.outputColorSpace=THREE.LinearSRGBColorSpace;
 await Promise.all(["Big","Small","Hand"].map(f=>document.fonts.load(`100px ${f}`,"กAบ8")));STY.big.c=D.big;STY.hand.c=D.hand;
 const I={},img=n=>I[n]=I[n]||new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(I[n]=i);i.onerror=()=>no(new Error("cannot load "+n));i.src=n});
 const tex=(i,flat)=>{const t=new THREE.Texture(i);if(flat){t.generateMipmaps=false;t.minFilter=THREE.LinearFilter}else t.anisotropy=8;t.needsUpdate=true;return t};
 await Promise.all([...D.files.map(img)]);const F={};D.media.forEach((m,k)=>F[k]=tex(I[m.file],true));
 const st=new THREE.Scene(),cam=new THREE.PerspectiveCamera(FOV,W/H,.1,400);
 // ---- place: sky, floating pieces of the clip's own footage, dust ----
 const v3=a=>`vec3(${a.map(x=>x.toFixed(3)).join()})`,S=D.sky,sky=new THREE.Mesh(new THREE.SphereGeometry(150,40,28),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,uniforms:{k:{value:0},t:{value:0}},vertexShader:"varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader:`varying vec3 p;uniform float k,t;${NOISE}void main(){float y=p.y*1.9+.45,c=n(p.xy*vec2(3.,6.)+vec2(t*.02,0.))*.55+n(p.xy*vec2(8.,15.)-vec2(t*.03,0.))*.3+n(p.xy*vec2(19.,34.))*.15;
  vec3 a=mix(${v3(S[0])},${v3(S[1])},y),b=mix(${v3(S[2])},${v3(S[3])},y),d=mix(${v3(S[4])},${v3(S[5])},y);vec3 s=k<.5?mix(a,b,k*2.):mix(b,d,k*2.-1.);float cl=smoothstep(.46,.72,c);s=mix(s,s*1.35+vec3(.10,.07,.09)*(.5+k),cl*.75);
  vec2 sg=p.xy*130.,si=floor(sg);float st=step(.988,h(si))*(1.-smoothstep(.05,.30+.12*h(si+3.),length(fract(sg)-.5)))*(1.-k)*(1.-cl)*(.6+.4*sin(t*3.+p.x*90.));gl_FragColor=vec4(s+st*${D.stars.toFixed(2)},1.);}`}));sky.renderOrder=-50;
 const du=dust(120,[22,26,22,-10],"#cfe0ff",.13);st.add(sky,du);
 const mesh=(k,h,o={})=>{const m=D.media[k],f=foot(F[k],{grid:m.grid,asp:m.asp,h,rad:0,hi:m.n-1,...o});f.play=(t,a)=>{f.U.f.value=cl((t-a)/m.dur)*(m.n-1)};f.k=k;return f};
 const far=D.far.length?[...Array(9)].map((_,i)=>{const m=mesh(D.far[i%D.far.length],4.6,{rad:.08});m.renderOrder=-20+i;m.o=[(i%3-1)*8.5+rnd()*3,(Math.floor(i/3)-1)*8+rnd()*3,-19-rnd()*9,rnd()*50];st.add(m);return m}):[];
 let back=null;if(D.backdrop){const i=I[D.backdrop],a=i.width/i.height,h=Math.max(30,30*.5625/a);back=new THREE.Mesh(new THREE.PlaneGeometry(h*a,h),new THREE.MeshBasicMaterial({map:tex(i),transparent:true,depthWrite:false,color:"#b9bfd8"}));back.position.z=-9;back.renderOrder=-8;st.add(back)}
 const who={};for(const n in D.cast){const c=D.cast[n],m=paint(c.face,tex(I[c.pic]),tex(I[c.depth]),tex(I[c.mouths],true));m.renderOrder=20;st.add(m);who[n]=m}
 // ---- props ----
 const art=(p,draw,h,o={})=>{const i=I[p.pic],w=h*i.width/i.height;return panel(w,h,Math.max(i.height,900)/h,(x,a,b,q)=>{x.imageSmoothingQuality="high";x.drawImage(i,0,0,a,b);draw&&draw(x,a,b,q)},{solid:false})};
 const lettered=(p,x,w,h,q)=>{const s=p.spec,rows=(p.text||[]);if(!rows.length)return;x.save();let[a,b,c,d]=s.text||[0,0,1,1];
  if(s.matrix){const m=s.matrix;x.transform(m[0]*w/400,m[1]*h/400,m[2]*w/260,m[3]*h/260,m[4]*w,m[5]*h);[a,b,c,d]=[22,0,356,260]}else{[a,b,c,d]=[a*w,b*h,c*w,d*h]}
  if(s.label){rr(x,a,b,c,d,22,"#fff6df",INK,7);a+=c*.05;c*=.9}
  const f=s.font||"Small",px=fit(x,rows,f,c,d,h*(s.max||.2)),lh=px*1.38,al=s.align||"center";let n=rows.map(r=>gr(r).length),tot=n.reduce((u,v)=>u+v,0),left=Math.ceil((q.p??1)*tot),y=s.top?b+px*1.05:b+(d-lh*rows.length)/2+px*1.02;
  rows.forEach((r,i)=>{const k=Math.min(n[i],Math.max(0,left));left-=n[i];const t=gr(r).slice(0,k).join(""),X=al=="left"?a:a+c/2;if(s.stroke){x.font=`${px}px ${f}`;x.textAlign=al;x.lineJoin="round";x.lineWidth=px*.16;x.strokeStyle=INK;x.strokeText(t,X,y)}say(x,t,X,y,px,(s.ink&&(Array.isArray(s.ink)?s.ink[i%s.ink.length]:s.ink))||"#2b2f5a",f,al);y+=lh});x.restore()};
 const clock=(x,w,h,q)=>{x.lineCap="round";const l=(a,r0,r1,lw,c)=>{x.strokeStyle=c;x.lineWidth=lw;x.beginPath();x.moveTo(w/2+Math.sin(a)*r0,h/2-Math.cos(a)*r0);x.lineTo(w/2+Math.sin(a)*r1,h/2-Math.cos(a)*r1);x.stroke()};for(let i=0;i<12;i++)l(i*Math.PI/6,w*(i%3?.335:.30),w*.36,i%3?8:15,INK);const a=q.a*Math.PI*2;l(a/12,0,w*.20,34,INK);l(a/12,0,w*.195,16,"#4a5fb0");l(a,0,w*.30,28,INK);l(a,0,w*.295,12,"#e5484d");x.fillStyle=INK;x.beginPath();x.arc(w/2,h/2,24,0,7);x.fill()};
 const mark=(x,w,h,ok)=>{x.fillStyle=ok?"#35c48d":"#e5484d";x.strokeStyle=INK;x.lineWidth=w*.05;x.beginPath();x.arc(w/2,w/2,w*.45,0,7);x.fill();x.stroke();x.strokeStyle="#fff";x.lineWidth=w*.11;x.lineCap=x.lineJoin="round";x.beginPath();if(ok){x.moveTo(w*.29,w*.53);x.lineTo(w*.44,w*.67);x.lineTo(w*.72,w*.35)}else{x.moveTo(w*.34,w*.34);x.lineTo(w*.66,w*.66);x.moveTo(w*.66,w*.34);x.lineTo(w*.34,w*.66)}x.stroke()};
 const make=p=>{let g;const n=p.name,h=p.h,a=p.t;
  if(n=="photo"){const m=mesh(p.media[0],h,{rad:.04,edge:1});g=G(m);g.tick=t=>m.play(t,a)}
  else if(n=="ok"||n=="no"){g=G(panel(h,h,200,(x,w,z)=>mark(x,w,z,n=="ok"),{solid:false}))}
  else if(n=="wave"){const m=panel(h*2,h,110,(x,w,z,q)=>{for(let i=0;i<19;i++){const d=Math.abs(i-9),b=z*(.10+(.30+.75*(q.v||0))*Math.abs(Math.sin(i*1.9+(q.t||0)*9))*(1-d*.05));rr(x,w*(.03+i*.0505),z/2-b/2,w*.034,b,14,i%2?"#7fd8f5":"#ffd166",INK,5)}},{solid:false});g=G(m);g.tick=t=>m.set({v:Math.round(mouth(t)*20)/20,t:Math.round(t*24)/24})}
  else if(n=="scissors"){const s1=art({pic:p.pic},0,h),s2=art({pic:p.pic2},0,h);g=G(s1,s2);g.tick=t=>{const k=[0,1,2].reduce((s,i)=>s+Math.max(0,1-Math.abs(t-a-.45-i*.32)/.13),0);s1.rotation.z=-.27*k;s2.rotation.z=.27*k}}
  else{const m=art(p,(x,w,z,q)=>{if(n=="clock")clock(x,w,z,q);else lettered(p,x,w,z,q)},h),w=h*I[p.pic].width/I[p.pic].height;g=G(m);const M=(p.spec.media||[]).slice(0,p.media.length).map((r,i)=>{const f=mesh(p.media[i],r[3]*h,{rad:.04});put(f,(r[0]+r[2]/2-.5)*w,(.5-r[1]-r[3]/2)*h,.02);g.add(f);return f});
   const T=p.spec.typed&&p.text.length,hm=(p.text[0]||"3:00").split(":").map(Number),goal=hm[0]%12+(hm[1]||0)/60;
   g.tick=t=>{M.forEach(f=>f.play(t,a));if(n=="clock")m.set({a:Math.round((goal-3*(1-io(a,a+1.2,t)))*720)/720+12});else if(T){const k=cl((t-a-.15)/p.type);m.set({p:Math.round(k*100)/100});m.position.y=k>0&&k<1?-.035*Math.abs(Math.sin(t*28)):0}}}
  g.p=p;let r=p.order;g.traverse(m=>{if(m.isMesh)m.renderOrder=r+=.1});g.visible=false;st.add(g);return g};
 const P=D.props.map(make);
 const place=(g,t)=>{const p=g.p,l=t-p.t+.1,q=spring(l,1.6,5),e=1-Math.min(1,q),o=p.last?0:io(p.end-.2,p.end+.06,t);g.visible=l>0&&o<1;if(!g.visible)return;g.tick&&g.tick(t);const z=p.i%2?-1:1;let x=p.x,y=p.y+.13*Math.sin(t*1.5+p.i),r=p.tilt+.018*Math.sin(t*1.4+p.i*2),s=.94+.06*Math.min(1.1,q);
  if(p.motion=="drop"){y+=e*8;r-=z*.45*e}else if(p.motion=="fly"){x+=z*-9*e;r+=z*.6*e}else if(p.motion=="rise"){y-=e*7;r+=z*.25*e}else s=.001+q*.98;g.position.set(x,y+o*1.2,.4+.05*p.i);g.rotation.z=r;g.scale.setScalar(s*(1-o*.9))};
 // ---- full-screen pictures ----
 const full={};D.shots.forEach((s,i)=>{if(s.kind=="full"){const m=mesh(s.media,21.4);m.renderOrder=-6;st.add(m);full[i]=m}});
 const shade=new THREE.Mesh(new THREE.PlaneGeometry(14,9),new THREE.ShaderMaterial({transparent:true,depthWrite:false,vertexShader:"varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",fragmentShader:"varying vec2 u;void main(){gl_FragColor=vec4(.03,.02,.10,.55*smoothstep(0.,.9,u.y));}"}));put(shade,0,7,.05);shade.renderOrder=-5;st.add(shade);
 const shot=(i,t)=>{const s=D.shots[i],l=t-s.t+.3,k=D.shots.length>1?i/(D.shots.length-1):0,T=s.end-s.t+.6,c=cl(l/T,0,1.2),d=i%2?1:-1;sky.material.uniforms.k.value=k;sky.material.uniforms.t.value=t;du.tick(t);
  const stu=s.kind=="host",close=s.kind=="close",fl=s.kind=="full";for(const j in full)full[j].visible=+j==i;shade.visible=fl;if(back)back.visible=!fl;
  for(const m of far){const[x,y,z,p]=m.o;m.visible=stu&&!back;m.position.set(x+Math.sin(t*.22+p)*1.1-l*.12,y+Math.cos(t*.19+p),z);m.rotation.set(.1*Math.sin(p),.28*Math.sin(t*.2+p),.06*Math.sin(p*2));const q=D.media[m.k];m.U.f.value=Math.abs((t*.35+p)%2-1)*(q.n-1);m.U.op.value=.36}
  for(const n in who)who[n].visible=n==s.who;const nk=who[s.who];
  if(nk){const f=D.cast[s.who].face,z=s.flip?-1:1,e=Math.exp(-l*5);let a=s.small?.46:close?1.5:s.lay==1?.6:s.lay==2?.98:s.props?.8:.98,x=s.small?3.1*z:close?0:s.lay==1?2.1*z:s.props?-1.05*z:0,y=-9.6+9.6*a-.25-(s.lay==2?1.7:0)-1.2*e;if(close){const hy=(.5-(f.neck[1]-.36*f.head)/1344)*19.2;y=-.8-hy*a;x=-(f.neck[0]/756-.5)*10.8*a*z}nk.scale.set(z*a,a,a);nk.position.set(x,y,s.small?1:0);nk.U.key.value.set(k<.6?"#9cc8ff":"#ffd9b0");nk.U.amb.value.set(k<.5?"#c3c9ee":"#dcd0e2");nk.act(t,s.talk,i*.7)}
  for(const g of P){if(g.p.shot==i)place(g,t);else g.visible=false}
  if(fl){const m=full[i];m.play(t,s.t);m.position.set(0,0,0);return[d*(.35-.7*c),.2,D0-.3-c*1.6,d*.1*(1-c),.1,0,d*.006*(1-2*c)]}
  return close?[d*(.5-c),.3,D0-1.2-c*1.3,0,0,0,d*.012*(1-2*c)]:[d*(1.0-Math.min(1.6,l*.36)),.35+.08*l,D0-.8-Math.min(1.8,l*.38),d*.12,.2,0,d*(.018-Math.min(.03,l*.006))]};
 // ---- cutting, lettering, grade ----
 const rt=()=>{const r=new THREE.WebGLRenderTarget(W,H,{type:THREE.HalfFloatType,samples:4});r.texture.wrapS=r.texture.wrapT=THREE.MirroredRepeatWrapping;return r},rA=rt(),rB=rt();
 const take=(i,t,r)=>{const[x,y,z,a,b,c,ro]=shot(i,t),j=.045;cam.position.set(x+j*(Math.sin(t*1.7)+.5*Math.sin(t*3.1)),y+j*(Math.sin(t*1.3+2)+.5*Math.sin(t*2.7)),z);cam.up.set(Math.sin(ro),Math.cos(ro),0);cam.lookAt(a,b,c);R.setRenderTarget(r);R.setClearColor("#05071c",1);R.clear();R.render(st,cam);R.setRenderTarget(null)};
 const vs="varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}",mx=new ShaderPass({uniforms:{tDiffuse:{value:null},A:{value:null},B:{value:null},k:{value:0},oa:{value:new THREE.Vector2()},ob:{value:new THREE.Vector2()},va:{value:new THREE.Vector2()},za:{value:1},zb:{value:1},zv:{value:0}},vertexShader:vs,
  fragmentShader:`uniform sampler2D A,B;uniform float k,za,zb,zv;uniform vec2 oa,ob,va;varying vec2 u;void main(){vec3 c=vec3(0.);bool mv=dot(va,va)>1e-7||zv>1e-4;int N=mv?18:1;for(int i=0;i<18;i++){if(i>=N)break;float s=mv?(float(i)/17.-.5):0.;vec2 d=u-.5,q=d*(1.+zv*s)+va*s;vec3 a=k<1.?texture2D(A,q*za+.5+oa).rgb:vec3(0.),b=k>0.?texture2D(B,q*zb+.5+ob).rgb:vec3(0.);c+=mix(a,b,k);}gl_FragColor=vec4(c/float(N),1.);}`});
 const ov=new THREE.Scene(),oc=new THREE.PerspectiveCamera(30,W/H,.1,50),hh=8*Math.tan(15*Math.PI/180),hw=hh*W/H;oc.position.z=8;const tp=new RenderPass(ov,oc);tp.clear=false;tp.clearDepth=true;
 const bl=new UnrealBloomPass(new THREE.Vector2(W/2,H/2),.2,.7,.88),fin=new ShaderPass({uniforms:{tDiffuse:{value:null},t:{value:0},black:{value:0}},vertexShader:vs,
  fragmentShader:`uniform sampler2D tDiffuse;uniform float t,black;varying vec2 u;${NOISE}void main(){vec2 d=u-.5;vec3 c=max(texture2D(tDiffuse,u).rgb,0.);c=mix(c,1.-exp(-(c-.78)*4.)*.22,step(.78,c));c=clamp(c,0.,1.);float L=dot(c,vec3(.3,.59,.11));c=mix(vec3(L),c,1.08);c+=vec3(-.006,.002,.022)*(1.-smoothstep(0.,.5,L));c=mix(c,c*c*(3.-2.*c),.22)*mix(vec3(1.),vec3(1.,.98,.94),smoothstep(.5,1.,L));c*=1.-.30*smoothstep(.5,1.05,length(d*vec2(.95,1.15))*1.35);c+=(h(u*vec2(1080.,1920.)+fract(t*7.13)*97.)-.5)*.022;gl_FragColor=vec4(clamp(c,0.,1.)*(1.-black),1.);}`});
 const comp=new EffectComposer(R,new THREE.WebGLRenderTarget(W,H,{type:THREE.HalfFloatType}));[mx,tp,bl,fin].forEach(p=>comp.addPass(p));
 const em={big:.155,cool:.155,small:.105,hand:.115};let y=0;const ws=D.words.map((q,n)=>{const m=word(q.s,q.sty);ov.add(m);const r=m.userData.h,w=Math.min(.86,em[q.sty]*1.22/r),hn=w*1080*r/960;if(q.top)y=.885;const o={...q,n,m,w,y:y-hn/2};y-=hn+.012;return o});
 const letters=t=>{for(const q of ws){const l=t-q.a,o=ss(q.b-.16,q.b+.04,t);q.m.visible=l>0&&o<1;if(!q.m.visible)continue;const big=q.sty=="big"||q.sty=="cool",s=big?1+1.1*Math.exp(-l*13)*Math.cos(l*16):.7+.3*spring(l,2.2,8),dy=big?0:-.05*Math.exp(-l*9);q.m.material.opacity=ss(0,.09,l)*(1-o);q.m.scale.setScalar(q.w*2*hw*s*Math.min(1.05,1+.018*l)*(1+.1*o));q.m.position.set(0,(q.y+dy+.05*o)*hh+.012*Math.sin(t*1.7+q.n),0);q.m.rotation.set(big?0:-.9*Math.exp(-l*9),.07*Math.sin(t*.9+q.n),(q.n%2?-1:1)*.016)}};
 const DIR={left:[1,0],right:[-1,0],up:[0,-1],down:[0,1]},C=D.shots;
 return t=>{let i=0;while(i+1<C.length&&t>=C[i+1].t)i++;let a=i,b=-1;if(i+1<C.length&&t>C[i+1].t-C[i+1].len)b=i+1;else if(i>0&&t<C[i].t+C[i].len){b=i;a=i-1}
  const u=mx.uniforms;u.A.value=rA.texture;u.B.value=rB.texture;u.oa.value.set(0,0);u.ob.value.set(0,0);u.va.value.set(0,0);u.za.value=u.zb.value=1;u.zv.value=0;u.k.value=0;
  if(b>=0){const c=C[b],p=(t-c.t+c.len)/(2*c.len),ea=Math.pow(cl(p),3)*4,eb=Math.pow(1-p,3)*4,sp=(p<.5?p*p:(1-p)*(1-p))*4;u.k.value=c.tr=="fade"?ss(0,1,p):ss(.42,.58,p);if(u.k.value<1)take(a,t,rA);if(u.k.value>0)take(b,t,rB);
   if(c.tr=="in"){u.za.value=1/(1+ea*1.6);u.zb.value=1+eb*.9;u.zv.value=sp*.42}else if(c.tr!="fade"){const d=DIR[c.tr];u.oa.value.set(d[0]*ea,d[1]*ea).multiplyScalar(.9);u.ob.value.set(-d[0]*eb,-d[1]*eb).multiplyScalar(.9);u.va.value.set(d[0],d[1]).multiplyScalar(sp*.26)}}
  else take(i,t,rA);
  for(const k in F){const m=D.media[k];if(!m.far&&(t<m.from-1||t>m.to+1)&&F[k].live){F[k].dispose();F[k].live=0}else F[k].live=1}
  letters(t);fin.uniforms.t.value=t;fin.uniforms.black.value=Math.max(1-ss(0,.35,t),ss(D.dur-.55,D.dur-.05,t));comp.render()};
}
