"""Rest-pose sculpt of the shell: starve the body onto its skeleton, seal the senses, unhinge the jaw."""
import numpy as np, sys, os, time
from scipy.spatial import cKDTree
from scipy import sparse
from scipy.sparse.linalg import splu
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from noise3 import *
W=os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work'))+'/'
LV=int(sys.argv[1]) if len(sys.argv)>1 else 3
b=np.load(f'{W}male{LV}.npz'); V0=b['v'].astype(float); F=b['f']; G={n:b['g'][:,i].astype(float) for i,n in enumerate(b['gn'])}
J=dict(np.load(W+'joints.npz')); sk=np.load(W+'skel.npz'); N=len(V0); T0=time.time()
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def rbf(p,c,r): return np.exp(-((p-np.asarray(c))**2).sum(1)/(r*r))
E=np.unique(np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,3]],F[:,[3,0]]]),1),axis=0)
A=sparse.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(N,N)).tocsr()
D=sparse.diags(1/np.asarray(A.sum(1)).ravel()); P=D@A
def smooth(X,it,w=1.):
    w=w if np.isscalar(w) else (w if X.ndim==1 else w[:,None])
    for _ in range(it): X=X+w*.5*(P@X-X)
    return X
def normals(v):
    n=np.zeros_like(v); a=np.cross(v[F[:,2]]-v[F[:,0]],v[F[:,3]]-v[F[:,1]])
    for k in range(4): 
        for c in range(3): n[:,c]+=np.bincount(F[:,k],a[:,c],N)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def sample(v,f,h=.0012,seed=0):
    r=np.random.default_rng(seed); q=f[f[:,3]>=0]; t=np.vstack([f[:,:3],q[:,[0,2,3]]]); a,b_,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
    ar=.5*np.linalg.norm(np.cross(b_-a,c-a),axis=1); n=r.poisson(ar/(h*h)*1.2); i=np.repeat(np.arange(len(t)),n); u=r.random((len(i),2)); s=np.sqrt(u[:,:1])
    return np.vstack([v,a[i]*(1-s)+b_[i]*s*(1-u[:,1:])+c[i]*s*u[:,1:]])
def bone(n): return sk[n+'|v'].copy(),sk[n+'|f']
def seg_map(v,a,b_,A_,B_,k=1.):
    """similarity-ish map taking bone axis a->b onto A->B (stretch along, k across)"""
    d=b_-a; L=np.linalg.norm(d); d/=L; Dd=B_-A_; M=np.linalg.norm(Dd); Dd/=M
    c=np.cross(d,Dd); s=np.linalg.norm(c); co=d@Dd; K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]); R=np.eye(3)+K+K@K*((1-co)/(s*s+1e-12))
    p=v-a; t=p@d; perp=p-np.outer(t,d); return A_+np.outer(t*M/L,Dd)+k*(perp@R.T)
import hashlib
_key=hashlib.md5(open(__file__).read().split('\n#<ST'+'ARVE>')[1].split('\n#</ST'+'ARVE>')[0].encode()).hexdigest()[:8]; _c=f'{W}starve{LV}_{_key}.npz'
#<STARVE>
if os.path.exists(_c):
    _d=dict(np.load(_c)); V,headw,nose,lips=_d['V'],_d['headw'],_d['nose'],_d['lips']; x,y,z=V0.T
else:
    # ---------- skeleton placed inside the body ----------
    sc=.955; off=np.array([0,.012,0]); fitb=lambda v:(v+[7.411,0,0])*sc+off
    trunk=[]; 
    for k in sk.files:
        n=k[:-2]
        if k.endswith('|v') and any(s in n for s in('ripcage','spine','scapula','clavicle','GEO-skeletion.hip','sacral')): v,f=bone(n); trunk.append(sample(fitb(v),f))
    trunk=np.vstack(trunk)
    JS={sd:np.array([.172*sx,.006,1.352]) for sd,sx in(('L',1),('R',-1))}
    arm={}
    for sd in 'LR':
        o=lambda n: fitb(sk[f'GEO-skeletion.{n}.{sd}|o'][None])[0]
        s0,e0,w0=o('arm_humerus'),o('arm_radius'),o('metacarpal.middle'); pts=[]
        v,f=bone(f'GEO-skeletion.arm_humerus.{sd}'); pts.append(sample(seg_map(fitb(v),s0,e0,JS[sd],J['elbow.'+sd]),f))
        for n in('arm_radius','arm_ulna'): v,f=bone(f'GEO-skeletion.{n}.{sd}'); pts.append(sample(seg_map(fitb(v),e0,w0,J['elbow.'+sd],J['wrist.'+sd]),f))
        arm[sd]=np.vstack(pts)
    v,f=bone('Skull - Realistic'); hd=V0[(V0[:,2]>1.60)]; c=v[v[:,2]>v[:,2].max()-.085]
    S=((hd.max(0)-hd.min(0))-.010)/(c.max(0)-c.min(0)); S[2]=S[:2].mean(); v=v*S
    c=v[v[:,2]>v[:,2].max()-.085]; v+=[0,(hd[:,1].max()+hd[:,1].min()-c[:,1].max()-c[:,1].min())/2,hd[:,2].max()-.005-v[:,2].max()]
    print('skull scale',S.round(3),'bbox',v.min(0).round(3),v.max(0).round(3)); skull=sample(v,f,.001); np.savez(W+'skullfit.npz',v=v,f=f)
    # ---------- 1. starve ----------
    armw={sd:sum(G[k] for k in G if k.startswith('w:') and k.endswith('.'+sd)) for sd in 'LR'}
    handw=sum(G[k] for k in G if k.startswith('w:') and not k.endswith('trunk') and not k.startswith(('w:upper','w:fore')))
    x,y,z=V0.T; headw=ss(1.455,1.50,z+.35*np.clip(-(y+.02),0,.1))*(1-armw['L']-armw['R'])
    legw=G['m:legs']
    def march(V,dirs,emax,tree,thr,steps=26):
        g=np.zeros(len(V)); act=emax>1e-4
        for k in range(steps):
            d,_=tree.query(V[act]+dirs[act]*g[act,None],workers=4); st=np.clip(d-(thr[act] if not np.isscalar(thr) else thr),0,None)*.8
            g[act]=np.minimum(g[act]+st,emax[act])
        return g
    V=V0.copy()
    # trunk: collapse toward an axis just in front of the spine
    ys=np.interp(z,[.75,.95,1.1,1.25,1.35,1.42,1.5],[.02,.02,.035,.02,.02,-.005,-.02])
    ax=np.c_[np.clip(x,-.05,.05)*.6,ys,z]; d=ax-V0; dl=np.linalg.norm(d,axis=1)+1e-9; dirs=smooth(d/dl[:,None],6)
    belly=ss(1.17,1.08,z)*ss(.90,1.0,z)*ss(.05,-.05,y)
    e=(.050+.055*belly)*(1-headw)*(1-ss(.35,.75,armw['L']+armw['R'])); neck=ss(1.40,1.45,z)*(1-headw); e=e*(1-neck)+neck*.017
    e*=1-ss(.90,.80,z)*.6; e=np.minimum(e,dl*.78)
    thr=.0080+.0025*ss(1.05,.95,z)
    g=march(V0,dirs,smooth(e,8),cKDTree(trunk),thr); g=smooth(g,3); V+=dirs*g[:,None]
    print('trunk',round(time.time()-T0,1))
    for sd in 'LR':
        s,el,wr=JS[sd],J['elbow.'+sd],J['wrist.'+sd]
        def cl(p,a,b_): t=np.clip(((p-a)@(b_-a))/((b_-a)@(b_-a)),0,1); return a+np.outer(t,b_-a)
        m=armw[sd]>.02; p=V[m]; c1,c2=cl(p,s,el),cl(p,el,wr); q=np.where((np.linalg.norm(p-c1,axis=1)<np.linalg.norm(p-c2,axis=1))[:,None],c1,c2)
        d=q-p; dl=np.linalg.norm(d,axis=1)+1e-9; full=np.zeros((N,3)); full[m]=d/dl[:,None]; full=smooth(full,5)
        em=np.zeros(N); em[m]=np.minimum(.030,dl*.74); em*=ss(.15,.75,armw[sd])*(1-ss(-.1,.55,smooth(handw,int(26*4**(LV-2))))); em=smooth(em,8*4**(LV-2))
        g=march(V,full,em,cKDTree(arm[sd]),.0072); g=smooth(g,6); V+=full*g[:,None]
    # hands: thin the digits around their own bones, leave joints knobbly
    FN=['little','ring','middle','index','thumb']
    for sd in 'LR':
        for fn in FN:
            for j in range(3):
                a,b_=J[f'{fn}{j}.{sd}'],J[f'{fn}{j+1}.{sd}']; w=G[f'w:{fn}{j}.{sd}']; m=w>.01; p=V[m]
                t=((p-a)@(b_-a))/((b_-a)@(b_-a)); c=a+np.outer(np.clip(t,0,1),b_-a); knob=np.exp(-((t-0)/.2)**2)+(np.exp(-((t-1)/.2)**2) if j<2 else 0)
                k=.24*(1-.8*np.clip(knob,0,1)); V[m]+=(c-p)*(w[m]*k*(1-.85*G['m:nails'][m]))[:,None]
    # ---------- 2. head ----------
    hc=np.array([0,-.02,1.565]); nn=normals(smooth(V,6)); lips=np.clip(G['m:lipU']+G['m:lipL'],0,1); 
    nose=np.clip(rbf(V0,[0,-.150,1.548],.022)*1.6+rbf(V0,[0,-.142,1.565],.015),0,1); ear=np.clip(G['m:ears'],0,1)
    mouth=rbf(V0,[0,-.135,1.500],.034)
    cheek=sum(rbf(V0,[s*.050,-.088,1.512],.026) for s in(1,-1)); temple=sum(rbf(V0,[s*.072,-.065,1.605],.028) for s in(1,-1))
    eh=headw*(.0075+.017*cheek+.006*temple)*(1-.9*nose)*(1-.95*np.clip(mouth*1.3,0,1))*(1-ear)*(1-np.clip(lips*2,0,1)); eh[np.linalg.norm(V0-hc,axis=1)<.055]=0
    g=march(V,-nn,smooth(eh,4),cKDTree(skull),.0035,18); V+=-nn*smooth(g,4)[:,None]; print('head',round(time.time()-T0,1))
    np.savez(_c,V=V,headw=headw,nose=nose,lips=lips)
#</STARVE>
# biharmonic membrane: seal eyes + melt ears
def membrane(V,sel,k=2):
    L=P-sparse.identity(N); L2=(L@L).tocsr(); i=np.nonzero(sel)[0]; o=np.nonzero(~sel)[0]; M=L2[i]; lu=splu(M[:,i].tocsc()); R=V.copy(); rhs=-(M[:,o]@V[o]); R[i]=np.column_stack([lu.solve(rhs[:,c]) for c in range(3)]); return R
eyeC={s:np.array([s*.032,-.118,1.574]) for s in(1,-1)}
sel=np.zeros(N,bool)
for s,c in eyeC.items():
    q=(V0-c)/[.021,.030,.0145]; sel|=((q**2).sum(1)<1)&(y<-.085)
    sel|=(G['m:eyebag']>.02)&(np.sign(x)==s)
R=membrane(V,sel); wS=smooth(sel.astype(float),6); V=np.where(sel[:,None],R,V)
for s,c in eyeC.items():          # sink the sockets; leave the ghost of a lid seam
    q=(V0-c)/[.021,1,.017]; r=np.sqrt(q[:,0]**2+q[:,2]**2); m=(y<-.07)*headw
    r=np.sqrt(((V[:,0]-c[0])/.022)**2+((V[:,2]-c[2]-.001)/.0175)**2)
    V[:,1]+=.0125*np.exp(-(r/.92)**4)*m
    seam=np.exp(-((V[:,2]-(c[2]-.0035+5.5*(V[:,0]-c[0])**2))/.0011)**2)*ss(1.,.6,abs(V[:,0]-c[0])/.0165)*m; V[:,1]+=.0016*seam
selE=(G['m:ears']>.35); Re=membrane(V,selE); V=np.where(selE[:,None],V*.22+Re*.78,V)
# nose: starved, blade-thin
V[:,1]+=.004*nose*headw; V[:,0]*=1-.20*nose*headw
# ---------- 3. jaw ----------
hin=np.array([0,-.030,1.545])                         # tmj axis
vy,vz=V[:,1]-hin[1],V[:,2]-hin[2]; th=np.degrees(np.arctan2(vz,-vy)); r=np.hypot(vy,vz)      # 0 = straight ahead, negative = below
mth=np.degrees(np.arctan2(1.5005-hin[2],-(-.135-hin[1])))
# trace the true lip seam: border ring between the mouth-bag/upper-lip patch and the face
lu=G['m:lipU']; ring=np.nonzero((lu>.05)&(lu<.95)&(V0[:,1]<-.105)&(V0[:,2]<1.512))[0]; q=V0[ring]; q=q[np.argsort(q[:,0])]
cor=np.percentile(abs(q[:,0]),98); bx=np.linspace(-cor,cor,25); zl=np.array([np.median(q[abs(q[:,0]-t)<cor/9,2]) for t in bx]); zline=np.interp(V0[:,0],bx,zl); yl=np.array([np.median(q[abs(q[:,0]-t)<cor/9,1]) for t in bx]); yline=np.interp(V0[:,0],bx,yl)
c=np.clip(abs(V0[:,0])/cor,0,1); inm=abs(V0[:,0])<cor*1.02
up=np.clip(lu,0,1)>.5; bag=(V0[:,1]>yline+.004)&(np.abs(V0[:,0])<.04)&((lu>.5)|(G['m:lipL']>.5))
isU=inm&(V0[:,1]<-.09)&(up|(V0[:,2]>zline+.0009)); isL=inm&(V0[:,1]<-.09)&~isU
back=ss(0,.075,V0[:,1]-yline)+ss(.9,2.0,abs(V0[:,0])/cor)*.8; wid=3+30*np.clip(back,0,1.2)
w=ss(1,-1,(th-mth)/wid); k=.5*ss(.25,1.,c)
prox=np.exp(-((V0[:,2]-zline)/.011)**2)*inm*(V0[:,1]<-.09)
prox=np.exp(-((V0[:,2]-zline)/.009)**2)*ss(1.5,1.05,abs(V0[:,0])/cor)*(V0[:,1]<yline+.03)*headw
near=(abs(V0[:,2]-zline)<.0062)&(abs(V0[:,0])<cor*1.3)&(V0[:,1]<-.05); inbag=(lu>.02)|(G['m:lipL']>.02); bagU=(V0[:,2]>zline+.0075)&inbag; bagL=(V0[:,2]<zline-.0075)&inbag
fz_=ss(1.55,.95,abs(V0[:,0])/cor)*ss(.05,.02,V0[:,1]-yline)*headw; w=w*(1-fz_)+fz_*(V0[:,2]<zline)
w=np.where(bagU,0.,np.where(bagL,1.,w)); fr=near|(inbag&~bagU&~bagL); i=np.nonzero(fr)[0]; o=np.nonzero(~fr)[0]; Lp=(sparse.identity(N)-P).tocsr()[i]; w[i]=splu(Lp[:,i].tocsc()).solve(-(Lp[:,o]@w[o]))
isU=near&(w<.5); isL=near&(w>=.5)
neckf=ss(1.460,1.503,V0[:,2]+.42*np.clip(-(V0[:,1]+.055),0,.1)); w*=neckf*ss(-.004,.050,-vy+.35*np.clip(-vz,0,1)); w*=headw
pin=np.clip(np.maximum(prox*1.5*(isU|isL),inbag*.9),0,1); w=w*pin+(1-pin)*smooth(w,70*4**(LV-2)); w=smooth(w,5*4**(LV-2),.8*(1-pin)+.12); print('corner',cor.round(4))
np.savez(W+f'rest{LV}.npz',v=V,w=w); OPEN,DROP=np.radians(32),.052
def jaw(p,w,OPEN=OPEN,DROP=DROP):
    a=w*OPEN; y_,z_=p[:,1]-hin[1],p[:,2]-hin[2]; c,s=np.cos(a),np.sin(a)
    q=p.copy(); q[:,1]=hin[1]+c*y_-s*z_; q[:,2]=hin[2]+s*y_+c*z_; q[:,2]-=DROP*w*w; q[:,1]-=.017*w*w; return q
Vj=jaw(V,w); gap=np.linalg.norm(Vj-V,axis=1)
# skin dragged between the jaws: hollow in + draw corners
mid=4*w*(1-w); m=mid*ss(-.01,-.05,V[:,1])*headw; Vj[:,0]*=1-.06*m
low=ss(.6,1,w); Vj[:,0]*=1-.04*low
t=abs(V0[:,0])/cor; mo=np.exp(-((V0[:,2]-1.4985)/.026)**2)*ss(.012,-.045,V0[:,1]+.075)*headw; dx=ss(0,1,t)*(1-ss(1.,2.3,t))
Vj[:,0]+=np.sign(V0[:,0])*.0135*mo*dx; Vj[:,1]+=.006*mo*dx                      # tear the mouth wide
rz=Vj[:,2]-1.50; Vj[:,0]+=w*headw*(.0075-.10*np.clip(-rz,0,.2)*1.0); Vj[:,2]+=w*headw*Vj[:,0]*.10   # jaw is dislocated, hangs off to one side
Vj=smooth(Vj,10*4**(LV-2),np.clip(m*1.3,0,1)*(1-pin))
# ---------- 4. cranium: drawn up and back like something pulled it out of a mould ----------
u=np.clip(Vj[:,2]-1.585,0,None); hw=headw
Vj[:,2]+=hw*(.20*u+1.1*u*u); Vj[:,1]+=hw*(.55*u+2.2*u*u)*.8; Vj[:,0]*=1-hw*np.clip(1.1*u,0,.12); Vj[:,0]+=hw*(1.3*u*u)
# whole face lengthened a little
fz=Vj[:,2]-1.545; Vj[:,2]+=hw*.12*fz; Vj[:,0]*=1-.05*hw
# ---------- 5. living irregularity ----------
nn=normals(smooth(Vj,4*4**(LV-2))); wob=np.c_[noise(V0*9+3),noise(V0*9+40),noise(V0*9+90)]*.0045+np.c_[noise(V0*22+3),noise(V0*22+40),noise(V0*22+90)]*.0014
lipm=smooth(np.clip(prox*(isU|isL),0,1),6); Vj+=wob*(headw*(1-.6*lipm))[:,None]+.4*wob*(1-headw)[:,None]
scalp=ss(1.585,1.62,V0[:,2])*headw; Vj+=nn*((fbm(V0*38,3)*.0011)*scalp)[:,None]
hands=smooth(handw2:=sum(G[k] for k in G if k.startswith('w:hand')),4); armsm=sum(G[k] for k in G if k.startswith(('w:fore','w:upper')))
vein=ridges(V0*[26,26,15],.55,.050)*ss(-.1,.35,noise(V0*7+60)); vm=np.clip(.9*scalp*ss(.0,.03,abs(V0[:,0])-.02)+.8*hands+.75*armsm+.25*(1-headw-armsm-hands),0,1)*(1-lipm)
Vj+=nn*(smooth(vein,1)*vm*.0019)[:,None]
# tendons + crepe skin: cords running along every starved limb, cross-wrinkles gathering at the joints
JS_={'L':np.array([.172,.006,1.352]),'R':np.array([-.172,.006,1.352])}; ten=np.zeros(N)
for sd in 'LR':
    for nm,a_,b_ in(('w:upper.',JS_[sd],J['elbow.'+sd]),('w:fore.',J['elbow.'+sd],J['wrist.'+sd])):
        ww=G[nm+sd]; ax=b_-a_; ln=np.linalg.norm(ax); ax/=ln; q=V0-a_; t=q@ax/ln; pq=q-np.outer(q@ax,ax); e1=np.cross(ax,[0,1,0]); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1); ph=np.arctan2(pq@e2,pq@e1)
        c1=noise(np.column_stack([np.cos(ph)*1.9,np.sin(ph)*1.9,t*1.6+(3 if 'fore' in nm else 0)])); c2=noise(np.column_stack([np.cos(ph)*4.6,np.sin(ph)*4.6,t*2.6+11])); wr=noise(np.column_stack([np.cos(ph)*1.2,np.sin(ph)*1.2,t*30+7]))
        jn=np.exp(-((t-1)/.10)**2)+np.exp(-(t/.10)**2); ten+=ww*((1-abs(c1)*2.6)*.0021+(1-abs(c2)*2.4)*.0010+wr*.0011*np.clip(jn,0,1))
trk=1-headw-sum(G[k] for k in G if k.startswith('w:') and not k.endswith('trunk')); an_=np.arctan2(V0[:,0],V0[:,1]-.02); bl=trk*np.maximum(ss(1.16,1.09,V0[:,2]),ss(1.40,1.44,V0[:,2]))
ten+=bl*((1-abs(noise(np.column_stack([np.cos(an_)*3.4,np.sin(an_)*3.4,V0[:,2]*7]))*2.5))*.0024+(1-abs(noise(np.column_stack([np.cos(an_)*8,np.sin(an_)*8,V0[:,2]*11]))*2.4))*.0010)
Vj+=nn*smooth(ten,2*4**(LV-2))[:,None]
# skin pulled between the jaws tears into cords
cord=noise(np.c_[np.arctan2(V0[:,0],-(V0[:,1]+.05))*7.5,V0[:,2]*6,V0[:,0]*0]); Vj+=nn*(cord*.0035*np.clip(4*w*(1-w),0,1)*headw*(1-lipm))[:,None]
# mouth-opening frame, shared with the inner face; then clear the neck out of the throat's way
lm=(lipm>.5)&(abs(V0[:,0])<.004); q=Vj[lm]; q=q[np.argsort(q[:,2])]; k_=max(6,len(q)//12); lo_,hi_=q[:k_].mean(0),q[-k_:].mean(0); inner=(lipm>.5)&(abs(Vj[:,2]-(lo_[2]+hi_[2])/2)<.004)
MC=(lo_+hi_)/2; MC[0]=Vj[inner,0].mean(); MU=(hi_-lo_)*[0,1,1]; MH=np.linalg.norm(MU)/2; MU/=2*MH; MO=np.array([0,-MU[2],MU[1]]); MO*=-np.sign(MO[1]); MW=np.percentile(abs(Vj[inner,0]-MC[0]),8); print('mouth c',MC.round(4),'up',MU.round(3),'half h/w',MH.round(4),MW.round(4))
lx,lu_,ld=Vj[:,0]-MC[0],(Vj-MC)@MU,(Vj-MC)@MO; wall=-.088+.016*(lx/.05)**2; m_=ss(.052,.036,abs(lx))*ss(MH*1.35,MH*.95,abs(lu_))*(V0[:,1]>-.095)*ss(.9,.6,w)*(ld<-.012)*(1-bagU*1.)*(1-bagL*1.); m_=smooth(m_,8)
la_=np.arctan2(lu_/MH,lx/MW); pk=np.column_stack([np.cos(la_)*9,np.sin(la_)*9,ld*30]); crk=(1-abs(noise(pk*[1.7,1.7,.4]+8))*2.4)*.0011+(1-abs(noise(pk*[4.4,4.4,.5]+28))*2.4)*.0007; Vj+=nn*(crk*np.clip(lipm*1.6,0,1))[:,None]*1.25-nn*(.0010*lipm)[:,None]
push_=np.clip(ld-wall,0,None)*m_; Vj-=np.outer(smooth(push_,5),MO); print('neck cleared',push_.max().round(4))
# remove the old mouth bag and eye bags -> a real throat gets built behind the lips
bagv=((lu>.98)|(G['m:lipL']>.98))&(V0[:,1]>yline+.0075); keep=~bagv[F].any(1); print('cut faces',(~keep).sum())
hb=np.clip(headw+w,0,1)>1e-3; vb=np.where(hb[:,None],V,Vj); np.savez(W+f'sculpt{LV}.npz',vb=vb.astype(np.float32),v=Vj.astype(np.float32),f=F[keep],uv=b['uv'].reshape(-1,4,2)[keep],vein=(vein*vm).astype(np.float32),rest=V0.astype(np.float32),lip=lipm.astype(np.float32),jaw=w.astype(np.float32),head=headw.astype(np.float32),g=b['g'],gn=b['gn'],hin=hin,MC=MC,MU=MU,MO=MO,MH=MH,MW=MW)
print('done',round(time.time()-T0,1),'jaw gap',gap.max().round(3))
