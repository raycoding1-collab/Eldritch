"""Hand-built PBR maps for walls + ceiling. usage: 05_textures.py left|back|right|ceil|cloth"""
import numpy as np, sys, os
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as ndi
W=os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work'))+'/tex/'; MM=.0016
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def spec(h,w,beta,lo,hi,seed,an=(1,1)):
    """band-limited 1/f^beta noise, wavelengths lo..hi metres, unit variance"""
    r=np.random.default_rng(seed); fy=np.fft.fftfreq(h,MM)[:,None]*an[1]; fx=np.fft.rfftfreq(w,MM)[None]*an[0]; f=np.hypot(fx,fy); f[0,0]=1
    a=f**(-beta/2)*np.exp(-(f*lo)**2)*(1-np.exp(-(f*hi)**2)); n=np.fft.irfft2(np.fft.rfft2(r.normal(size=(h,w)))*a,s=(h,w)); return (n/n.std()).astype(np.float32)
def save(n,a,srgb=True):
    a=np.clip(a,0,1)
    if a.ndim==3: Image.fromarray((a**(1/2.2)*255+.5).astype(np.uint8) if srgb else (a*255).astype(np.uint8)).save(W+n+'.png')
    else: Image.fromarray((a*65535).astype(np.uint16)).save(W+n+'.png')
def bez(p,n=24):
    p=np.array(p,float); t=np.linspace(0,1,n)[:,None]; return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
def motif(TW,TH,ssn=4):
    """damask repeat. read it once as flowers; read it again as a face with a long open mouth."""
    w,h=TW*ssn,TH*ssn; im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); s=min(w,h*.77)
    def P(q,cx,cy,k=1.): return [(cx+x*s*k,cy+y*s*k) for x,y in q]
    def leaf(cx,cy,ang,L,B,fill=255,vein=True,curl=.25):
        a=np.array(bez([(0,0),(B,.25*L),(B*.8,.75*L),(curl*L*.4,L)])); b=np.array(bez([(curl*L*.4,L),(-B*.35,.8*L),(-B*.9,.3*L),(0,0)])); q=np.vstack([a,b]); c,s_=np.cos(ang),np.sin(ang); R=np.array([[c,-s_],[s_,c]])
        for sx in(1,-1):
            z=(q@R.T)*[sx,1]; d.polygon([(cx+(x+ox*0)*s,cy+y*s) for (x,y),ox in zip(z,[0]*len(z))] if sx==1 else [(2*cx0-cx+0+(x)*s,cy+y*s) for x,y in z],fill=fill)
            if vein: 
                m=(np.array(bez([(0,.06*L),(B*.1,.3*L),(B*.1,.7*L),(curl*L*.35,.93*L)]))@R.T)*[sx,1]; bx=cx if sx==1 else 2*cx0-cx; d.line([(bx+x*s,cy+y*s) for x,y in m],fill=0,width=max(2,int(s*.007)))
    for ox,oy in((.5,.5),(0,0),(1,0),(0,1),(1,1)):
        cx0,cy0=ox*w,oy*h
        # the mouth: tall seed-pod with a hollow
        for k,fl in((1.,255),(.80,0),(.66,150),(.50,0)):
            q=np.vstack([bez([(0,-.115*k),(.082*k,-.10*k),(.060*k,.14*k),(0,.175*k)]),bez([(0,.175*k),(-.060*k,.14*k),(-.082*k,-.10*k),(0,-.115*k)])]); d.polygon(P(q,cx0,cy0+.03*s),fill=fl)
        # the eyes: two almond buds
        for sx in(1,-1):
            for k,fl in((1.,255),(.62,0),(.30,255)):
                q=np.vstack([bez([(-.052*k,0),(-.02*k,-.034*k),(.03*k,-.030*k),(.058*k,-.012*k)]),bez([(.058*k,-.012*k),(.03*k,.022*k),(-.02*k,.030*k),(-.052*k,0)])])*[sx,1]; d.polygon(P(q,cx0+sx*.078*s,cy0-.150*s),fill=fl)
        leaf(cx0,cy0-.13*s,np.pi*.985,.20,.040); leaf(cx0+.03*s,cy0-.18*s,np.pi*.86,.19,.042); leaf(cx0+.085*s,cy0-.175*s,np.pi*.68,.17,.040)
        leaf(cx0+.085*s,cy0-.06*s,-np.pi*.42,.15,.042); leaf(cx0+.07*s,cy0+.05*s,-np.pi*.30,.19,.045); leaf(cx0+.045*s,cy0+.15*s,-np.pi*.17,.19,.040); leaf(cx0+.01*s,cy0+.20*s,-np.pi*.04,.13,.030)
        for a in range(7): d.ellipse(P([(-.010,-.010),(.010,.010)],cx0+np.sin(a*.42-1.26)*.235*s,cy0-.02*s-np.cos(a*.42-1.26)*.30*s),fill=220)
    # ogee ribbons
    y=np.linspace(-.05,1.05,220)
    for x0,ph in((.25,0),(.75,1)):
        x=x0+(.115*np.cos(2*np.pi*y)*(1 if ph==0 else -1)); 
        for off in(-.012,.012): d.line([((a+off)*w,b*h) for a,b in zip(x,y)],fill=230,width=max(2,int(s*.0075)))
        for a,b in list(zip(x,y))[::11]: d.ellipse([(a*w-s*.007,b*h-s*.007),(a*w+s*.007,b*h+s*.007)],fill=255)
    return np.asarray(im.resize((TW,TH),Image.LANCZOS),np.float32)/255
def cracks(h,w,seed,scale,wid=.0022,wob=.05):
    r=np.random.default_rng(seed); n=int(w*h*MM*MM/scale**2); pts=np.column_stack([r.random(n)*h,r.random(n)*w]); from scipy.spatial import cKDTree
    k=2; yy,xx=np.mgrid[0:h:k,0:w:k]; wy,wx=spec(h,w,3.2,.012,.4,seed+1)[::k,::k],spec(h,w,3.2,.012,.4,seed+2)[::k,::k]; q=np.column_stack([(yy+wy*wob/MM).ravel(),(xx+wx*wob/MM).ravel()])
    dd,_=cKDTree(pts).query(q,k=2,workers=2); e=((dd[:,1]-dd[:,0])*MM).reshape(yy.shape); e=ndi.zoom(e,k,order=1)[:h,:w]; e=np.pad(e,((0,h-e.shape[0]),(0,w-e.shape[1])),'edge'); return np.exp(-(e/wid)**2)
def plaster(h,w,seed):
    a=spec(h,w,2.2,.003,.6,seed); g=spec(h,w,.6,.0018,.01,seed+5); base=np.array([.34,.30,.24])[None,None]*(1+.10*a+.05*g)[...,None]; ht=.5+.05*a+.035*g; return base,ht
def damp(h,w,seed,top=.55):
    """stains: tide-lines, drips, black mould"""
    y=(np.arange(h)[:,None]*MM); n=spec(h,w,2.8,.004,1.2,seed); m=spec(h,w,1.9,.0025,.35,seed+3); col=spec(1,w,1.6,.006,.5,seed+9) if False else ndi.gaussian_filter1d(np.random.default_rng(seed+9).normal(size=w),6); col=col/col.std()
    lvl=ss(.2,1.6,n+1.15*np.exp(-y/top)*1.6-.55); tide=np.exp(-((lvl-.42)/.055)**2)+.5*np.exp(-((lvl-.68)/.04)**2); drip=ss(.8,2.2,col[None]+.35*m)*np.exp(-y/(.9+.5*np.sin(np.arange(w)*.05)[None]))*ss(-.6,.5,n+.8); mould=ss(1.35,2.9,m*.62+n*.95+2.1*np.exp(-y/.17)-.35)*(.55+.45*ss(-1,1,m))
    return lvl,tide,drip,mould
def wall(name,Lm,Hm,seed,door=None,window=None,ghost=None,tears=()):
    w,h=int(round(Lm/MM)),int(round(Hm/MM)); y=(np.arange(h)[:,None])*MM; x=(np.arange(w)[None])*MM           # y from the ceiling down
    TW,TH=300,390; M=np.tile(motif(TW,TH),(h//TH+2,w//TW+2)); 
    sx,sy=spec(h,w,2.6,.02,1.,seed+30)*.8,spec(h,w,2.6,.02,1.,seed+31)*.8; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); strip=np.floor(x/.52).astype(int); jit=np.random.default_rng(seed).integers(-3,4,size=64)[strip%64]
    M=ndi.map_coordinates(M,[yy+sy+8+jit,xx+sx+8],order=1); fade=spec(h,w,2.4,.004,.9,seed+7); fine=spec(h,w,.9,.0016,.02,seed+8); fibre=spec(h,w,.7,.0016,.012,seed+10,(1,.25))
    worn=ss(.2,2.0,fade+.7*fine); M=M*(1-.55*worn); seam=np.exp(-((x-(np.round(x/.52)*.52))/.0016)**2)
    A=np.array([.108,.118,.088])*(1+.16*fade+.05*fine)[...,None]; B=np.array([.205,.180,.112])*(1+.12*fade)[...,None]; C=A*(1-M[...,None])+B*M[...,None]
    ht=.62+.030*M+.018*fibre+.012*fade-.10*seam; ro=.62-.16*M+.05*fine
    lvl,tide,drip,mould=damp(h,w,seed+50)
    C*=(1-np.clip(lvl*.38,0,.6))[...,None]; C=C*(1-np.clip(tide*.80,0,.85))[...,None]+np.array([.095,.058,.026])*np.clip(tide*.80,0,.85)[...,None]; C=C*(1-.6*drip[...,None])+np.array([.060,.040,.022])*.6*drip[...,None]
    if ghost:      # where a crucifix hung for eighty years the paper never faded
        gx,gy,gs=ghost; gm=np.maximum(ss(.019,.014,abs(x-gx))*ss(gs*.62,gs*.60,abs(y-gy)),ss(.019,.014,abs(y-(gy-gs*.22)))*ss(gs*.40,gs*.38,abs(x-gx)))*np.ones((h,w)); C=C*(1-.75*gm[...,None])+(np.array([.17,.20,.135])*(1-M[...,None])+np.array([.34,.29,.17])*M[...,None])*.75*gm[...,None]
    C=C*(1-.93*mould[...,None])+np.array([.010,.011,.009])*.93*mould[...,None]; ro+=.25*mould; ht+=.03*mould*(1+fine*.5)
    # torn paper -> plaster
    P,ph=plaster(h,w,seed+70); cr=cracks(h,w,seed+71,.35); P*=(1-.75*cr)[...,None]; P*=(1-.45*lvl)[...,None]; P=P*(1-.55*tide[...,None])+np.array([.12,.075,.035])*.55*tide[...,None]; P=P*(1-.85*mould[...,None])+.011*.85*mould[...,None]
    T=np.full((h,w),9.,np.float32); jag=spec(h,w,2.0,.002,.25,seed+80)
    for (tx,ty,tw,tl) in tears:
        prof=tw*(1-.45*np.clip((y-ty)/tl,0,1)); dx=abs(x-tx-.05*np.clip((y-ty)/tl,0,1))-prof/2; dy=np.maximum(ty-y,y-ty-tl); T=np.minimum(T,np.maximum(dx,dy)+jag*.010)
    T+= 0; small=ss(1.9,2.25,spec(h,w,2.1,.003,.5,seed+90)+.35*lvl); edge=T.copy(); tm=np.maximum(ss(.002,-.002,T),small)
    lip=np.exp(-((T-.004)/.0045)**2); C=C*(1-.55*lip[...,None])+np.array([.36,.33,.27])*.55*lip[...,None]
    C=C*(1-tm[...,None])+P*tm[...,None]; ht=ht*(1-tm)+(ph*.55+.06-.18*cr)*tm; ht+=.05*lip*(1-tm); ro=ro*(1-tm)+.82*tm
    # grime settles low + corners
    gr=ss(Hm-1.0,Hm-.2,y)*.45+.5*np.exp(-x/.07)+.5*np.exp(-(Lm-x)/.07); C*=(1-np.clip(gr*(.8+.2*fade),0,.75))[...,None]
    save(name+'_col',C); save(name+'_h',ht); save(name+'_r',np.clip(ro,.2,.95)); print(name,C.shape,C.mean().round(3))
def ceil(name,Lm,Hm,seed,focus):
    w,h=int(Lm/MM/1.25),int(Hm/MM/1.25); m=MM*1.25; Hm_,Lm_=Lm,Hm; y=np.arange(h)[:,None]*m; x=np.arange(w)[None]*m; P,ph=plaster(h,w,seed); P=P*np.array([1.18,1.17,1.15]); n=spec(h,w,2.6,.004,1.0,seed+1); f2=spec(h,w,1.6,.002,.2,seed+2)
    r=np.hypot(x-focus[0],(y-focus[1])*.85)+.16*n+.03*f2; cr=np.maximum(cracks(h,w,seed+3,.60,.0050),.9*cracks(h,w,seed+4,.19,.0036)*ss(.95,.25,r)); brown=ss(1.25,.35,r); rings=sum(a*np.exp(-((r-c)/.018)**2) for c,a in((1.14,.8),(.93,.5),(.76,.8),(.55,.6)))
    P=P*(1-.48*brown[...,None]*np.array([.75,1,1.25])); P=P*(1-.6*np.clip(rings,0,1)[...,None])+np.array([.13,.075,.030])*.6*np.clip(rings,0,1)[...,None]
    edge_=np.minimum(np.minimum(x,Hm_-x),np.minimum(y,Lm_-y)); mould=ss(1.0,2.3,f2*.55+1.9*np.exp(-(r/.40)**2)+1.7*np.exp(-edge_/.16)+.45*n-.25)*(.5+.5*ss(-1,1,f2)); P=P*(1-.95*mould[...,None])+np.array([.010,.010,.008])*.95*mould[...,None]
    flake=ss(1.5,1.62,spec(h,w,2.2,.0025,.35,seed+6)+.5*brown); P=P*(1-.35*flake[...,None]); P*=(1-.9*np.clip(cr*1.4,0,1))[...,None]; save(name+'_col',P); save(name+'_h',ph*.8-.3*cr-.09*flake+.05*n+.1); save(name+'_r',np.clip(.85-.25*brown*ss(0,1,n+.3),.2,.95)); print(name,P.shape,P.mean().round(3))
k=sys.argv[1]
if k=='left': wall('left',4.85,2.45,100,tears=[(1.55,-.05,.30,.95),(3.05,-.05,.20,.55),(3.72,.55,.13,.42)])           # u: from y=-.5 to 4.35
if k=='back': wall('back',3.8,2.45,200,ghost=(2.62,.80,.40),tears=[(1.62,-.05,.24,.70),(2.12,.28,.10,.35),(3.45,-.05,.26,1.05)])
if k=='right': wall('right',4.85,2.45,300,tears=[(.95,-.05,.22,.75),(2.75,-.05,.16,.50),(4.05,.2,.18,.6)])
if k=='ceil': ceil('ceil',3.8,4.85,400,(1.9+.12,.5+2.62))
