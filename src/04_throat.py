"""It has no eyes where eyes belong. It sees with its throat:
a helix of human teeth winding down to one enormous lidded eye. Built in the head's rest space."""
import numpy as np, os, sys
from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from noise3 import *
W=os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work'))+'/'; rg=np.random.default_rng(11)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def nz(a): a=np.asarray(a,float); return a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def rot(ax,an): ax=nz(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K
sc_=np.load(W+'sculpt2.npz'); O,UPV,OUT,MH,MW=[sc_[k] for k in('MC','MU','MO','MH','MW')]; FR=np.column_stack([[1.,0,0],UPV,OUT]); toW=lambda q:O+np.asarray(q)@FR.T     # local (x, up, out)
# ---------- the eye ----------
R=.0385; C=np.array([.0004,.0015,-.0605])
# ---------- throat: lips -> tunnel -> lids ----------
M,KN=900,220; th=np.linspace(0,2*np.pi,M,endpoint=False); ct,st=np.cos(th),np.sin(th); t=np.linspace(0,1,KN)[:,None]
sp=lambda c,p:np.sign(c)*abs(c)**p
A=np.column_stack([(MW+.0005)*sp(ct,.86),(MH+.007)*sp(st,.86),-.0095-.006*ct**2])
bx,by=.0232*sp(ct,1.12)*(1+.05*np.sin(3*th+1)),.0325*sp(st,.94)*(1+.03*np.sin(2*th)); B=np.column_stack([C[0]+bx,C[1]+by,C[2]+np.sqrt(R*R-bx*bx-by*by)])
s=ss(-.25,1.05,t)**1.55; s=(s-s[0])/(s[-1]-s[0]); xy=A[None,:,:2]*(1-s)[...,None]+B[None,:,:2]*s[...,None]
dz=A[None,:,2]+(B[None,:,2]-A[None,:,2])*ss(-.05,.86,t)-.0065*np.exp(-((t-.76)/.105)**2)+.0050*np.exp(-((t-.935)/.055)**2); G=np.concatenate([xy,dz[...,None]],2)
def frame(G):
    du=np.roll(G,-1,1)-np.roll(G,1,1); dv=np.gradient(G,axis=0); n=nz(np.cross(du,dv)); return n*np.sign((n[KN//3]*np.column_stack([-ct,-st,0*ct])).sum(1).mean())
Nn=frame(G); TH=np.tile(th,(KN,1)); tt=t*np.ones((1,M)); pr=np.stack([np.cos(TH)*2.2,np.sin(TH)*2.2,tt*2.2],-1).reshape(-1,3)
fold=(1-abs(noise(pr*[3.1,3.1,.5]+5))*2.2)*.0019+(1-abs(noise(pr*[8,8,.8]+15))*2.2)*.0010+(1-abs(noise(pr*[17,17,1.4]+35))*2.2)*.0005; lump=fbm(pr*4+60,3)*.0011
G=G+Nn*((fold+lump).reshape(KN,M)*ss(0,.10,t)*(1-.55*ss(.88,1,t)))[...,None]
# ---------- helix of teeth ----------
sk=np.load(W+'skel.npz'); jv,jf=sk['Jaw - Realistic|v'].astype(float),sk['Jaw - Realistic|f']; n=len(jv); E=np.vstack([jf[:,[0,1]],jf[:,[1,2]],jf[:,[2,0]]]); k,l=cc(sparse.coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)),directed=False)
kit=[]
for i in(24,38,12,26,13,27,14,28):                    # incisors, canines, first premolars
    idx=np.nonzero(l==i)[0]; mp=np.full(n,-1); mp[idx]=np.arange(len(idx)); q=jv[idx]; fc=jf[l[jf[:,0]]==i]; fc=np.where(fc<0,-1,mp[fc]); c=q.mean(0); yaw=np.arctan2(c[0],-(c[1]-.03)); q=(q-[c[0],c[1],q[:,2].min()])@rot((0,0,1),-yaw).T; kit.append((q,fc))
TURNS,T0,T1=4.35,.075,.640; tv,tf,tr_,base=[],[],[],[]; a=1.2; nb=0
def at(th_,t_): i=int(np.clip(t_*(KN-1),1,KN-2)); j=int((th_%(2*np.pi))/(2*np.pi)*M)%M; return G[i,j],nz(Nn[i-1:i+2,[(j-2)%M,j,(j+2)%M]].mean((0,1)))
while a<1.2+TURNS*2*np.pi:
    u=(a-1.2)/(TURNS*2*np.pi); tc=T0+(T1-T0)*u**.92; p,nn=at(a,tc); size=(1.20-.80*u**.75)*rg.uniform(.86,1.10); q,fc=kit[int(np.clip(rg.integers(0,4) if u<.30 else rg.integers(0,8),0,7))]; long=rg.uniform(1.0,1.42)
    p2,_=at(a+.02,tc); tang=nz(p2-p); step=.0083*size*rg.uniform(.92,1.12)/max(np.linalg.norm(p2-p)/.02,1e-4)
    if rg.random()>.055:
        d=nz(nn*1.0+np.array([0,0,.34-.30*u])+rg.normal(size=3)*.15); lab=np.array([0,0,1.])-d*d[2]; lab=nz(lab+rg.normal(size=3)*.10); lab=nz(lab-d*(lab@d)); x_=np.cross(lab,d); Q=np.column_stack([x_,-lab,-d])   # tooth local: tip at z=0, root +z, labial -y
        v=q*[size,size*.92,size*long]; H=v[:,2].max(); v=v+np.c_[noise(v*330+a),noise(v*330+5+a),noise(v*330+15)]*.00030; v=v-[0,0,H-.0026]; tv.append(p+v@Q.T); tf.append(np.where(fc<0,-1,fc+nb)); nb+=len(v); tr_.append(np.clip(q[:,2]/q[:,2].max(),0,1)); base.append(p)
    a+=step
base=np.array(base); dd,_=cKDTree(base).query(G.reshape(-1,3)); mound=.0024*np.exp(-(dd/.0046)**2); G=G+Nn*mound.reshape(KN,M,1)
# keep the flesh off the eye, then roll the lid margin onto it
q=G-C; r=np.linalg.norm(q,axis=2,keepdims=True); lim=R+.0004+.0021*(1-ss(.955,1.,t))[...,None]; G=np.where(r<lim,C+q/r*lim,G); end=ss(.965,1.,t)[...,None]; q=G-C; r=np.linalg.norm(q,axis=2,keepdims=True); G=C+q/r*(r*(1-end)+(R*.997)*end)
gi=np.arange(KN*M).reshape(KN,M); mf=np.stack([gi[:-1],np.roll(gi,-1,1)[:-1],np.roll(gi,-1,1)[1:],gi[1:]],-1).reshape(-1,4)
# ---------- saliva ----------
sv,sf=[],[]
def strand(p,q,r0,sag,seed,nn=40,m=8):
    t=np.linspace(0,1,nn); c=np.outer(1-t,p)+np.outer(t,q)+np.outer(np.sin(np.pi*t)*sag,[0,-.1,-1.])+np.c_[noise(np.c_[t*2,t*0+seed,t*0]),noise(np.c_[t*2,t*0+seed,t*0+9]),t*0]*.0012*np.sin(np.pi*t)[:,None]
    rr=r0*(.22+.95*np.exp(-(t/.10)**2)+.95*np.exp(-((1-t)/.10)**2)+.75*np.exp(-((t-.35-.3*((seed*.37)%1))/.035)**2)); T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); a=np.cross(T,[0,1,.2]); a/=np.linalg.norm(a,axis=1,keepdims=True); b=np.cross(T,a)
    an=np.linspace(0,2*np.pi,m,endpoint=False); V=(c[:,None]+rr[:,None,None]*(np.cos(an)[None,:,None]*a[:,None]+np.sin(an)[None,:,None]*b[:,None])).reshape(-1,3); gi=np.arange(nn*m).reshape(nn,m); F=np.stack([gi[:-1],np.roll(gi,-1,1)[:-1],np.roll(gi,-1,1)[1:],gi[1:]],-1).reshape(-1,4); sf.append(F+sum(map(len,sv))); sv.append(V)
hh=lambda x:MH*np.sqrt(max(.05,1-(abs(x)/(MW+.004))**2.6)); UT=lambda x:toW([[x,hh(x)-.002,-.004-4*x*x]])[0]; LT=lambda x:toW([[x,-hh(x)+.003,-.006-4*x*x]])[0]
for i,(x0,x1,r0,sg) in enumerate([(-.019,-.0235,.00042,.003),(.0205,.0165,.00050,.0015),(-.0255,-.0225,.00055,.002)]): strand(UT(x0),LT(x1),r0,sg,i+1.)
for i,(x,ln,r0) in enumerate([(-.0085,.013,.00042),(.0065,.024,.00032),(.0125,.009,.00045),(-.0145,.034,.00028)]): p=UT(x); strand(p,p+[.0005,.001,-ln],r0,0,i+20.)
np.savez(W+'throat.npz',mem_v=toW(G.reshape(-1,3)),mem_f=mf,mem_t=np.repeat(t[:,0],M),mem_gum=np.exp(-(dd/.0052)**2),tooth_v=toW(np.vstack(tv)),tooth_f=np.vstack(tf),tooth_root=np.concatenate(tr_),sal_v=np.vstack(sv),sal_f=np.vstack(sf),eye_c=toW(C[None])[0],eye_r=R,out=OUT)
print('throat ok teeth',len(base),'eye',toW(C[None])[0].round(4))
