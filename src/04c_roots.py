"""where it touches the house, the house grows into it: hanging cords + filaments creeping over the ceiling and down the wall"""
import numpy as np, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from noise3 import noise
W=os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work'))+'/'; r=np.random.default_rng(4); H=2.45
cz=lambda x,y:H-.035*np.exp(-(((x-.12)/.65)**2+((y-2.62)/.65)**2))
d=np.load(W+'posed_a.npz'); v=d['v'].astype(float); u=np.unique(d['f']); q=v[u]; hd=d['head'][u]
m=(q[:,2]>2.16)&(hd<.35)&(q[:,1]>2.30)&(abs(q[:,0]-.13)<.46); q=q[m]; P,Rr=[],[]
C0=np.array([.13,2.58])
def creep(p,ang,rad,L,depth):
    pts=[];rs=[];n=int(L/.012);x,y=p; s=r.random()*90; w0=rad
    for k in range(n):
        t=k/n; ang+=noise(np.array([[s,k*.055,depth*3.3]]))[0]*.33+noise(np.array([[s+40,k*.21,1.]]))[0]*.22; x+=.012*np.cos(ang); y+=.012*np.sin(ang); rr=w0*(1-t)**.75*(1+.28*noise(np.array([[s,k*.33,5.]]))[0])+.0004
        if y>4.33: 
            zz=H-(y-4.33)*1.0-.01; pts.append([x,4.345-rr*.5,zz])
        elif x<-1.88 or x>1.88: zz=H-(abs(x)-1.88)-.01; pts.append([np.sign(x)*(1.895-rr*.5),y,zz])
        else: pts.append([x,y,cz(x,y)-rr*.45])
        rs.append(rr)
        if depth<3 and k>3 and r.random()<(.055 if depth==0 else .040): creep((x,y),ang+r.choice([-1,1])*r.uniform(.35,.95),rr*r.uniform(.45,.75),L*(1-t)*r.uniform(.35,.8),depth+1)
    if len(pts)>4: P.append(np.array(pts)); Rr.append(np.array(rs))
for i in range(30): a=i/30*2*np.pi+r.normal()*.15; o=r.uniform(.03,.26); creep(C0+[o*np.cos(a)*1.3,o*np.sin(a)],a,r.uniform(.0028,.0085),r.uniform(.55,1.9)*(1.15 if np.sin(a)<0 else 1),0)
for i in range(64):      # cords from its back up into the plaster
    a=q[r.integers(len(q))]; e=C0+(a[:2]-C0)*r.uniform(1.1,2.1)+r.normal(size=2)*.09; e=np.array([*e,cz(*e)+.004]); n=34; t=np.linspace(0,1,n)[:,None]; g=np.linalg.norm(e-a); c=a*(1-t)+e*t; c[:,2]-=np.sin(np.pi*t[:,0])*g*r.uniform(-.02,.22); s=r.random()*50; c[:,:2]+=np.column_stack([noise(np.column_stack([t*3,t*0+s,t*0])),noise(np.column_stack([t*3,t*0+s+9,t*0]))])*.03*np.sin(np.pi*t)
    b=r.uniform(.0008,.0042); tt=t[:,0]; P.append(c); Rr.append(b*(.35+1.9*np.exp(-(tt/.10)**2)+1.7*np.exp(-((1-tt)/.12)**2)+.25*noise(np.column_stack([tt*9,tt*0+s,tt*0]))))
np.savez(W+'roots.npz',p=np.array(P,dtype=object),r=np.array(Rr,dtype=object)); print('roots',len(P),sum(map(len,P)))
