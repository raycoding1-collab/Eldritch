""".work/web/*.npz|npy -> viewer/data : one quantised geometry blob, JPEG textures, light maps, AgX look-up table.   python3 src/12_pack.py"""
import numpy as np, os, json, glob
from PIL import Image,ImageFile; ImageFile.MAXBLOCK=2**27; from scipy import sparse, ndimage as ndi
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.environ.get('ELD_WORK',R+'/.work'); I=W+'/web/'; O=R+'/viewer/data/'; os.makedirs(O,exist_ok=True)
blob=bytearray(); man=dict(meshes={},tex={},light={})
def put(a):
    while len(blob)%8: blob.append(0)
    k=len(blob); blob.extend(a.tobytes()); return k
sw=lambda p: np.stack([p[...,0],p[...,2],-p[...,1]],-1)                 # Blender z-up -> three.js y-up
GAM=2.6
SKIN=('web_head','web_body','web_rear','web_mem','web_teeth')
for p in sorted(glob.glob(I+'web_*.npz')):
    n=os.path.basename(p)[:-4]; d=np.load(p); eye=n=='web_eye'; v=d['v'] if eye else sw(d['v']); N=d['n'] if eye else sw(d['n']); lo,hi=v.min(0),v.max(0); q=np.round((v-lo)/np.maximum(hi-lo,1e-9)*65535).astype(np.uint16); nv=len(v)
    m=dict(nv=nv,ni=len(d['i']),lo=lo.tolist(),hi=hi.tolist(),pos=put(np.concatenate([q,np.round(d['w'].clip(0,1)*65535).astype(np.uint16)[:,None]],1)),nrm=put(np.concatenate([np.round(N*127).astype(np.int8),np.round(d['br'].clip(0,1)*127).astype(np.int8)[:,None]],1)),idx=put(d['i']))
    if d['uv'].any(): m['uv']=put(np.round((d['uv']%1.0001)*65535).astype(np.uint16))
    if eye: M=d['M']; S=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1.]]); m['mat']=(S@M).T.ravel().tolist()
    for L in('LAMP','MOON'):
        f=I+f'{n}_{L}.npy'
        if not os.path.exists(f) or n in('web_shell','web_props','web_blanket'): continue
        e=np.maximum(np.load(f),0).astype(np.float64)
        if n in SKIN+('web_hair','web_roots','web_eye'):              # light bleeds through flesh: diffuse the irradiance over the surface, red furthest
            t=d['src'][d['i']].reshape(-1,3); a=np.concatenate([t[:,0],t[:,1],t[:,2]]); b=np.concatenate([t[:,1],t[:,2],t[:,0]]); G=sparse.coo_matrix((np.ones(len(a)),(a,b)),(len(e),)*2).tocsr(); G=((G+G.T)>0).astype(float); dg=np.maximum(np.asarray(G.sum(1)).ravel(),1); G=sparse.diags(1/dg)@G
            med=np.minimum(e,3*(G@e)+.002); e=med; its=(4,2,1) if n in SKIN[:3] else (1,1,1); f_=e.copy()
            for c in range(3):
                for _ in range(its[c]): f_[:,c]=.5*f_[:,c]+.5*(G@f_[:,c])
            e=f_*.8+e*.2
        e=e[d['src']]; mx=float(np.percentile(e,99.95))+1e-6; m[L]=dict(o=put(np.concatenate([np.round((e/mx).clip(0,1)**(1/GAM)*65535),np.zeros((nv,1))],1).astype(np.uint16)),mx=mx)
    f=I+n+'_ALB.npy'
    if os.path.exists(f): a=np.load(f)[d['src']].clip(0,1); h=I+n+'_HOL.npy'; h=np.load(h)[d['src']][:,:1].clip(0,1) if os.path.exists(h) else np.ones((nv,1)); m['alb']=put(np.concatenate([np.round(a**(1/2.2)*255),np.round(h*255)],1).astype(np.uint8))
    man['meshes'][n[4:]]=m; print(n,nv,{k:round(m[k]['mx'],3) for k in('LAMP','MOON') if k in m})
def jpg(a,n,size,q,sub=0,srgb=False):
    a=a.astype(np.float32); 
    if srgb: a=np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,1e-9)**(1/2.4)-.055)
    im=Image.fromarray((a.clip(0,1)*255+.5).astype(np.uint8)); 
    if im.size[0]!=size: im=im.resize((size,size),Image.LANCZOS)
    im.save(O+n+'.jpg',quality=q,subsampling=sub,optimize=True); man['tex'][n]=size; print(n,size,round(os.path.getsize(O+n+'.jpg')/1e6,2),'MB')
from concurrent.futures import ThreadPoolExecutor
SZ=dict(head=(2048,1024,2048),body=(4096,1024,3072),rear=(2048,1024,2048),blanket=(2048,512,2048),shell=(4096,2048,2048),props=(3072,1024,2048),eye=(1024,0,0))
def one(s):
    for k,z,q,sub in zip(('col','orm','nrm'),SZ[s],(88,85,86),(2,0,0)):
        f=I+f'{s}_{k}.npy'
        if z and os.path.exists(f): jpg(np.load(f),f'{s}_{k}',z,q,sub,k=='col')
with ThreadPoolExecutor(2) as ex: list(ex.map(one,SZ))
os.makedirs(W+'/glbtex',exist_ok=True)                                  # glTF wants roughness in green, metal in blue
for s in SZ:
    if os.path.exists(I+s+'_orm.npy'): a=np.load(I+s+'_orm.npy').astype(np.float32); im=Image.fromarray((np.stack([np.ones_like(a[...,0]),a[...,0],a[...,1]],-1).clip(0,1)*255).astype(np.uint8)); z=min(2048,im.size[0]); im.resize((z,z),Image.LANCZOS).save(W+f'/glbtex/{s}_mr.jpg',quality=86)
def bilateral(a,it=2):                                                 # path-tracing noise off the light maps, shadows kept
    a=np.maximum(a.astype(np.float32),0); cov=(a.sum(-1,keepdims=True)>0).astype(np.float32); g=(a+1e-5)**(1/3)
    for _ in range(it):
        num=np.zeros_like(g); den=np.zeros_like(g[...,:1]); gl=ndi.gaussian_filter(g.mean(-1),1.)[...,None]
        for y in range(-3,4):
            for x in range(-3,4):
                s=np.roll(g,(y,x),(0,1)); sl=np.roll(gl,(y,x),(0,1)); w=np.exp(-(x*x+y*y)/7.-((sl-gl)/.022)**2)*np.roll(cov,(y,x),(0,1)); num+=s*w; den+=w
        g=np.where(den>1e-4,num/np.maximum(den,1e-4),g)
    return np.maximum(g**3-1e-5,0)
for s in('shell','props','blanket'):
    for L in('LAMP','MOON'):
        f=I+f'web_{s}_{L}.npy'
        if not os.path.exists(f): continue
        a=bilateral(np.load(f)); mx=float(np.percentile(a,99.9))+1e-6; e=(a/mx).clip(0,1)**(1/GAM); jpg(e,f'{s}_{L}',a.shape[0],93); man['light'][f'{s}_{L}']=mx
# reflections
import OpenEXR
if os.path.exists(I+'pano.exr'):
    f=OpenEXR.File(I+'pano.exr'); ch={k:v.pixels for p in f.parts for k,v in p.channels.items()}; a=next((v for v in ch.values() if v.ndim==3),None); a=a[...,:3] if a is not None else np.stack([ch[c] for c in 'RGB'],-1); a=np.minimum(a.astype(np.float32),6.); lv=[]
    for k in range(6):                                                  # pre-blurred for growing roughness
        s=[0,2,5,11,22,40][k]; b=np.stack([ndi.gaussian_filter(a[...,c],s,mode=('nearest','wrap')) for c in range(3)],-1) if s else a; lv.append(np.asarray(Image.fromarray((np.clip(b/6,0,1)**(1/GAM)*255+.5).astype(np.uint8)).resize((512,256),Image.LANCZOS)))
    Image.fromarray(np.concatenate(lv,0)).save(O+'env.jpg',quality=93,subsampling=0); man['tex']['env']=512
# exact Blender view transform (AgX, Medium High Contrast) as a 40^3 table over a log2 shaper
import PyOpenColorIO as ocio
g=__import__('importlib').util; sp=g.spec_from_file_location('gr',R+'/src/08_grade.py'); gr=g.module_from_spec(sp); sp.loader.exec_module(gr); K=40; x=2**np.linspace(-13,5,K)-2**-13; B,Gg,Rr=np.meshgrid(x,x,x,indexing='ij'); lut=gr.view(np.stack([Rr,Gg,B],-1).reshape(1,-1,3)).reshape(-1,3); man['lut']=dict(o=put(np.concatenate([np.round(lut*255),np.full((K**3,1),255)],1).astype(np.uint8)),n=K,a=-13,b=5)
man['gamma']=GAM; man['bytes']=len(blob); import base64
# geometry travels as base64 lines in two JSON files: hosts that refuse raw binaries still serve those
rows=[base64.b64encode(bytes(blob[k:k+49152])).decode() for k in range(0,len(blob),49152)]; h=len(rows)//2+1
for k,q in((1,rows[:h]),(2,rows[h:])): open(O+f'geometry_{k}.json','w').write('[\n'+',\n'.join(f'"{x}"' for x in q)+'\n]')
man['total']=sum(os.path.getsize(q) for q in glob.glob(O+'*') if not q.endswith('scene.json')); json.dump(man,open(O+'scene.json','w'),separators=(',',':')); print('geometry',round(len(blob)/1e6,1),'MB; total',round(man['total']/1e6,1),'MB')
