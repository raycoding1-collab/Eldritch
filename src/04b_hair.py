"""sparse, wet, ancient hair"""
import numpy as np, os, sys
from scipy.spatial import cKDTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from noise3 import noise
W=os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work'))+'/'; r=np.random.default_rng(21)
d=np.load(W+'posed_a.npz'); v,f=d['v'].astype(float),d['f']; rest=d['rest']; head=d['head']; used=np.unique(f)
a=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]); N=np.zeros_like(v)
for q in range(4):
    for c in range(3): N[:,c]+=np.bincount(f[:,q],a[:,c],len(v))
N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; tr=cKDTree(v[used]); vn=N[used]; vv=v[used]
x,y,z=rest.T; sc=(head>.99)&(z>1.592)&((y>-.085)|(z>1.655)); i=np.nonzero(sc)[0]; pr=.25+1.0*(y[i]>-.02)+.7*(abs(x[i])>.045); clump=np.clip(noise(rest[i]*60+4)*2.5+.35,0,1); pr=pr*clump; roots=r.choice(i,760,p=pr/pr.sum())
# wet hair clumps: a few dozen leaders fall under gravity, everything else is dragged onto them
def fall(rt,L,n=60):
    m=len(rt); P=np.zeros((m,n,3)); p=v[rt]-N[rt]*.001; g=np.array([0,0,-1.]); dr=N[rt]*.75+np.array([0,.15,-.1])+r.normal(size=(m,3))*.18; dr/=np.linalg.norm(dr,axis=1,keepdims=True); ph=r.random(m)*40; amp=r.uniform(.10,.34,m)
    for k in range(n):
        P[:,k]=p; wob=np.column_stack([noise(np.column_stack([ph,p[:,2]*5.5,ph*.3])),noise(np.column_stack([ph+9,p[:,2]*5.5,ph*.3])),0*ph])*amp[:,None]+np.column_stack([noise(np.column_stack([ph+3,p[:,2]*19,ph*.3])),noise(np.column_stack([ph+19,p[:,2]*19,ph*.3])),0*ph])*amp[:,None]*.6
        dr=dr*.68+g*.40+wob; dr/=np.linalg.norm(dr,axis=1,keepdims=True); p=p+dr*(L/n)[:,None]
        dd,ii=tr.query(p); s=((p-vv[ii])*vn[ii]).sum(1); lim=.0030; hit=(s<lim)&(dd<.05); p[hit]+=vn[ii[hit]]*(lim-s)[hit,None]; dr[hit]-=vn[ii[hit]]*np.minimum((dr[hit]*vn[ii[hit]]).sum(1),0)[:,None]
    return P
NL=52; lead=r.choice(roots,NL,replace=False); Ld=fall(lead,r.uniform(.22,.78,NL)*np.where(y[lead]<-.05,.55,1.)); own=fall(roots,r.uniform(.16,.60,len(roots))); _,wh=cKDTree(v[lead]).query(v[roots]); n=60; t=np.linspace(0,1,n)[None,:,None]; k=np.clip(t/.30,0,1); k=k*k*(3-2*k); of=r.normal(size=(len(roots),1,3))*.0032*(1-.65*t); of=of+np.stack([noise(np.column_stack([np.repeat(np.arange(len(roots))*3.7+q*50,n),np.tile(np.arange(n)*.16,len(roots)),np.zeros(n*len(roots))])).reshape(-1,n) for q in range(3)],-1)*.0045*t
own2=v[roots][:,None]+(own-own[:,:1]); P=own2*(1-k*.97)+(Ld[wh]+of)*(k*.97); cutl=r.uniform(.45,1.,len(roots)); idx=np.linspace(0,1,n)[None]*cutl[:,None]*(n-1); i0=np.clip(idx.astype(int),0,n-2); fr=(idx-i0)[...,None]; P=np.take_along_axis(P,i0[...,None],1)*(1-fr)+np.take_along_axis(P,i0[...,None]+1,1)*fr
R=np.full((len(roots),n),1.)*r.uniform(.00016,.00036,len(roots))[:,None]*np.linspace(1,.35,n)
np.savez(W+'hair.npz',p=P,r=R); print('hair',P.shape)
