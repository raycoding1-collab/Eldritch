// Real-time version of the Cycles scene. Two families of light (oil lamp, moon) were path-traced separately and are stored on the
// geometry; the shader adds them back together, so the lamp can gutter while every shadow stays ray-traced.
import * as THREE from './lib/three.module.min.js';
import { OrbitControls } from './lib/OrbitControls.js';
const $ = s => document.querySelector(s), canvas = $('#c'), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const small = matchMedia('(pointer:coarse)').matches || Math.min(screen.width, screen.height) < 700, Q = new URLSearchParams(location.search);
const b2t = (x, y, z) => new THREE.Vector3(x, z, -y);           // Blender axes -> three.js axes

addEventListener('unhandledrejection', () => fail());

/* ---------- loading, with real progress ---------- */
let got = 0, need = 1; const tell = () => { const p = Math.min(got / need, 1); $('#line b').style.width = p * 100 + '%'; $('#msg').textContent = `${Math.round(p * 100)}% of ${(need / 1e6).toFixed(0)} MB`; };
async function bytes(url) { const r = await fetch(url); if (!r.ok) throw Error(url + ' ' + r.status); if (!r.body) { const b = await r.arrayBuffer(); got += b.byteLength; tell(); return b; }
  const rd = r.body.getReader(), out = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; out.push(value); n += value.length; got += value.length; tell(); } const u = new Uint8Array(n); let k = 0; for (const c of out) { u.set(c, k); k += c.length; } return u.buffer; }
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' }); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping; renderer.autoClear = false;
function fail() { $('#msg').textContent = 'The room did not load. Reload the page to try again.'; } addEventListener('error', fail);
const man = JSON.parse(new TextDecoder().decode(await bytes('data/scene.json'))); need = man.total; tell();
async function tex(name, srgb) {
  const buf = await bytes(`data/${name}.jpg`), size = man.tex[name], lim = small ? 2048 : 8192, o = { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }; if (name !== 'env' && size > lim) o.resizeWidth = o.resizeHeight = lim, o.resizeQuality = 'high';
  const bmp = await createImageBitmap(new Blob([buf], { type: 'image/jpeg' }), o), t = new THREE.Texture(bmp); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = name.endsWith('col') ? 8 : 4; t.generateMipmaps = name !== 'env'; t.minFilter = name === 'env' ? THREE.LinearFilter : THREE.LinearMipmapLinearFilter; if (name === 'env') t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; return t; }
const names = Object.keys(man.tex), T = {}; const geometry = async () => { const parts = (await Promise.all([1, 2].map(k => bytes(`data/geometry_${k}.json`)))).flatMap(b => JSON.parse(new TextDecoder().decode(b))), u = new Uint8Array(man.bytes); let k = 0; for (const p of parts) { const s = atob(p); for (let i = 0; i < s.length; i++) u[k++] = s.charCodeAt(i); } return u.buffer; };
const [bin] = await Promise.all([geometry(), ...names.map(async n => { T[n] = await tex(n, n.endsWith('_col')); })]);

/* ---------- materials ---------- */
const LAMP = b2t(-1.55, 1.08, .77), MOON = b2t(4.7, 3.65, 1.5), U = {
  uLamp: { value: 1 }, uMoon: { value: .8 }, uPlain: { value: 0 }, uT: { value: 0 }, uHead: { value: new THREE.Matrix4() }, uBreath: { value: 0 }, uLampP: { value: LAMP }, uMoonP: { value: MOON }, uEnv: { value: T.env }, uDil: { value: 1 }, uGaze: { value: new THREE.Vector3() } };
const VS = `precision highp float; precision highp int;
in vec4 position; in vec4 normal; in vec2 uv; in vec4 lamp; in vec4 moon; in vec4 alb;
uniform mat4 modelMatrix,viewMatrix,projectionMatrix,uHead; uniform vec3 uLo,uSz; uniform float uLm,uMm,uBreath,uGam;
out vec3 vP,vN,vL,vM,vQ; out vec2 vU; out vec4 vA;
void main(){ vec3 p=position.xyz*uSz+uLo; vec3 n=normalize(normal.xyz); vQ=p; vec4 w=modelMatrix*vec4(p,1.); n=mat3(modelMatrix)*n; w.xyz+=n*max(normal.w,0.)*uBreath;
 vec4 h=uHead*w; w=mix(w,h,position.w); n=mix(n,mat3(uHead)*n,position.w); vP=w.xyz; vN=n; vU=vec2(uv.x,1.-uv.y); vA=vec4(pow(alb.rgb,vec3(2.2)),alb.a);
 vL=pow(lamp.rgb,vec3(uGam))*uLm; vM=pow(moon.rgb,vec3(uGam))*uMm; gl_Position=projectionMatrix*viewMatrix*w; }`;
const FS = `precision highp float; precision highp int; precision highp sampler2D;
in vec3 vP,vN,vL,vM,vQ; in vec2 vU; in vec4 vA; out vec4 o;
uniform vec3 cameraPosition,uLampP,uMoonP,uAlb,uGaze; uniform float uLamp,uMoon,uPlain,uT,uRough,uCoat,uMetal,uGam,uLm,uMm,uBump,uDil; uniform sampler2D tC,tO,tN,tL,tM,uEnv;
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p*=2.03;a*=.5;}return s;}
vec3 env(vec3 d,float r){ vec2 q=vec2(atan(d.x,-d.z)/6.2831853+.5,acos(clamp(d.y,-1.,1.))/3.14159265); float l=clamp(r,0.,1.)*5.,a=floor(l),b=min(a+1.,5.); q.y=clamp(q.y,.004,.996);
 vec3 x=texture(uEnv,vec2(q.x,(q.y+a)/6.)).rgb,y=texture(uEnv,vec2(q.x,(q.y+b)/6.)).rgb; return pow(mix(x,y,l-a),vec3(uGam))*6.; }
float ggx(vec3 N,vec3 V,vec3 L,float r,float f0){ vec3 H=normalize(L+V); float nl=max(dot(N,L),0.),nv=max(dot(N,V),1e-3),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.),a=max(r*r,.0025),a2=a*a,d=nh*nh*(a2-1.)+1.; float D=a2/(3.14159*d*d),k=a*.5; float G=1./((nl*(1.-k)+k)*(nv*(1.-k)+k)*4.); return D*G*(f0+(1.-f0)*pow(1.-vh,5.))*nl; }
void main(){ vec3 V=normalize(cameraPosition-vP),Ng=normalize(vN); if(dot(Ng,V)<0.) Ng=-Ng; vec3 N=Ng; vec3 al=uAlb; float r=uRough,m=uMetal,ct=uCoat; vec3 El=vL,Em=vM;
#ifdef VALB
 al=vA.rgb;
#endif
#ifdef CLOTH
 if(vA.a<.5) discard; o=vec4(al*(vL*uLamp+vM*uMoon)*(1.-uPlain)+al*uPlain*.5,1.); return;
#endif
#ifdef PANE
 float g=smoothstep(.40,.62,fbm(vP*vec3(5.)+3.)),s=smoothstep(.45,.7,fbm(vP*vec3(9.,2.2,9.))); o=vec4(vec3(.42,.60,1.)*(mix(.012,.62,g)+s*.10)*uMoon,1.); return;
#endif
#ifdef SHADE
 float gl=.55+.45*fbm(vP*vec3(9.)); o=vec4(mix(vec3(1.,.42,.12),vec3(1.,.62,.28),gl)*1.7*gl*uLamp+vec3(.02,.013,.008),1.); return;
#endif
#ifdef MAPS
 al=texture(tC,vU).rgb;
 #ifdef ORM
  vec3 q=texture(tO,vU).rgb; r=q.r; m=q.g; ct=q.b;
 #endif
 #ifdef NRM
  vec3 t=texture(tN,vU).xyz*2.-1.; t.xy*=uBump; vec3 e=vP-cameraPosition,q0=dFdx(e),q1=dFdy(e); vec2 s0=dFdx(vU),s1=dFdy(vU); s0.y=-s0.y; s1.y=-s1.y; vec3 a=cross(q1,Ng),b=cross(Ng,q0),Tn=a*s0.x+b*s1.x,Bn=a*s0.y+b*s1.y; float dd=max(dot(Tn,Tn),dot(Bn,Bn)),sc=dd==0.?0.:inversesqrt(dd); N=normalize(Tn*t.x*sc+Bn*t.y*sc+Ng*max(t.z,.15));
 #endif
#endif
#ifdef LM
 El=pow(texture(tL,vU).rgb,vec3(uGam))*uLm; Em=pow(texture(tM,vU).rgb,vec3(uGam))*uMm;
#endif
#ifdef LM
 Em*=1.+4.*smoothstep(-4.45,-5.2,vP.z);   // painted hall walls shine at grazing angles, which a diffuse bake cannot hold
#endif
#ifdef EYE
 vec2 p=vU-.5; float R=length(p)/.48; float k=mix(uDil,1.,smoothstep(.02,.44,R)); al=texture(tC,.5+p/mix(1.,k,step(R,.46))).rgb; r=mix(.05,.12,smoothstep(.44,.5,R)); ct=0.; El*=1.25;
#endif
 vec3 Ll=uLampP-vP; float dl=length(Ll); Ll/=dl; vec3 Lm=uMoonP-vP; float dm=length(Lm); Lm/=dm;
 float wl=clamp((max(dot(N,Ll),0.)+.22)/(max(dot(Ng,Ll),0.)+.22),.25,2.4), wm=clamp((max(dot(N,Lm),0.)+.22)/(max(dot(Ng,Lm),0.)+.22),.25,2.4), ao=clamp(1.-(1.-dot(N,Ng))*1.6,.35,1.);
 vec3 lc=vec3(1.,.70,.43),mc=vec3(.50,.68,1.); float il=1.976/(dl*dl),im=149./(dm*dm)*max(dot(-Lm,normalize(vec3(-1.,-.01,-.02))),0.);
 float sl=clamp(lum(El)/(il*lum(lc)*(max(dot(Ng,Ll),0.)*.85+.12)),0.,1.), sm=clamp(lum(Em)/(im*lum(mc)*(max(dot(Ng,Lm),0.)*.85+.12)),0.,1.); sl*=sl; sm*=sm;
#ifdef WET
 N=normalize(N+(vec3(fbm(vQ*160.),fbm(vQ*160.+7.),fbm(vQ*160.+13.))-.48)*WET);
#endif
 vec3 E=El*wl*uLamp+Em*wm*uMoon; E=mix(E,vec3(1.)*(.16+.26*(N.y*.5+.5)+.62*max(dot(N,normalize(V+vec3(-.5,.7,.1))),0.)),uPlain);
 float occ=clamp(lum(El*uLamp+Em*uMoon)*7.,.04,1.)*ao; occ=mix(occ,ao*.6,uPlain); float f0=mix(.045,lum(al),m); vec3 F=mix(vec3(f0),al,m); float fr=pow(1.-max(dot(N,V),0.),5.)*(1.-r);
 vec3 c=al*(1.-m)*E*ao; vec3 Rf=reflect(-V,N); 
 c+=(lc*il*uLamp*sl*ggx(N,V,Ll,r,f0)+mc*im*uMoon*sm*ggx(N,V,Lm,max(r,.09),f0))*3.14159*(1.-uPlain*.8)*mix(vec3(1.),al/max(lum(al),.02),m);
 c+=env(Rf,r)*(F+(1.-F)*fr)*occ;
 if(ct>0.01){ c+=ct*(lc*il*uLamp*sl*ggx(N,V,Ll,.14,.04)+mc*im*uMoon*sm*ggx(N,V,Lm,.16,.04))*3.14159*(1.-uPlain*.8)+ct*env(Rf,.12)*(.04+.96*pow(1.-max(dot(N,V),0.),5.))*occ; }
#ifdef EYE
 vec3 Kl=normalize(vec3(-.55,.62,.75)); c+=vec3(1.,.86,.7)*uLamp*ggx(N,V,Kl,.075,.05)*.55+vec3(.5,.68,1.)*uMoon*ggx(N,V,normalize(vec3(.8,.35,.6)),.11,.05)*.22;
#endif
#ifdef SPIT
 float a2=.10+.8*fr; o=vec4(c+vec3(0.),a2); o.rgb=c; return;
#endif
 float mist=1.-exp(-distance(cameraPosition,vP)*.022); c+=mist*(vec3(.050,.032,.018)*uLamp*exp(-dl*.7)+vec3(.010,.015,.022)*uMoon)*(1.-uPlain);
 o=vec4(c,1.); }`;
const scene = new THREE.Scene(), creature = new THREE.Group(), room = new THREE.Group(); scene.add(creature, room); const M = {}, GL = { name: 0 };
function mesh(name, opt = {}) {
  const m = man.meshes[name]; if (!m) return; const g = new THREE.BufferGeometry(), A = (C, o, n, k, norm) => new THREE.BufferAttribute(new C(bin, o, n * k), k, norm);
  g.setAttribute('position', A(Uint16Array, m.pos, m.nv, 4, true)); g.setAttribute('normal', A(Int8Array, m.nrm, m.nv, 4, true)); g.setIndex(A(Uint32Array, m.idx, m.ni, 1, false)); if (m.uv) g.setAttribute('uv', A(Uint16Array, m.uv, m.nv, 2, true)); if (m.LAMP) g.setAttribute('lamp', A(Uint16Array, m.LAMP.o, m.nv, 4, true)); if (m.MOON) g.setAttribute('moon', A(Uint16Array, m.MOON.o, m.nv, 4, true)); if (m.alb) g.setAttribute('alb', A(Uint8Array, m.alb, m.nv, 4, true));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e3); const d = { ...opt.def }, u = { ...U, uGam: { value: man.gamma }, uLo: { value: new THREE.Vector3(...m.lo) }, uSz: { value: new THREE.Vector3(...m.hi).sub(new THREE.Vector3(...m.lo)) }, uLm: { value: m.LAMP?.mx || 1 }, uMm: { value: m.MOON?.mx || 1 }, uAlb: { value: new THREE.Color(...(opt.alb || [.5, .5, .5])) }, uRough: { value: opt.r ?? .6 }, uCoat: { value: opt.coat || 0 }, uMetal: { value: 0 }, uBump: { value: opt.bump ?? 1 } };
  if (opt.set) { d.MAPS = 1; u.tC = { value: T[opt.set + '_col'] }; if (T[opt.set + '_orm']) { d.ORM = 1; u.tO = { value: T[opt.set + '_orm'] }; } if (T[opt.set + '_nrm']) { d.NRM = 1; u.tN = { value: T[opt.set + '_nrm'] }; } if (T[opt.set + '_LAMP']) { d.LM = 1; u.tL = { value: T[opt.set + '_LAMP'] }; u.tM = { value: T[opt.set + '_MOON'] }; u.uLm.value = man.light[opt.set + '_LAMP'] || 0; u.uMm.value = man.light[opt.set + '_MOON'] || 0; } }
  if (m.alb && !opt.set) d.VALB = 1; const mt = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: u, defines: d, side: THREE.DoubleSide, transparent: !!opt.blend, depthWrite: !opt.blend }); if (opt.blend) { mt.blending = THREE.CustomBlending; mt.blendSrc = THREE.OneFactor; mt.blendDst = THREE.OneMinusSrcAlphaFactor; }
  const o = new THREE.Mesh(g, mt); o.name = name; o.frustumCulled = false; if (m.mat) { o.matrixAutoUpdate = false; o.matrix.fromArray(m.mat); } (opt.room ? room : creature).add(o); return M[name] = o;
}
mesh('head', { set: 'head' }); mesh('body', { set: 'body' }); mesh('rear', { set: 'rear' }); mesh('mem', { r: .26, coat: .7, def: { WET: '.55' } }); mesh('teeth', { r: .22, coat: .5 }); mesh('hair', { alb: [.012, .009, .008], r: .3, coat: .3 }); mesh('roots', { r: .26, coat: .5 }); mesh('eye', { set: 'eye', def: { EYE: 1 } });
mesh('shell', { set: 'shell', room: 1 }); mesh('props', { set: 'props', room: 1 }); mesh('blanket', { set: 'blanket', room: 1, r: .95 }); for (const k of [0, 1]) mesh('curtain' + k, { room: 1, def: { CLOTH: 1 } }); mesh('pane', { room: 1, def: { PANE: 1 } }); mesh('lamp_shade', { room: 1, def: { SHADE: 1 } }); mesh('sal', { r: .04, alb: [0, 0, 0], blend: 1, def: { SPIT: 1 } });

/* ---------- dust in the lamp light ---------- */
{ const n = 420, p = new Float32Array(n * 3), s = new Float32Array(n); for (let i = 0; i < n; i++) { p[i * 3] = -1.8 + Math.random() * 3.6; p[i * 3 + 1] = .2 + Math.random() * 2.2; p[i * 3 + 2] = -4 + Math.random() * 4.3; s[i] = Math.random(); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('s', new THREE.BufferAttribute(s, 1));
  const m = new THREE.ShaderMaterial({ uniforms: { ...U, uH: { value: 900 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: `attribute float s; uniform float uT,uH,uLamp,uMoon; uniform vec3 uLampP; varying vec3 c; void main(){ vec3 p=position; float t=uT*.05; p+=vec3(sin(t*1.3+s*40.),sin(t+s*90.)*.6-0.,cos(t*.9+s*70.))*.12; float d=distance(p,uLampP); float beam=smoothstep(.55,.1,abs(p.z+2.85+(1.9-p.x)*.18))*smoothstep(.75,.2,abs(p.y-1.45+(1.9-p.x)*.05)); c=vec3(1.,.66,.36)*uLamp*.30/(.25+d*d)+vec3(.45,.65,1.)*uMoon*beam*.34; vec4 v=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*v; gl_PointSize=clamp(uH*(.0016+.0022*s)/-v.z,1.,14.); c*=smoothstep(.25,.8,-v.z)*(.3+.7*s); }`, fragmentShader: `varying vec3 c; uniform float uPlain; void main(){ float r=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(c*smoothstep(1.,.1,r)*.35*(1.-uPlain),1.); }` });
  const o = new THREE.Points(g, m); o.frustumCulled = false; scene.add(o); GL.dust = m; }

/* ---------- film: bloom, Blender's own AgX table, grain ---------- */
const lut = new THREE.Data3DTexture(new Uint8Array(bin, man.lut.o, man.lut.n ** 3 * 4), man.lut.n, man.lut.n, man.lut.n); lut.minFilter = lut.magFilter = THREE.LinearFilter; lut.unpackAlignment = 1; lut.needsUpdate = true;
const rt = (w, h, s = 0, d = false) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: s, depthBuffer: d }), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene().add(quad), qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false;
const pass = (f, u) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms: u, vertexShader: `in vec3 position; out vec2 u; void main(){u=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}`, fragmentShader: `precision highp float; precision highp sampler3D; in vec2 u; out vec4 o; ${f}` });
const down = pass(`uniform sampler2D t; uniform vec2 px; void main(){ vec3 c=vec3(0.); for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ float w=(x==0?2.:1.)*(y==0?2.:1.); c+=w*min(texture(t,u+vec2(x,y)*px).rgb,vec3(12.)); } o=vec4(c/16.,1.); }`, { t: { value: null }, px: { value: new THREE.Vector2() } });
const film = pass(`uniform sampler2D t,b0,b1,b2; uniform sampler3D l; uniform float n,a,b,ev,s,asp,fade; float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 void main(){ vec2 d=u-.5; float r2=dot(d*vec2(min(asp,1.7),1.),d*vec2(min(asp,1.7),1.)); vec2 k=d*r2*.0035; vec3 c=vec3(texture(t,u+k).r,texture(t,u).g,texture(t,u-k).b); vec3 g=texture(b0,u).rgb*.35+texture(b1,u).rgb*.4+texture(b2,u).rgb*.5; c=mix(c,g,.075); c*=exp2(ev)*mix(1.,.36,smoothstep(.10,.85,r2)); 
 vec3 x=(log2(max(c,0.)+exp2(a))-a)/(b-a); vec3 q=texture(l,clamp(x,0.,1.)*(n-1.)/n+.5/n).rgb; float L=dot(q,vec3(.3,.6,.1)); float g1=h(gl_FragCoord.xy+fract(s*7.13)*613.)+h(gl_FragCoord.xy+fract(s*3.71)*917.)-1.; q+=g1*mix(.030,.012,L); o=vec4(q*fade,1.); }`, { t: { value: null }, b0: { value: null }, b1: { value: null }, b2: { value: null }, l: { value: lut }, n: { value: man.lut.n }, a: { value: man.lut.a }, b: { value: man.lut.b }, ev: { value: 0 }, s: { value: 0 }, asp: { value: 1 }, fade: { value: 1 } });
let main, B = []; const cam = new THREE.PerspectiveCamera(50, 1, .02, 40); let scale = Q.get('dpr') ? +Q.get('dpr') : Math.min(devicePixelRatio, small ? 1.4 : 1.6);
function size() { const w = innerWidth, h = innerHeight; if (!w || !h) return; renderer.setPixelRatio(scale); renderer.setSize(w, h, false); const W = Math.round(w * scale), H = Math.round(h * scale); main?.dispose(); B.forEach(x => x.dispose()); main = rt(W, H, 4, true); B = [2, 4, 8, 16, 32].map(k => rt(Math.max(1, W / k | 0), Math.max(1, H / k | 0))); cam.aspect = w / h; film.uniforms.asp.value = cam.aspect; GL.dust.uniforms.uH.value = H; fov(); }
let base = 53; function fov() { const a = cam.aspect; cam.fov = a >= 1.35 ? base : Math.min(2 * Math.atan(Math.tan(base * Math.PI / 360) * Math.pow(1.35 / a, .55)) * 180 / Math.PI, 82); cam.updateProjectionMatrix(); }

/* ---------- viewpoints ---------- */
const VIEWS = { Bed: [[.03, -.06, 1.15], [.045, 2.0, 1.42], 53], Throat: [[.02, 1.28, 1.56], [.0, 1.86, 1.77], 38], Hand: [[-.28, .62, 1.12], [-.17, 1.70, .92], 40], Door: [[-.2, 1.9, 1.45], [-1.15, 4.3, 1.05], 58], Above: [[1.45, .35, 2.05], [-.35, 2.9, 1.1], 62] };
const ctl = new OrbitControls(cam, canvas); Object.assign(ctl, { enableDamping: true, dampingFactor: .06, rotateSpeed: -.32, zoomSpeed: .6, enablePan: false, minDistance: .16, maxDistance: 3.4, minPolarAngle: .35, maxPolarAngle: 2.5 });
let fly = null, view = 'Bed'; function go(n, snap) { view = n; const [p, t, f] = VIEWS[n]; fly = { p0: cam.position.clone(), t0: ctl.target.clone(), f0: base, p1: b2t(...p), t1: b2t(...t), f1: f, k: snap || calm ? 1 : 0 }; ctl.rotateSpeed = n === 'Bed' || n === 'Door' ? .26 : .42; mark(); }
const lo = new THREE.Vector3(-1.72, .14, -4.15), hi = new THREE.Vector3(1.72, 2.36, .42);

/* ---------- controls ---------- */
const st = { lamp: true, plain: false, sound: false }; const bar = $('#bar'); const btn = (t, f, id) => { const b = document.createElement('button'); b.textContent = t; b.id = id || 'v-' + t.toLowerCase(); b.onclick = f; bar.append(b); return b; };
const vb = Object.keys(VIEWS).map(n => btn(n, () => { go(n); history.replaceState?.(null, '', '#' + n.toLowerCase()); })); bar.append(document.createElement('i')); const bl = btn('Lamp', () => { st.lamp = !st.lamp; if (!st.lamp) step(); mark(); }, 'lamp'), bp = btn('Raise lights', () => { st.plain = !st.plain; mark(); }, 'plain'), bs = btn('Sound', () => { st.sound = !st.sound; sound(st.sound); mark(); }, 'sound');
function mark() { vb.forEach(b => b.setAttribute('aria-pressed', b.textContent === view)); bl.setAttribute('aria-pressed', st.lamp); bp.setAttribute('aria-pressed', st.plain); bs.setAttribute('aria-pressed', st.sound); }

/* ---------- sound: bulb hum, a room tone, and something breathing ---------- */
let au; function sound(on) { try { if (!au) { const c = new AudioContext(), g = c.createGain(); g.gain.value = 0; g.connect(c.destination); const nb = c.createBuffer(1, c.sampleRate * 4, c.sampleRate), d = nb.getChannelData(0); let y = 0; for (let i = 0; i < d.length; i++) { y += .02 * (Math.random() * 2 - 1 - y); d[i] = y * 9; } const src = () => { const s = c.createBufferSource(); s.buffer = nb; s.loop = true; s.start(); return s; }, F = (t, f, q) => { const x = c.createBiquadFilter(); x.type = t; x.frequency.value = f; x.Q.value = q; return x; }, G = v => { const x = c.createGain(); x.gain.value = v; return x; };
      const lowf = F('lowpass', 95, 2), low = G(.55); for (const f of [36.7, 38.1, 55.3]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.connect(lowf); o.start(); } lowf.connect(low).connect(g); src().connect(F('lowpass', 210, .5)).connect(G(.5)).connect(g); const hum = G(.02), ho = c.createOscillator(); ho.type = 'triangle'; ho.frequency.value = 120; ho.connect(hum).connect(g); ho.start(); const bf = F('bandpass', 520, 3.5), bf2 = F('bandpass', 1150, 6), br = G(0); const n = src(); n.connect(bf).connect(br); n.connect(bf2).connect(br); br.connect(g); au = { c, g, hum, br, bf, bf2 }; } au.c.resume(); au.g.gain.setTargetAtTime(on ? .5 : 0, au.c.currentTime, .6); } catch { st.sound = false; } }

/* ---------- it only moves when the lamp is out ---------- */
let near = 0, nk = 0, ev = 6 + Math.random() * 4, dark = -1, eyeQ = new THREE.Quaternion(), sacc = 0, off = new THREE.Vector2(); const pivot = b2t(.085, 2.16, 1.86), step = () => { nk = (nk + 1) % 5; };
const lampAt = t => { if (dark < 0) return 1; const s = t - dark; if (s < .09) return .4; if (s < .75) return .92; if (s < .82) return .25; if (s < 2.15) return 0; if (s < 2.5) return .55 * (s - 2.15) / .35; if (s < 2.9) return .55 + .45 * (s - 2.5) / .4; return 1; };
let lampV = 0, dil = 1, plain = 0; const E0 = new THREE.Matrix4(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), q1 = new THREE.Quaternion(), m1 = new THREE.Matrix4(), Z = new THREE.Vector3(0, 0, 1), eyeM = new THREE.Matrix4().fromArray(man.meshes.eye.mat);
function creatureStep(t, dt) {
  if (!calm && st.lamp && !st.plain) { if (dark < 0 && t > ev) { dark = t; GL.moved = false; } if (dark > 0) { if (!GL.moved && t - dark > 1.3) { step(); GL.moved = true; } if (t - dark > 3) { dark = -1; ev = t + 9 + Math.random() * 9; } } }
  const goal = st.lamp ? lampAt(t) * (calm ? 1 : .955 + .03 * Math.sin(t * 7.3) * Math.sin(t * 2.1) + .03 * Math.sin(t * 13.7 + Math.sin(t * 3.))) : 0; lampV += (goal - lampV) * Math.min(1, dt * 26); U.uLamp.value = lampV; plain += ((st.plain ? 1 : 0) - plain) * Math.min(1, dt * 4); U.uPlain.value = plain;
  if (lampV < .12 || calm) near += (nk - near) * Math.min(1, dt * 9); const n = near, sway = calm ? 0 : 1, br = Math.sin(t * .92) * .5 + .5; U.uBreath.value = sway * (.0015 + .0055 * Math.pow(br, 1.6));
  const e = new THREE.Euler(n * .030 + sway * .006 * Math.sin(t * .92), sway * .010 * Math.sin(t * .31), n * -.050 + sway * .008 * Math.sin(t * .23 + 1.)); U.uHead.value.makeTranslation(v1.copy(pivot).add(v2.set(-n * .006, -n * .012, n * .040))).multiply(m1.makeRotationFromEuler(e)).multiply(m1.makeTranslation(-pivot.x, -pivot.y, -pivot.z));
  E0.multiplyMatrices(U.uHead.value, eyeM).invert(); v1.copy(cam.position).applyMatrix4(E0).normalize(); if (t > sacc) { sacc = t + .35 + Math.random() * 1.9; off.set((Math.random() - .5) * .055, (Math.random() - .5) * .045); } if (!calm) v1.x += off.x, v1.y += off.y; const lim = .40, l = Math.hypot(v1.x, v1.y); if (v1.z < 0 || l > lim) { const k = lim / Math.max(l, 1e-4); v1.x *= k; v1.y *= k; } v1.z = Math.sqrt(Math.max(1 - v1.x * v1.x - v1.y * v1.y, .1)); q1.setFromUnitVectors(Z, v1.normalize()); eyeQ.slerp(q1, Math.min(1, dt * 22)); M.eye.matrix.copy(eyeM).multiply(m1.makeRotationFromQuaternion(eyeQ)); M.eye.matrixWorldNeedsUpdate = true;
  dil += ((lampV < .3 ? 1.55 : 1. + .05 * Math.sin(t * 1.7)) - dil) * Math.min(1, dt * (lampV < .3 ? 1.6 : 5)); U.uDil.value = dil;
  if (au && st.sound) { const T0 = au.c.currentTime, inh = Math.cos(t * .92); au.br.gain.setTargetAtTime((inh > 0 ? .9 : .55) * Math.pow(Math.abs(inh), 1.5) * (.35 + .13 * n) * (lampV < .3 ? 1.6 : 1), T0, .12); au.bf.frequency.setTargetAtTime(inh > 0 ? 640 : 380, T0, .3); au.hum.gain.setTargetAtTime(.022 * lampV, T0, .03); } }

/* ---------- frame ---------- */
function draw(t) {
  renderer.setRenderTarget(main); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(scene, cam); let s = main; for (const b of B) { down.uniforms.t.value = s.texture; down.uniforms.px.value.set(1 / s.width, 1 / s.height); quad.material = down; renderer.setRenderTarget(b); renderer.render(qs, qc); s = b; }
  const f = film.uniforms; f.t.value = main.texture; f.b0.value = B[2].texture; f.b1.value = B[3].texture; f.b2.value = B[4].texture; f.s.value = calm ? 0 : t % 10; f.ev.value = +(Q.get('ev') ?? .3) + .45 * plain; quad.material = film; renderer.setRenderTarget(null); renderer.render(qs, qc); }
let last = 0, slow = 0, t = 0; function frame(ms) {
  const dt = Math.min((ms - last) / 1000 || .016, .1); last = ms; t += dt; U.uT.value = t;
  if (fly) { fly.k = Math.min(1, fly.k + dt / 2.2); const k = fly.k * fly.k * (3 - 2 * fly.k); cam.position.lerpVectors(fly.p0, fly.p1, k); ctl.target.lerpVectors(fly.t0, fly.t1, k); base = fly.f0 + (fly.f1 - fly.f0) * k; fov(); if (fly.k >= 1) fly = null; }
  ctl.update(); const px = cam.position.clone(); cam.position.clamp(lo, hi); if (!calm && !fly) cam.position.y += Math.sin(t * .8) * .0022, cam.position.x += Math.sin(t * .37) * .0016; cam.lookAt(ctl.target); creatureStep(t, dt); draw(t); cam.position.copy(px).clamp(lo, hi);
  if (dt > .045 && !document.hidden && t > 3 && !Q.get('dpr')) { if (++slow > 40 && scale > .7) { scale *= .8; slow = 0; size(); } } else slow = Math.max(0, slow - .5); requestAnimationFrame(frame); }
addEventListener('resize', size); addEventListener('hashchange', () => { const n = Object.keys(VIEWS).find(k => '#' + k.toLowerCase() === location.hash); if (n && n !== view) go(n); }); canvas.addEventListener('pointerdown', () => { fly = null; }); canvas.addEventListener('wheel', () => { fly = null; }, { passive: true });
canvas.addEventListener('keydown', e => { const a = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!a) return; e.preventDefault(); fly = null; const s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)); s.theta += a[0] * .05; s.phi = Math.min(2.5, Math.max(.35, s.phi + a[1] * .05)); cam.position.setFromSpherical(s).add(ctl.target); });
if (Q.get('near')) near = nk = +Q.get('near'); if (Q.get('plain')) st.plain = true, plain = 1; if (Q.get('lamp') === '0') st.lamp = false; else lampV = 1;
go(Object.keys(VIEWS).find(k => '#' + k.toLowerCase() === location.hash) || 'Bed', true); size(); $('#msg').textContent = 'Lighting the lamp'; await new Promise(r => setTimeout(r, 30)); renderer.compile(scene, cam);
requestAnimationFrame(ms => { last = ms; frame(ms); requestAnimationFrame(() => { document.body.classList.add('on'); window.READY = true; }); });
