"""relight + develop a light-group EXR.  08_grade.py in.exr out.png exposure LAMP=gain[:r,g,b] ..."""
import numpy as np, sys, OpenEXR, PyOpenColorIO as ocio
from PIL import Image
def load(p):
    f=OpenEXR.File(p); ch={k:v.pixels for p_ in f.parts for k,v in p_.channels.items()}; L={}
    for k,v in ch.items():
        b=k.rsplit('.',1)
        if v.ndim==3: L[k]=v[...,:3].astype(np.float32)
    return L,ch
def groups(p):
    L,ch=load(p); G={}
    for n in('LAMP','MOON','HALL','WORLD'):
        k=[q for q in L if q.endswith('Combined_'+n)]
        G[n]=L[k[0]] if k else np.stack([ch[[q for q in ch if q.endswith(f'Combined_{n}.{c}')][0]] for c in 'RGB'],-1).astype(np.float32)
    return {k:despeckle(v) for k,v in G.items()}
_c=ocio.Config.CreateFromFile('/opt/bl/blender-5.1.2-linux-x64/5.1/datafiles/colormanagement/config.ocio')
from scipy import ndimage as ndi
def despeckle(v):
    m=np.stack([ndi.median_filter(v[...,c],3) for c in range(3)],-1); return np.where(v>2.2*m+1e-4,m,v)*.6+m*.4
def view(img,look='AgX - Medium High Contrast'):
    t=ocio.DisplayViewTransform(src='scene_linear',display='sRGB',view='AgX'); g=ocio.LegacyViewingPipeline(); g.setDisplayViewTransform(t)
    if look: g.setLooksOverrideEnabled(True); g.setLooksOverride(look)
    cpu=g.getProcessor(_c).getDefaultCPUProcessor(); a=np.ascontiguousarray(img.astype(np.float32)).copy(); cpu.applyRGB(a); return np.clip(a,0,1)
def mixdown(G,spec):
    o=0
    for n,v in G.items():
        q=spec.get(n,'1').split(':'); c=np.array([float(x) for x in q[1].split(',')]) if len(q)>1 else np.ones(3); o=o+v*float(q[0])*c
    return o
if __name__=='__main__':
    a=sys.argv[1:]; G=groups(a[0]); sp=dict(x.split('=') for x in a[3:]); im=mixdown(G,sp)*2**float(a[2]); 
    print({k:(v.mean().round(5),np.percentile(v,99).round(4)) for k,v in G.items()}); Image.fromarray((view(im)*255+.5).astype(np.uint8)).save(a[1])
