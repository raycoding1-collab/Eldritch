"""tiny vectorised gradient noise"""
import numpy as np
_r=np.random.default_rng(7); _P=np.r_[_r.permutation(256),_r.permutation(256)]; _P=np.tile(_P[:256],3)
_g=_r.normal(size=(256,3)); _g/=np.linalg.norm(_g,axis=1,keepdims=True)
def noise(p):
    p=np.asarray(p,float); i=np.floor(p).astype(int); f=p-i; u=f*f*f*(f*(f*6-15)+10); i&=255; o=np.zeros(len(p))
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                h=_P[_P[_P[i[:,0]+a]+(i[:,1]+b)%256]+(i[:,2]+c)%256]; d=((f-[a,b,c])*_g[h]).sum(1)
                o+=d*(u[:,0] if a else 1-u[:,0])*(u[:,1] if b else 1-u[:,1])*(u[:,2] if c else 1-u[:,2])
    return o*1.6
def fbm(p,oct=4,gain=.5):
    a,s=1,0
    for k in range(oct): s=s+a*noise(p*2**k+17.3*k); a*=gain
    return s
def ridges(p,warp=.5,width=.06):
    """thin branching lines (veins): zero-sets of warped noise"""
    q=p+warp*np.c_[noise(p*.9+5),noise(p*.9+31),noise(p*.9+77)]
    a=np.exp(-(noise(q)/width)**2); b=np.exp(-(noise(q*1.9+9)/(width*1.3))**2)*.6; return np.maximum(a,b)
