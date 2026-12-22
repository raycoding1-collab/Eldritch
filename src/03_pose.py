"""Pose the shell. Spine-curve deformation + linear-blend skinning with forearm twist, long-finger FK."""
import numpy as np, sys, os, time
from scipy.interpolate import CubicSpline
W=os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work'))+'/'
HI=sys.argv[1] if len(sys.argv)>1 else '2'; LO=sys.argv[2] if len(sys.argv)>2 else '2'
J0=dict(np.load(W+'joints.npz')); FN=['little','ring','middle','index','thumb']
nz=lambda a:np.asarray(a,float)/np.linalg.norm(a)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def rot(ax,an): ax=nz(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K
def basis(d,n): d=nz(d); n=nz(np.asarray(n,float)-d*(np.asarray(n)@d)); return np.column_stack([d,n,np.cross(d,n)])
JS={'L':np.array([.172,.006,1.352]),'R':np.array([-.172,.006,1.352])}
YS=lambda z:np.interp(z,[.75,.95,1.1,1.25,1.35,1.42,1.5,1.56],[.02,.02,.035,.02,.02,.004,-.02,-.02])
S=1.55
# ---- one spine for the whole animal: (x,y,z, belly direction) from skull base to tail
PTS=[((.040,2.030,1.960),(0,-.55,-1)),((.085,2.215,2.150),(0,-.55,-1)),((.13,2.47,2.265),(0,-.8,-.8)),((.125,2.66,2.10),(0,-1,-.25)),((.085,2.82,1.80),(0,-1,-.15)),((.02,2.95,1.47),(0,-1,-.2)),
     ((-.10,3.10,1.15),(.1,-1,-.5)),((-.27,3.30,.92),(.2,-.7,-1)),((-.47,3.52,.82),(.2,-.3,-1)),((-.74,3.80,.76),(0,-.1,-1)),((-.98,4.10,.78),(0,0,-1)),((-1.10,4.42,.80),(0,0,-1)),((-1.13,4.75,.74),(0,0,-1)),((-1.12,5.20,.58),(0,0,-1)),((-1.10,5.60,.40),(0,0,-1))]
P=np.array([p for p,_ in PTS]); B=np.array([nz(b) for _,b in PTS]); U=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; SP=CubicSpline(U,P); 
_u=np.linspace(0,U[-1],4000); _p=SP(_u); _l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(_p,axis=0),axis=1))]
def path(l):
    l=np.asarray(l,float); u=np.interp(l,_l,_u); c=SP(u); t=SP(u,1); t/=np.linalg.norm(t,axis=-1,keepdims=True)
    ex=np.clip(l-_l[-1],0,None)[...,None]; c=c+t*ex
    b=np.stack([np.interp(u,U,B[:,k]) for k in range(3)],-1); b=b-t*(b*t).sum(-1,keepdims=True); b/=np.linalg.norm(b,axis=-1,keepdims=True); return c,t,b
def LEN(k): return np.interp(U[k],_u,_l)
print('spine length',_l[-1].round(2),'m')

class Shell:
    def __init__(s,lv):
        d=np.load(f'{W}sculpt{lv}.npz'); s.v=d['v'].astype(float); s.vb=d['vb'].astype(float); s.f=d['f']; s.uv=d['uv']; s.gn=list(d['gn']); s.g=d['g']; s.head=d['head'].astype(float); s.d=d; s.rest=d['rest'].astype(float)
    def w(s,n): return s.g[:,s.gn.index(n)].astype(float)

def pose(sh,zl,arms,headspec=None,cut=(None,None),scale=S,legs=None):
    """zl: list of (rest z, arclength) anchors"""
    v=sh.v if headspec else sh.vb; r=sh.rest; z=r[:,2]; zz,ll=np.array(sorted(zl)).T
    from scipy.interpolate import PchipInterpolator
    f=PchipInterpolator(zz,ll,extrapolate=False); lo,hi=zz[0],zz[-1]; sl0=(ll[1]-ll[0])/(zz[1]-zz[0]); sl1=(ll[-1]-ll[-2])/(zz[-1]-zz[-2])
    def L(q): return np.where(q<lo,ll[0]+(q-lo)*sl0,np.where(q>hi,ll[-1]+(q-hi)*sl1,np.nan_to_num(f(np.clip(q,lo,hi)))))
    def field(p,zref=None):
        c,t,b=path(L(p[:,2])); X=np.cross(b,t)        # t runs head->tail, b = belly
        ys=YS(p[:,2]); return c+scale*(p[:,:1]*X*1.0-(p[:,1]-ys)[:,None]*b)
    out=field(v); 
    if headspec:
        pos,R,k=headspec; H=pos+k*((v-[0,-.02,1.50])@R.T); h=sh.head[:,None]; h=h*h*(3-2*h); out=out*(1-h)+H*h
    acc=out*sh.w('w:trunk')[:,None]; tot=sh.w('w:trunk').copy(); info={}
    for sd in 'LR':
        a=arms.get(sd); ns=['upper','fore','hand']+[f'{n}{j}' for n in FN for j in range(3)]
        if a is None:
            for n in ns: tot+=sh.w(f'w:{n}.{sd}')
            acc+=out*sum(sh.w(f'w:{n}.{sd}') for n in ns)[:,None]; continue
        sx=1 if sd=='L' else -1
        s0,e0,w0=JS[sd],J0['elbow.'+sd],J0['wrist.'+sd]; Sj=field(s0[None])[0]+np.array(a.get('shrug',(0,0,0))); Wt=np.array(a['wrist'],float)
        lu,lf=a['len']; D=Wt-Sj; d=np.linalg.norm(D); 
        if d>(lu+lf)*.995: print('!! reach',sd,d.round(3),lu+lf); k=d/(lu+lf)*1.01; lu*=k; lf*=k
        ca=(lu*lu+d*d-lf*lf)/(2*lu*d); pole=nz(np.array(a['pole'],float)-nz(D)*(np.array(a['pole'])@nz(D))); El=Sj+nz(D)*lu*ca+pole*lu*np.sqrt(max(0,1-ca*ca))
        n0=np.cross(e0-s0,w0-e0); n1=np.cross(El-Sj,Wt-El); kx=a.get('thick',1.45)
        def bone(p,a0,b0,A1,B1,ref0,ref1,kx,tw=0):
            Q0=basis(b0-a0,ref0); Q1=basis(B1-A1,ref1); q=(p-a0)@Q0; t=q[:,0]/np.linalg.norm(b0-a0)
            q=np.column_stack([q[:,0]*np.linalg.norm(B1-A1)/np.linalg.norm(b0-a0),q[:,1]*kx,q[:,2]*kx])
            if tw: an=tw*ss(.05,.98,t); c,s_=np.cos(an),np.sin(an); q=np.column_stack([q[:,0],c*q[:,1]-s_*q[:,2],s_*q[:,1]+c*q[:,2]])
            return A1+q@Q1.T
        # hand frame
        m0=np.mean([J0[f'{n}0.{sd}'] for n in FN[:4]],0); hd0=m0-w0; pn0=np.cross(J0['index0.'+sd]-J0['little0.'+sd],hd0); pn0*=np.sign(pn0@np.array([-sx,0,0])) or 1
        H0=basis(hd0,pn0); H1=basis(a['fdir'],a['palm']); RH=H1@H0.T; hs=a.get('hand',1.7)
        # forearm twist needed so that its far end already carries the hand's roll
        Q0=basis(w0-e0,n0); Q1=basis(Wt-El,n1); pr0=Q0.T@pn0; pr1=Q1.T@(RH@pn0); tw=np.arctan2(pr1[2],pr1[1])-np.arctan2(pr0[2],pr0[1]); tw=(tw+np.pi)%(2*np.pi)-np.pi
        def add(n,X): 
            nonlocal acc,tot
            w=sh.w(f'w:{n}.{sd}'); acc=acc+X*w[:,None]; tot=tot+w
        idx=np.nonzero(sum(sh.w(f'w:{n}.{sd}') for n in ns)>0)[0]; pv=v[idx]
        def put(n,X): Y=np.zeros_like(v); Y[idx]=X; add(n,Y)
        put('upper',bone(pv,s0,e0,Sj,El,n0,n1,kx)); put('fore',bone(pv,e0,w0,El,Wt,n0,n1,kx*1.02,tw))
        hk=a.get('palmlen',1.12); 
        def handmap(p): q=(p-w0)@H0; q=q*[hs*hk,hs,hs]; return Wt+q@H1.T
        put('hand',handmap(pv)); tips={}
        for fi,n in enumerate(FN):
            j=[J0[f'{n}{i}.{sd}'] for i in range(4)]; j[0]=j[0]-(.38 if n!='thumb' else .2)*(j[1]-j[0]); cur=np.radians(a['curl'][n]); sp=np.radians(a.get('spread',{}).get(n,0)); fl=a.get('flen',1.55) if n!='thumb' else a.get('tlen',1.3)
            R=RH.copy(); Pw=handmap(j[0][None])[0]
            if n=='thumb': ax0=nz(np.cross(nz(j[3]-j[0]),nz(J0['middle1.'+sd]-J0['thumb1.'+sd]))) 
            else: ax0=nz(np.cross(nz(j[3]-j[0]),pn0))
            R=R@rot(pn0,sp*sx)
            for i in range(3):
                R=R@rot(ax0,cur[i]); d0=nz(j[i+1]-j[i]); q=pv-j[i]; al=q@d0; stretch=fl if i<2 else 1+.6*(fl-1)
                X=Pw+(hs*((q-np.outer(al,d0))+np.outer(al*stretch,d0)))@R.T; put(f'{n}{i}',X); Pw=Pw+hs*stretch*(R@(j[i+1]-j[i]))
            tips[n]=Pw
        info[sd]=dict(S=Sj,E=El,W=Wt,twist=np.degrees(tw).round(0),tips={k:t.round(3).tolist() for k,t in tips.items()})
    if legs is not None: pass
    res=acc/tot[:,None]; keep=np.ones(len(sh.f),bool); fz=z[sh.f]
    armt=1-sh.w('w:trunk')
    if cut[0] is not None: keep&=~((fz<cut[0])&(armt[sh.f]<.5)).any(1)
    if cut[1] is not None: keep&=~(((fz>cut[1])|(sh.head[sh.f]>.30))&(armt[sh.f]<.5)).any(1)
    return res,keep,info
def lookR(fwd,roll,updir=(0,0,1)):
    """rotation taking head rest axes (front=-y, up=z) to world"""
    f=nz(fwd); u=nz(np.array(updir)-f*(np.array(updir)@f)); x=np.cross(u,-f)*1.0; M=np.column_stack([x,-f,u]); return M@rot((0,1,0),np.radians(roll))
from scipy.spatial import cKDTree
def cyl(p):
    ls=np.linspace(0,_l[-1],3000); c,t,b=path(ls); _,i=cKDTree(c).query(p); l=ls[i]+((p-c[i])*t[i]).sum(1); c,t,b=path(l); X=np.cross(b,t); q=p-c; return l,np.arctan2((q*X).sum(1),(q*b).sum(1)),np.sqrt(np.clip((q*q).sum(1)-((q*t).sum(1))**2,0,None)),c,X,b
SCAR={}
def weld(A,kA,sA,B_,kB,sB,la,lb):
    """make parent waist A and child neck B share one skin inside arclength window [la,lb], then trim both to the middle"""
    trunkA=sA.w('w:trunk')>.98; trunkB=(sB.w('w:trunk')>.98); D=[]
    for V,k,sh,tr in((A,kA,sA,trunkA),(B_,kB,sB,trunkB)):
        used=np.zeros(len(V),bool); used[np.unique(sh.f[k])]=True; near=used&tr&(np.linalg.norm(V-path(np.array([(la+lb)/2]))[0],axis=1)<.32); i=np.nonzero(near)[0]; l,th,r,c,X,b=cyl(V[i]); m=(l>la-.10)&(l<lb+.10)&(r<.24); D.append([i[m],l[m],th[m],r[m],c[m],X[m],b[m]])
    def samp(d,th,l):
        P=np.vstack([np.column_stack([(d[2]+w)*.12,d[1]]) for w in(-2*np.pi,0,2*np.pi)]); R=np.tile(d[3],3); dd,ii=cKDTree(P).query(np.column_stack([th*.12,l]),k=10); w=1/(dd+.0015)**2; return (R[ii]*w).sum(1)/w.sum(1)
    out=[]
    for V,d,other,flip in((A,D[0],D[1],False),(B_,D[1],D[0],True)):
        l,th=d[1],d[2]; ro=samp(other,th,np.clip(l,la,lb)); a=ss(la,lb,l); a=1-a if flip else a; r=d[3]*(1-a)+ro*a; mid=(la+lb)/2; past=(mid-l if flip else l-mid); r=r-.0045*ss(.0,.022,past)-.0035*np.exp(-(past/.012)**2)*(.6+.4*np.sin(th*7+1)); W_=V.copy(); W_[d[0]]=V[d[0]]+(r-d[3])[:,None]*(np.sin(th)[:,None]*d[5]+np.cos(th)[:,None]*d[6]); out.append(W_)
    mid=(la+lb)/2
    for V,k,sh,d,sgn in((out[0],kA,sA,D[0],1),(out[1],kB,sB,D[1],-1)):
        bad=np.zeros(len(V),bool); bad[d[0]]=(d[1]-mid)*sgn>.045; k&=~bad[sh.f].any(1)
        SCAR.setdefault(id(V),[]).append((d[0],np.exp(-((d[1]-mid)/.030)**2)))
    return out[0],out[1]
C=lambda *a:dict(zip(FN,a))
from pose_spec import *
if __name__=='__main__':
    t0=time.time(); hi,lo=Shell(HI),(Shell(LO) if LO!=HI else None); lo=lo or hi; out={}
    for nm,sp in SEGMENTS(LEN,lookR,C).items():
        sh=hi if sp.pop('hi') else lo; v,k,info=pose(sh,**sp); out[nm]=(v,k,sh)
        for sd,i in info.items(): print(nm,sd,'S',i['S'].round(2),'E',i['E'].round(2),'W',i['W'].round(2),'tw',i['twist'],'mid',i['tips']['middle'],'idx',i['tips']['index'],'lit',i['tips']['little'],'thu',i['tips']['thumb'])
    WELD(out,weld,LEN)
    from scipy import sparse
    def cavity(v,f,n,its):
        E=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]); A=sparse.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); P_=sparse.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
        a=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]); N_=np.zeros_like(v)
        for q in range(4):
            for c in range(3): N_[:,c]+=np.bincount(f[:,q],a[:,c],n)
        N_/=np.linalg.norm(N_,axis=1,keepdims=True)+1e-12; X=v.copy(); o=[]; k=0
        for it in its:
            while k<it: X=.5*X+.5*(P_@X); k+=1
            c=((X-v)*N_).sum(1); o.append(np.clip(c/(np.percentile(abs(c),94)+1e-9),-2,2))
        return o
    H=SEGMENTS(LEN,lookR,C)['a']['headspec']; np.savez(W+'headxf.npz',pos=H[0],R=H[1],k=H[2])
    for nm,(v,k,sh) in out.items():
        cv=cavity(v,sh.f[k],len(v),(6,60) if len(v)>3e5 else (2,18))
        d=sh.d
        for i_,s_ in SCAR.get(id(v),[]): cv[1][i_]=np.maximum(cv[1][i_],1.15*s_+cv[1][i_]*(1-s_)); cv[0][i_]+=.5*s_
        np.savez(f'{W}posed_{nm}.npz',v=v.astype(np.float32),f=sh.f[k],uv=sh.uv[k],vein=d['vein'],cav1=cv[0].astype(np.float32),cav2=cv[1].astype(np.float32),head=d['head'],jaw=d['jaw'],lip=d['lip'],nails=sh.w('m:nails').astype(np.float32),rest=d['rest'],hand=sum(sh.w(n) for n in sh.gn if n.startswith('w:') and not n.startswith(('w:trunk','w:upper','w:fore'))).astype(np.float32),tip=sum(sh.w(n) for n in sh.gn if n[2:-3] in FN and n[-3]=='2').astype(np.float32))
    # ---- fingers settle into the blanket
    B=np.load(W+'blanket.npz'); bv=B['v'].astype(float).copy(); va,_,sh=out['a']; hw_=sum(sh.w(n) for n in sh.gn if n.endswith('.R') and not n.startswith(('w:upper','w:fore'))); hv=va[(hw_>.5)]; t2=cKDTree(bv[:,:2]); dd,ii=t2.query(hv[:,:2]); gap=hv[:,2]-bv[ii,2]; print('hand gap min',gap.min().round(4),'p1',np.percentile(gap,1).round(4))
    th_=cKDTree(hv[:,:2]); dd,ii=th_.query(bv[:,:2],k=12); low=hv[ii,2].min(1); d0=dd[:,0]; pen=np.clip(bv[:,2]+.0045-low,0,.05)*(d0<.007); top=bv[:,2]>.5
    g=B['f']; E=np.vstack([g[:,[0,1]],g[:,[1,2]],g[:,[2,3]],g[:,[3,0]]]); A=sparse.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(len(bv),len(bv))).tocsr(); Pm=sparse.diags(1/np.asarray(A.sum(1)).ravel())@A; q=pen*top; m_=q.copy()
    for _ in range(14): q=np.maximum(m_,.5*q+.5*(Pm@q))
    bv[:,2]-=q; np.savez(W+'blanket_p.npz',v=bv.astype(np.float32),f=B['f'],uv=B['uv']); print('blanket pressed',q.max().round(4),(m_>0).sum())
    print('posed',round(time.time()-t0,1))
