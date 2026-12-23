"""final develop: denoised linear EXR -> graded JPEG/PNG.   08b_finish.py in.exr out.(png|jpg) [ev=0] [bloom=.06] [vig=.45] [grain=.012] [LAMP=1 MOON=1 HALL=1 WORLD=1]
   Light-group gains are applied as a smoothed ratio on the denoised beauty pass, so relighting never brings the noise back."""
import sys,os,importlib.util,numpy as np; from scipy import ndimage as ndi; from PIL import Image
h=os.path.dirname(os.path.abspath(__file__)); sp=importlib.util.spec_from_file_location('g',h+'/08_grade.py'); g=importlib.util.module_from_spec(sp); sp.loader.exec_module(g)
a=dict(ev=0,bloom=.06,vig=.45,grain=.012,LAMP=1,MOON=1,HALL=1,WORLD=1); a.update({k:float(v) for k,v in(x.split('=') for x in sys.argv[3:])})
L,ch=g.load(sys.argv[1]); k=[q for q in L if q.endswith('Combined')]; im=L[k[0]] if k else np.stack([ch[[q for q in ch if q.endswith(f'Combined.{c}')][0]] for c in 'RGB'],-1).astype(np.float32); im=np.maximum(im,0); H,W=im.shape[:2]; gn=np.array([a[n] for n in('LAMP','MOON','HALL','WORLD')])
if (gn!=1).any():
    G=g.groups(sys.argv[1]); s=lambda v: np.stack([ndi.gaussian_filter(v[...,c],1.6) for c in range(3)],-1); A={n:s(np.maximum(v,0)) for n,v in G.items()}; im=im*(sum(A[n]*a[n] for n in A)+1e-5)/(sum(A.values())+1e-5)
im=im*2**a['ev']; b=np.minimum(im,8.); bl=sum(w*np.stack([ndi.gaussian_filter(b[...,c],W*r) for c in range(3)],-1) for r,w in((.0022,.45),(.009,.33),(.034,.22))); im=im*(1-a['bloom'])+bl*a['bloom']*np.array([1.12,1.,.94])
y,x=np.mgrid[0:H,0:W]; r2=((x/W-.5)*min(W/H,1.6))**2+(y/H-.5)**2; im=im*(1-a['vig']*np.clip((r2-.10)/.75,0,1)**1.1)[...,None]
o=g.view(im.astype(np.float32)); rg=np.random.default_rng(7); n=ndi.gaussian_filter(rg.normal(size=(H,W)),.62)*1.9; n=n[...,None]*.8+.2*rg.normal(size=(H,W,3)); lum=o.mean(-1,keepdims=True); o=o+n*a['grain']*(1.05-lum)*np.clip(lum*14,.25,1)
Image.fromarray((o.clip(0,1)*255+.5).astype(np.uint8)).save(sys.argv[2],**(dict(quality=94,subsampling=0) if sys.argv[2].endswith('jpg') else {})); print(sys.argv[2],W,H)
