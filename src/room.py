from lib import *; from nodes import T
TX=WORK+'/tex/'; H=2.45; X0,X1,Y0,Y1=-1.9,1.9,-.5,4.35
def paper_mat(n,peel=False):
    t=T('wall_'+n); uv=t.coord('UV'); c=t.img(TX+n+'_col.png',uv); h=t.img(TX+n+'_h.png',uv,True); r=t.img(TX+n+'_r.png',uv,True); P=t.coord('Object'); f=t.noise(P,240,4)
    if peel:
        g=t.n('ShaderNodeNewGeometry').outputs['Backfacing']; back=t.mix(t.ramp(t.noise(P,14,5),.35,.7),(.30,.235,.15),(.13,.085,.045)); c=t.mix(g,c,back)
        return t.out(t.pbr(Base_Color=c,Roughness=.75,Normal=t.bump(f,.001,.5),Subsurface_Weight=0.))
    b=t.bump(h,.012,.9); b=t.bump(f,.0008,.35,b); return t.out(t.pbr(Base_Color=c,Roughness=r,Specular_IOR_Level=.35,Normal=b))
def wood(name,a=(.050,.026,.014),b_=(.105,.058,.030),axis=1,rough=(.35,.62),chip=None,worn=.35):
    t=T(name); P=t.coord('Object'); rnd=t.n('ShaderNodeObjectInfo').outputs['Random']; P=t.n('ShaderNodeVectorMath',dict(operation='ADD'),i0=P,i1=t.n('ShaderNodeCombineXYZ',i0=t.mul(rnd,37.),i1=t.mul(rnd,91.),i2=t.mul(rnd,53.)).outputs[0]).outputs[0]
    s=[14,14,14]; s[axis]=.9; q=t.scale(P,tuple(s)); g=t.noise(q,2.2,6,.62,.9); f=t.noise(t.scale(P,tuple(95 if i!=axis else 3.5 for i in range(3))),2,3); c=t.mix(t.ramp(g,.36,.64),a,b_); c=t.mix(t.mul(t.ramp(f,.55,.72),.75),c,tuple(x*.30 for x in a)); c=t.mix(t.mul(rnd,.45),c,tuple(x*.55 for x in a))
    d=t.noise(P,3.2,5,.65); c=t.mix(t.mul(t.ramp(d,.52,.72),worn),c,(.135,.112,.085)); ro=t.add(t.ramp(g,.3,.7,*rough),t.mul(t.ramp(d,.5,.7),.25)); hh=t.add(t.mul(g,.6),t.mul(f,.4))
    if chip:
        m=t.ramp(t.add(t.noise(P,7,8,.7),t.mul(t.math('SUBTRACT',t.noise(P,45,3),.5),.25)),.455,.475); pc=t.mix(t.ramp(t.noise(P,5,4),.35,.7),chip,tuple(x*.52 for x in chip)); c=t.mix(m,c,pc); ro=t.n('ShaderNodeMix',dict(data_type='FLOAT'),i0=m,i2=ro,i3=.42).outputs[0]; hh=t.add(t.mul(hh,.3),t.mul(m,1.1))
    return t.out(t.pbr(Base_Color=c,Roughness=ro,Normal=t.bump(hh,.0022,.6)))
def enamel():
    t=T('iron_bed'); P=t.coord('Object'); m=t.ramp(t.add(t.noise(P,16,8,.68),t.mul(t.math('SUBTRACT',t.noise(P,90,3),.5),.3)),.44,.462); rust=t.mix(t.ramp(t.noise(P,60,5),.35,.7),(.085,.030,.012),(.018,.010,.008)); pa=t.mix(t.ramp(t.noise(P,9,5),.35,.72),(.43,.40,.325),(.24,.205,.14)); halo=t.mul(t.ramp(t.noise(P,16,8,.68),.56,.46),.6); pa=t.mix(halo,pa,(.20,.095,.040))
    return t.out(t.pbr(Base_Color=t.mix(m,rust,pa),Roughness=t.ramp(m,0,1,.88,.30),Metallic=0.,Coat_Weight=t.mul(m,.3),Coat_Roughness=.18,Normal=t.bump(t.add(m,t.mul(t.noise(P,160,4),.35)),.0012,.7)))
def brass():
    t=T('brass'); P=t.coord('Object'); n=t.noise(P,25,6,.65); return t.out(t.pbr(Base_Color=t.mix(t.ramp(n,.4,.62),(.36,.22,.07),(.055,.038,.018)),Metallic=1.,Roughness=t.ramp(n,.35,.7,.24,.62)))
def wool():
    t=T('blanket'); uv=t.coord('UV'); s=t.n('ShaderNodeSeparateXYZ',i0=uv); y=s.outputs[1]; P=uv; n=t.noise(P,6,6,.65); st=t.math('MAXIMUM',t.math('MAXIMUM',t.mul(t.ramp(y,1.33,1.335),t.ramp(y,1.405,1.40)),t.mul(t.ramp(y,1.44,1.445),t.ramp(y,1.465,1.46))),t.mul(t.ramp(y,1.28,1.285),t.ramp(y,1.305,1.30)))
    c=t.mix(t.ramp(n,.3,.7),(.150,.128,.100),(.092,.078,.060)); c=t.mix(t.mul(st,.85),c,(.145,.028,.022)); w=t.n('ShaderNodeTexWave',dict(bands_direction='X'),Vector=uv,Scale=62,Distortion=1.2,Detail=2).outputs['Fac']; w2=t.n('ShaderNodeTexWave',dict(bands_direction='Y'),Vector=uv,Scale=62,Distortion=1.2,Detail=2).outputs['Fac']; fz=t.noise(P,340,4,.7); c=t.mix(t.mul(t.ramp(fz,.5,.75),.5),c,(.22,.195,.155)); c=t.mix(t.mul(t.ramp(t.noise(P,2.3,5,.6),.58,.72),.55),c,(.040,.026,.016))
    b=t.bump(t.add(t.mul(t.add(w,w2),.5),t.mul(fz,1.1)),.0026,.75); b=t.bump(t.noise(P,38,4),.006,.45,b); return t.out(t.pbr(Base_Color=c,Roughness=.95,Specular_IOR_Level=.15,Sheen_Weight=.35,Sheen_Roughness=.5,Sheen_Tint=(.8,.7,.6),Normal=b))
def flat(name,c,r=.8,**k): t=T(name); P=t.coord('Object'); n=t.noise(P,8,6,.6); return t.out(t.pbr(Base_Color=t.mix(t.ramp(n,.3,.7),c,tuple(x*.6 for x in c)),Roughness=r,Normal=t.bump(t.noise(P,60,5),.003,.4),**k))
def lace():
    t=T('curtain'); uv=t.coord('UV'); n=t.noise(uv,3.,6,.65); hole=t.ramp(t.add(t.noise(t.scale(uv,(1,.6,1)),2.4,7,.68),0.),.615,.63); v=t.vor(uv,60); wv=t.ramp(v,.18,.30); c=t.mix(t.ramp(n,.35,.7),(.34,.31,.25),(.16,.125,.08)); d=t.n('ShaderNodeBsdfDiffuse',Color=c); tl=t.n('ShaderNodeBsdfTranslucent',Color=c); m=t.n('ShaderNodeMixShader',i0=.5,i1=d.outputs[0],i2=tl.outputs[0]); tr=t.n('ShaderNodeBsdfTransparent'); a=t.math('MAXIMUM',hole,t.mul(wv,.42)); return t.out(t.n('ShaderNodeMixShader',i0=a,i1=m.outputs[0],i2=tr.outputs[0]))
def pane():
    t=T('glass_pane'); P=t.coord('Object'); g=t.ramp(t.noise(P,5,7,.65),.40,.70); gl=t.n('ShaderNodeBsdfGlossy',Color=(.8,.8,.8),Roughness=.08); tr=t.n('ShaderNodeBsdfTransparent',Color=(.62,.66,.66)); df=t.n('ShaderNodeBsdfTranslucent',Color=(.22,.22,.20)); a=t.n('ShaderNodeMixShader',i0=t.mul(g,.6),i1=tr.outputs[0],i2=df.outputs[0]); f=t.n('ShaderNodeFresnel',IOR=1.45); return t.out(t.n('ShaderNodeMixShader',i0=t.mul(f.outputs[0],.6),i1=a.outputs[0],i2=gl.outputs[0]))
def box(c,s,mat,bev=.004,rot=(0,0,0),name='box'):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c,rotation=rot); o=bpy.context.object; o.name=name; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2; b.limit_method='ANGLE'
    return o
def tube(p,q,r,mat,name='tube',v=20):
    p,q=Vector(p),Vector(q); bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=(q-p).length,location=(p+q)/2,vertices=v); o=bpy.context.object; o.name=name; o.rotation_euler=(q-p).to_track_quat('Z','Y').to_euler(); o.data.materials.append(mat); bpy.ops.object.shade_auto_smooth(angle=.7); return o
def ball(c,r,mat,sc=(1,1,1)): bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=c,segments=32,ring_count=20); o=bpy.context.object; o.scale=sc; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def mould(p,q,nrm,prof,mat,name):
    """extrude 2-D profile (out,up) from p to q; nrm=out dir"""
    p,q,nrm=map(np.array,(p,q,nrm)); up=np.array([0,0,1.]); 
    if abs((q-p)[2])>1e-3: up=np.cross(nrm,(q-p)/np.linalg.norm(q-p))
    pr=np.array(prof,float); A=p+pr[:,:1]*nrm+pr[:,1:]*up; B=q+pr[:,:1]*nrm+pr[:,1:]*up; n=len(pr); f=np.array([[i,i+1,n+i+1,n+i] for i in range(n-1)]); o=mk(name,np.vstack([A,B]),f,mat,False); return o
def wall_quads(name,mat,rects,fn,L):
    V,F,U=[],[],[]
    for(a,b,c,d) in rects: k=len(V); V+=[fn(a,c),fn(b,c),fn(b,d),fn(a,d)]; F.append([k,k+1,k+2,k+3]); U+=[(a/L,c/H),(b/L,c/H),(b/L,d/H),(a/L,d/H)]
    o=mk(name,np.array(V,float),np.array(F),mat,False); uv=o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',np.array(U,np.float32).ravel()); return o
def peel(name,mat,fn,nrm,L,tx,ty,tw,tl,seed,frac=.8,rad=.075):
    """strip of paper let go from the top of its tear and folded over itself"""
    r=np.random.default_rng(seed); n,m=90,24; S=tl*frac; s=np.linspace(0,S,n); u=np.linspace(-.5,.5,m); ph=np.interp(s/S,[0,.12,.45,1],[0,.25,2.6,3.5+.5*r.random()]); o_=np.cumsum(np.sin(ph))*S/n; up=np.cumsum(np.cos(ph))*S/n; base=H-(ty+tl); V=[];U=[]
    for i in range(n):
        for j in range(m):
            w=tw*(.62+.38*s[i]/S)*(1+.05*np.sin(s[i]*60+seed)); x=tx+u[j]*w+.03*np.sin(3*s[i]/S+seed)*s[i]/S; cup=.030*(u[j]*2)**2*(s[i]/S); q=np.array(fn(x,base+up[i]))+np.array(nrm)*(.002+o_[i]+cup+.004*np.sin(u[j]*17+s[i]*30)); V.append(q); U.append(((tx+u[j]*w)/L,(base+s[i])/H))
    g=np.arange(n*m).reshape(n,m); f=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); o=mk(name,np.array(V),f,mat); 
    if (np.array(o.data.polygons[0].normal)@np.array(nrm))<0: o.data.flip_normals()
    li=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',li); uv=o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',np.array(U,np.float32)[li].ravel()); return o
def build():
    rng=np.random.default_rng(5); D0,D1,DH=-1.53,-.67,2.02; W0,W1,WZ0,WZ1=2.35,3.25,.92,2.05
    fl,fb,fr=(lambda u,z:(X0,Y0+u,z)),(lambda u,z:(X0+u,Y1,z)),(lambda u,z:(X1,Y1-u,z)); LL=Y1-Y0; LB=X1-X0
    ml,mb,mr=paper_mat('left'),paper_mat('back'),paper_mat('right')
    wall_quads('wall_left',ml,[(0,LL,0,H)],fl,LL); wall_quads('wall_back',mb,[(0,D0-X0,0,H),(D0-X0,D1-X0,DH,H),(D1-X0,LB,0,H)],fb,LB); a,b=Y1-W1,Y1-W0; wall_quads('wall_right',mr,[(0,a,0,H),(a,b,0,WZ0),(a,b,WZ1,H),(b,LL,0,H)],fr,LL)
    t=T('ceiling'); uv=t.coord('UV'); hh=t.img(TX+'ceil_h.png',uv,True); t.out(t.pbr(Base_Color=t.mix(1.,t.img(TX+'ceil_col.png',uv),(.44,.42,.38),'MULTIPLY'),Roughness=t.img(TX+'ceil_r.png',uv,True),Normal=t.bump(hh,.012,1.))); 
    n=60; gx,gy=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,n)); sag=.035*np.exp(-(((gx*LB+X0-.12)/.65)**2+((gy*LL+Y0-2.62)/.65)**2)); V=np.stack([X0+gx*LB,Y0+gy*LL,H-sag],-1).reshape(-1,3); g=np.arange(n*n).reshape(n,n); f=np.stack([g[:-1,:-1],g[1:,:-1],g[1:,1:],g[:-1,1:]],-1).reshape(-1,4); o=mk('ceiling',V,f,t.m); uv=o.data.uv_layers.new(name='UVMap'); U=np.stack([gx,1-gy],-1).reshape(-1,2); uv.data.foreach_set('uv',U[f.ravel()].astype(np.float32).ravel())
    pl,pb,pr=paper_mat('left',1),paper_mat('back',1),paper_mat('right',1)
    for i,(tx,ty,tw,tl) in enumerate([(1.55,-.05,.30,.95),(3.05,-.05,.20,.55),(3.72,.55,.13,.42)]): peel(f'peel_l{i}',pl,fl,(1,0,0),LL,tx,ty,tw,tl,i+1)
    for i,(tx,ty,tw,tl) in enumerate([(1.62,-.05,.24,.70),(2.12,.28,.10,.35),(3.45,-.05,.26,1.05)]): peel(f'peel_b{i}',pb,fb,(0,-1,0),LB,tx,ty,tw,tl,i+5)
    for i,(tx,ty,tw,tl) in enumerate([(.95,-.05,.22,.75),(2.75,-.05,.16,.50),(4.05,.2,.18,.6)]):
        if i!=2: peel(f'peel_r{i}',pr,fr,(-1,0,0),LL,tx,ty,tw,tl,i+9)
    # floor
    fw=wood('floorboards',(.040,.022,.013),(.088,.050,.028),1,(.34,.60),worn=.55); x=X0
    while x<X1:
        w=rng.uniform(.115,.165); y=Y0-rng.uniform(0,1.5)
        while y<7.6:
            l=rng.uniform(1.4,2.8)
            if y+l>Y0 and not(y>Y1+.15 and (x<-2.0 or x>-.25)): a,b_=max(y,Y0),min(y+l,7.6); o=box((x+w/2,(a+b_)/2,-.012+rng.normal()*.0012),(w-.0035,b_-a-.003,.024),fw,.0022,(rng.normal()*.0025,rng.normal()*.0060,0),'board')
            y+=l
        x+=w
    paint=wood('paint_trim',(.040,.022,.012),(.080,.045,.022),0,chip=(.27,.245,.19)); painty=wood('paint_trim_y',(.040,.022,.012),(.080,.045,.022),1,chip=(.27,.245,.19)); paintz=wood('paint_trim_z',(.040,.022,.012),(.080,.045,.022),2,chip=(.27,.245,.19))
    sk=[(0,.165),(.006,.165),(.009,.155),(.012,.140),(.019,.132),(.019,0),(.0,0)]; cor=[(0,-.085),(.008,-.085),(.012,-.070),(.030,-.052),(.048,-.030),(.058,-.012),(.070,-.010),(.070,0)]
    mould((X0,Y0,0),(X0,Y1,0),(1,0,0),sk,painty,'skirt'); mould((X1,Y0,0),(X1,Y1,0),(-1,0,0),sk,painty,'skirt'); mould((D1+.10,Y1,0),(X1,Y1,0),(0,-1,0),sk,paint,'skirt'); mould((X0,Y1,0),(D0-.10,Y1,0),(0,-1,0),sk,paint,'skirt')
    for p,q,nn,mm in(((X0,Y0,H),(X0,Y1,H),(1,0,0),painty),((X1,Y0,H),(X1,Y1,H),(-1,0,0),painty),((X0,Y1,H),(X1,Y1,H),(0,-1,0),paint)): mould(p,q,nn,cor,mm,'cornice')
    # door casing + jamb + leaf swung into the hall
    for xx in(D0-.05,D1+.05): box((xx,Y1-.011,DH/2+.02),(.10,.024,DH+.04),paintz,.006); box((xx+(-.018 if xx<-1 else .018),Y1-.026,DH/2),(.022,.012,DH),paintz,.004)
    box(((D0+D1)/2,Y1-.012,DH+.055),(D1-D0+.24,.028,.11),paint,.006); box(((D0+D1)/2,Y1-.022,DH+.118),(D1-D0+.29,.05,.022),paint,.005)
    for xx in(D0-.004,D1+.004): box((xx,Y1+.07,DH/2),(.02,.16,DH),paintz,.003)
    box(((D0+D1)/2,Y1+.07,DH+.006),(D1-D0,.16,.02),paint,.003)
    lf=box((D1+.035,Y1+.16+.40,1.0),(.040,.80,1.98),paintz,.004); 
    for zz,hz in((.45,.60),(1.35,.85)):
        for yy in(-.19,.19): box((D1+.012,Y1+.56+yy,zz),(.012,.26,hz),paintz,.008)
    ball((D1-.01,Y1+.89,.98),.028,brass())
    # hall shell
    hall=flat('hall',(.050,.046,.040),.85)
    for c,s in(((-1.9,6.05,1.25),(.04,3.2,2.6)),((-.25,6.05,1.25),(.04,3.2,2.6)),((-1.1,7.6,1.25),(1.8,.04,2.6)),((-1.1,6,2.47),(1.8,3.3,.04))): box(c,s,hall,0)
    # window
    fr_=wood('window_frame',(.040,.022,.012),(.080,.045,.022),2,chip=(.30,.28,.225)); cy=(W0+W1)/2; ww=W1-W0; wh=WZ1-WZ0; cz=(WZ0+WZ1)/2
    for yy in(W0-.045,W1+.045): box((X1-.012,yy,cz),(.028,.09,wh+.18),fr_,.005)
    box((X1-.012,cy,WZ1+.055),(.032,ww+.22,.10),fr_,.005); box((X1-.045,cy,WZ0-.018),(.13,ww+.26,.035),fr_,.008)
    for yy in(W0+.02,W1-.02,cy): box((X1+.05,yy,cz),(.036,.040 if yy!=cy else .024,wh),fr_,.003)
    for zz in(WZ0+.02,WZ1-.02,cz,cz-wh*.25,cz+wh*.25): box((X1+.05,cy,zz),(.036,ww,.040 if zz!=cz-wh*.25 and zz!=cz+wh*.25 else .022),fr_,.003)
    for yy in(W0,W1): box((X1+.06,yy+(-.01 if yy==W0 else .01),cz),(.12,.02,wh),fr_,0)
    for zz in(WZ0,WZ1): box((X1+.06,cy,zz+(-.01 if zz==WZ0 else .01)),(.12,ww,.02),fr_,0)
    box((X1+.055,cy,cz),(.003,ww,wh),pane(),0,name='pane')
    tube((X1-.075,W0-.24,WZ1+.15),(X1-.075,W1+.24,WZ1+.15),.009,brass()); lc=lace()
    for k,(ya,yb,bl) in enumerate(((W0-.20,W0+.24,.34),(W1+.20,W1-.32,.30))):
        nu,nv=160,60; u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv)); y=ya+(yb-ya)*u*(1-.32*np.sin(np.pi*v*.9)); xx=X1-.080-.022*np.sin(u*46+np.sin(v*3+k)*1.2)*(.6+.6*v)-.012*np.sin(u*17+v*4); z=WZ1+.145-(1.42+.05*np.sin(u*9+k))*v
        g=np.arange(nu*nv).reshape(nv,nu); f=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); o=mk(f'curtain{k}',np.stack([xx,y,z],-1).reshape(-1,3),f,lc); uv=o.data.uv_layers.new(name='UVMap'); U=np.stack([u*1.1+k*3,v*2.6],-1).reshape(-1,2); uv.data.foreach_set('uv',U[f.ravel()].astype(np.float32).ravel())
    # bed
    en,br=enamel(),brass(); FY,HY=2.02,-.17
    for yy,ht in((FY,1.03),(HY,1.32)):
        for s in(-1,1): tube((s*.665,yy,0),(s*.665,yy,ht+.045),.0195,en); ball((s*.665,yy,ht+.075),.032,br); tube((s*.665,yy,ht+.030),(s*.665,yy,ht+.052),.026,br)
        tube((-.665,yy,ht),(.665,yy,ht),.0155,en); tube((-.665,yy,.40),(.665,yy,.40),.0135,en); tube((-.665,yy,ht-.13),(.665,yy,ht-.13),.0085,en)
        for i in range(1,9): x=-.665+1.33*i/9; tube((x,yy,.40),(x,yy,ht-.13),.0068,en,v=12); ball((x,yy,(ht+.27)/2),.0135,en,(1,1,1.5))
        for i in range(9): x=-.665+1.33*(i+.5)/9; ball((x,yy,ht-.065),.0135,br if i==4 else en)
    for s in(-1,1): box((s*.655,.93,.36),(.03,2.2,.045),en,.004)
    tick=flat('mattress',(.30,.27,.21),.9); m=box((0,.93,.47),(1.26,2.02,.22),tick,0); b=m.modifiers.new('b','BEVEL'); b.width=.055; b.segments=5
    B=np.load(WORK+'/blanket_p.npz'); bl=mk('blanket',B['v'],B['f'],wool()); uv=bl.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',B['uv'][B['f'].ravel()].astype(np.float32).ravel()); s=bl.modifiers.new('t','SOLIDIFY'); s.thickness=.007; s.offset=0; s=bl.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=2
    pil=box((0,-.02,.66),(.62,.38,.13),flat('linen',(.42,.39,.33),.9),0); s=pil.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=4
    # furniture
    dk=wood('dark_oak',(.022,.011,.006),(.060,.031,.016),2,(.26,.50),worn=.18); dkx=wood('dark_oak_x',(.022,.011,.006),(.060,.031,.016),0,(.26,.50),worn=.18)
    wx0,wx1,wy=.92,1.80,3.86; box(((wx0+wx1)/2,(wy+Y1)/2,1.0),(wx1-wx0,Y1-wy-.01,1.86),dk,.006,name='wardrobe'); box(((wx0+wx1)/2,(wy+Y1)/2-.015,1.955),(wx1-wx0+.09,Y1-wy+.05,.05),dkx,.012); box(((wx0+wx1)/2,(wy+Y1)/2-.01,.05),(wx1-wx0+.04,Y1-wy+.02,.10),dkx,.008)
    mid=(wx0+wx1)/2; box((mid-.215,wy-.012,1.02),(.415,.024,1.70),dk,.004); box((mid+.215,wy-.012,1.02),(.415,.024,1.70),dk,.004)
    for sx in(-1,1):
        for zz,hz in((1.47,.66),(.63,.66)): box((mid+sx*.215,wy-.026,zz),(.29,.010,hz),dk,.008)
        ball((mid+sx*.028,wy-.045,1.08),.013,br)
    for (fx,fz,fw_,fh,rz) in((.10,1.62,.26,.34,.035),(.52,1.50,.20,.26,-.05)):      # portraits nobody can look at any more
        y=Y1-.016; R=(0,rz,0); box((fx,y,fz),(fw_,.022,fh),dkx,.006,R,'frame'); box((fx,y-.0118,fz),(fw_-.05,.003,fh-.05),flat('photo',(.115,.095,.066),.35),0,R); o=ball((fx,y-.0136,fz+.022),1,flat('photo_face',(.21,.185,.14),.4)); o.scale=(.036,.0009,.048); o.rotation_euler=R
        o=ball((fx,y-.0135,fz-.085),1,flat('photo_body',(.030,.026,.020),.4)); o.scale=(.075,.0009,.07); o.rotation_euler=R
        sc=flat('scratch',(.36,.34,.29),.9)
        for q in range(9): a=rng.uniform(-1.2,1.2); box((fx+rng.normal()*.012,y-.0150,fz+.022+rng.normal()*.012),(.085*rng.uniform(.5,1),.0006,.0016),sc,0,(0,a,0))
    cx,cy_=1.30,2.98                                                          # a chair, set to face the bed
    ch=wood('chair',(.030,.016,.009),(.072,.038,.019),2,(.28,.5),worn=.3); R=Matrix.Rotation(math.radians(38),4,'Z'); par=bpy.data.objects.new('chair',None); bpy.context.scene.collection.objects.link(par); L=[]
    for sx in(-1,1): L+= [tube((sx*.19,-.18,0),(sx*.175,-.17,.45),.015,ch),tube((sx*.17,.19,0),(sx*.18,.20,.45),.015,ch),tube((sx*.18,.20,.45),(sx*.19,.27,.98),.0145,ch),tube((sx*.182,-.17,.20),(sx*.175,.19,.20),.009,ch)]
    L+=[box((0,.01,.455),(.42,.41,.026),ch,.010),tube((-.185,-.175,.26),(.185,-.175,.26),.009,ch)]+[box((0,.215+.013*i*1.4,.60+.125*i),(.36,.012,.062),ch,.005,(-.13,0,0)) for i in range(3)]
    for o in L: o.parent=par
    par.matrix_world=Matrix.Translation((cx,cy_,0))@R
    # nightstand + lamp (the only friend you have)
    box((-1.55,1.05,.22),(.40,.38,.40),dk,.006,name='nightstand'); box((-1.55,1.05,.433),(.45,.43,.026),dkx,.008); LX,LY=-1.55,1.08
    prof=[(.0,.0),(.075,.0),(.078,.012),(.05,.026),(.026,.045),(.022,.07),(.045,.11),(.052,.145),(.036,.185),(.016,.205),(.012,.25),(.0,.25)]; m=40; a=np.linspace(0,2*np.pi,m,endpoint=False); pr=np.array(prof); V=np.stack([LX+pr[:,:1]*np.cos(a),LY+pr[:,:1]*np.sin(a),.446+pr[:,1:]*np.ones(m)],-1).reshape(-1,3); g=np.arange(len(V)).reshape(-1,m); o=mk('lamp_base',V,np.stack([g[:-1],np.roll(g,-1,1)[:-1],np.roll(g,-1,1)[1:],g[1:]],-1).reshape(-1,4),brass()); 
    t=T('shade'); P=t.coord('Object'); c=t.mix(t.ramp(t.noise(P,9,5),.35,.7),(1.,.60,.27),(.80,.36,.12)); t.out(t.n('ShaderNodeEmission',Color=c,Strength=3.2))
    zz=np.array([.668,.868]); rr=np.array([.135,.085]); V=np.stack([LX+rr[:,None]*np.cos(a),LY+rr[:,None]*np.sin(a),zz[:,None]*np.ones(m)],-1).reshape(-1,3); g=np.arange(2*m).reshape(2,m); sh_=mk('lamp_shade',V,np.stack([g[:-1],np.roll(g,-1,1)[:-1],np.roll(g,-1,1)[1:],g[1:]],-1).reshape(-1,4),t.m)
    sh_.visible_shadow=False; sh_.visible_diffuse=False; sh_.visible_glossy=False
    return dict(lamp=(LX,LY,.77))
