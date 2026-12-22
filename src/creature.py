from lib import *; from nodes import T
R6=lambda v:tuple(v)
def skin():
    t=T('shell_skin'); P=t.attr('rest',True); cav,cv2,vein,head,jaw,lip,nail,hand,tip=[t.attr(a) for a in('cav1','cav2','vein','head','jaw','lip','nails','hand','tip')]
    n1=t.noise(P,9,6,.6); n2=t.noise(P,34,5,.6,.4); n3=t.noise(P,130,3); n4=t.noise(t.scale(P,(1,1,.35)),5,3,.5,.6)
    c=t.mix(t.ramp(n1,.36,.64),(.585,.505,.420),(.300,.285,.262)); c=t.mix(t.mul(t.ramp(n2,.50,.72),.5),c,(.66,.565,.465))
    liv=t.mul(t.ramp(n4,.50,.70),t.ramp(n2,.30,.62)); c=t.mix(t.mul(liv,.72),c,(.230,.105,.125))                                    # livor mortis
    c=t.mix(t.mul(t.ramp(cv2,-.1,-1.1),.45),c,(.735,.665,.555))                                                                    # bone pressing through: waxy
    c=t.mix(t.mul(t.ramp(cv2,.15,1.5),.62),c,(.190,.085,.070)); c=t.mix(t.mul(t.ramp(cav,.35,1.7),.70),c,(.085,.036,.028))            # creases
    mv=t.noise(P,8.5,5,.60,1.2); mk=t.ramp(t.noise(P,3.4,3),.36,.52); marb=t.mul(t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',mv,.5)),.026,.003),mk); c=t.mix(t.mul(marb,.80),c,(.105,.098,.112)); halo=t.mul(t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',mv,.5)),.085,.004),mk); c=t.mix(t.mul(halo,.46),c,(.270,.185,.180))       # putrefactive marbling: the blood has gone still in the veins
    cp=t.noise(P,21,5,.62,1.3); cap=t.mul(t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',cp,.5)),.020,.002),t.ramp(t.noise(P,7,3),.42,.56)); c=t.mix(t.mul(cap,.75),c,(.330,.075,.070))      # burst capillaries
    pet=t.mul(t.ramp(t.vor(P,210),.24,.08),t.ramp(t.noise(P,11,3),.50,.64)); c=t.mix(t.mul(pet,.55),c,(.235,.060,.050))
    c=t.mix(t.mul(vein,.85),c,(.095,.105,.140)); spots=t.mul(t.ramp(t.vor(P,75),.20,.06),t.ramp(t.noise(P,16,2),.52,.62)); c=t.mix(t.mul(spots,.6),c,(.12,.058,.035))
    gr=t.mul(t.ramp(t.noise(P,6.5,8,.72,.6),.53,.68),.62); c=t.mix(gr,c,(.105,.078,.058)); gl=t.ramp(t.noise(P,13,6,.7),.45,.62)          # house-dirt worked into the skin
    grey=t.mul(t.ramp(t.add(t.mul(tip,1.0),t.mul(t.math('SUBTRACT',n2,.5),.9)),.05,.75),.93); hm=t.mul(t.mul(hand,.45),t.ramp(n2,.35,.65)); c=t.mix(hm,c,(.20,.11,.105)); c=t.mix(grey,c,(.040,.027,.027))   # dying fingers
    c=t.mix(t.mul(nail,.9),c,t.mix(t.ramp(n3,.35,.65),(.235,.165,.085),(.075,.048,.028)))
    lk=t.noise(P,95,5,.68); wet=t.ramp(t.add(lip,t.mul(t.math('SUBTRACT',lk,.5),1.5)),.28,.80); lc=t.mix(t.ramp(lk,.38,.62),(.255,.120,.108),(.062,.022,.024)); c=t.mix(t.mul(wet,.88),c,lc)
    streak=t.mul(t.ramp(t.noise(t.scale(P,(2.6,2.6,.22)),24,4,.6),.54,.66),t.mul(t.ramp(jaw,.35,.9),head)); c=t.mix(t.mul(streak,.40),c,(.120,.055,.040))       # old drool stains down the chin
    r=t.add(t.ramp(n2,.3,.7,.31,.52),t.mul(t.math('SUBTRACT',n3,.5),.22)); r=t.add(r,t.mul(gl,-.13)); r=t.n('ShaderNodeMix',dict(data_type='FLOAT'),i0=t.math('MAXIMUM',wet,t.mul(nail,.7)),i2=r,i3=.20).outputs[0]
    pores=t.vor(P,820); fine=t.noise(t.scale(P,(1,1,.38)),420,3,.6); crepe=t.noise(t.scale(P,(1,1,.22)),150,4,.62,.8)
    h=t.add(t.add(t.mul(pores,.25),t.mul(fine,.55)),t.mul(crepe,1.0)); b=t.bump(h,.0021,.95); lum=t.bump(t.noise(P,60,4,.6),.0042,.55,b)
    return t.out(t.pbr(Base_Color=c,Roughness=r,Subsurface_Weight=.62,Subsurface_Radius=(1.,.32,.18),Subsurface_Scale=.0085,Specular_IOR_Level=.50,Coat_Weight=t.add(t.mul(gl,.26),t.mul(wet,.7)),Coat_Roughness=.16,Normal=lum))
def flesh(name='membrane',a=(.235,.034,.028),b_=(.085,.012,.014),deep=True):
    t=T(name); P=t.coord(); n=t.noise(P,26,5,.6,.5); v=t.noise(t.scale(P,(1,1,1)),70,3); c=t.mix(t.ramp(n,.35,.65),a,b_); c=t.mix(t.mul(t.ramp(v,.55,.68),.5),c,(.36,.13,.10))
    if deep: d=t.attr('t'); g=t.attr('gum'); c=t.mix(t.mul(t.ramp(d,.10,.55),.80),c,(.052,.008,.009)); c=t.mix(t.mul(g,.60),c,(.300,.085,.070)); c=t.mix(t.ramp(d,.90,.985),c,(.215,.060,.048))
    b=t.bump(t.noise(P,190,4),.002,.5); return t.out(t.pbr(Base_Color=c,Roughness=.24,Subsurface_Weight=.5,Subsurface_Radius=(1.,.2,.12),Subsurface_Scale=.006,Coat_Weight=.55,Coat_Roughness=.05,Normal=b))
def tooth():
    t=T('tooth'); P=t.coord(); n=t.noise(P,60,4,.6); g=t.attr('root'); c=t.mix(t.ramp(n,.35,.7),(.60,.52,.375),(.42,.325,.19)); c=t.mix(t.ramp(g,.35,1.,0,.92),c,(.085,.042,.018)); c=t.mix(t.mul(t.ramp(t.noise(P,120,3),.60,.72),.8),c,(.055,.030,.018))
    return t.out(t.pbr(Base_Color=c,Roughness=.24,Subsurface_Weight=.35,Subsurface_Radius=(1.,.7,.4),Subsurface_Scale=.004,Coat_Weight=.4,Coat_Roughness=.06,Normal=t.bump(t.noise(P,160,3),.0015,.4)))
def saliva():
    t=T('saliva'); a=t.n('ShaderNodeBsdfGlass',Color=(1,.98,.95),Roughness=.02,IOR=1.34); tr=t.n('ShaderNodeBsdfTransparent',Color=(.97,.96,.94)); lp=t.n('ShaderNodeLightPath'); m=t.n('ShaderNodeMixShader',i0=lp.outputs['Is Shadow Ray'],i1=a.outputs[0],i2=tr.outputs[0]); return t.out(m)
def eye_mats():
    t=T('eyeball'); P=t.coord(); s=t.n('ShaderNodeSeparateXYZ',i0=P); x,y,z=s.outputs[0],s.outputs[1],s.outputs[2]      # unit sphere, +Z = gaze
    r=t.math('SQRT',t.add(t.mul(x,x),t.mul(y,y))); an=t.math('ARCTAN2',y,x)
    q=t.n('ShaderNodeCombineXYZ',i0=t.math('COSINE',an),i1=t.math('SINE',an),i2=t.mul(r,.9)).outputs[0]
    f1=t.noise(t.scale(q,(7,7,1.6)),1.7,6,.68,.5); f2=t.noise(t.scale(q,(20,20,2.2)),1.7,5,.65,.3); f3=t.noise(t.scale(q,(48,48,3.5)),1.7,3); cry=t.ramp(t.vor(t.scale(q,(5,5,6)),1.6),.10,.42)
    iris=t.mix(t.ramp(f1,.34,.66),(.050,.066,.058),(.440,.480,.370)); iris=t.mix(t.mul(t.ramp(f2,.50,.68),.75),iris,(.74,.73,.55)); iris=t.mix(t.mul(t.ramp(f3,.52,.70),.55),iris,(.020,.026,.022)); iris=t.mix(t.mul(t.math('SUBTRACT',1.,cry),.55),iris,(.012,.016,.014))
    iris=t.mix(t.mul(t.ramp(t.add(r,t.mul(t.math('SUBTRACT',f1,.5),.10)),.285,.20),.88),iris,(.440,.250,.065)); iris=t.mix(t.mul(t.ramp(f2,.42,.62),t.ramp(r,.30,.18,0,.6)),iris,(.120,.045,.012))
    iris=t.mix(t.ramp(t.add(r,t.mul(t.math('SUBTRACT',f2,.5),.04)),.355,.450),iris,(.004,.006,.007))
    d=None                                                         # the pupil is dividing
    for px,py,pr in((-.012,.010,.105),(.128,.062,.050),(.060,-.128,.058),(-.118,-.082,.042),(-.095,.125,.047),(.168,-.060,.020),(.038,.172,.026),(-.178,.022,.017)):
        dx,dy=t.math('SUBTRACT',x,px),t.math('SUBTRACT',y,py); e=t.math('SUBTRACT',t.math('SQRT',t.add(t.mul(dx,dx),t.mul(dy,dy))),pr); d=e if d is None else t.n('ShaderNodeMath',dict(operation='SMOOTH_MIN'),i0=d,i1=e,i2=.050).outputs[0]
    d=t.add(d,t.mul(t.math('SUBTRACT',f2,.5),.016)); iris=t.mix(t.ramp(d,.030,.004),iris,(.030,.014,.006)); iris=t.mix(t.ramp(d,.006,-.004),iris,(.0003,.0003,.0003))
    vv=t.noise(P,4.2,6,.62,1.5); ves=t.mul(t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',vv,.5)),.022,.003),t.ramp(r,.47,.72)); ve2=t.mul(t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',t.noise(P,11,5,.6,1.1),.5)),.020,.003),t.ramp(r,.52,.85))
    sc=t.mix(t.ramp(r,.47,.86),(.72,.665,.57),(.56,.27,.20)); sc=t.mix(t.mul(t.ramp(t.noise(P,5,5),.45,.7),.5),sc,(.52,.42,.22)); sc=t.mix(t.mul(ves,.88),sc,(.270,.018,.014)); sc=t.mix(t.mul(ve2,.55),sc,(.330,.050,.035))
    c=t.mix(t.ramp(r,.440,.492),iris,sc); h=t.add(t.mul(f2,t.ramp(r,.46,.40)),t.mul(ves,.6)); ball=t.out(t.pbr(Base_Color=c,Roughness=.38,Subsurface_Weight=t.mul(t.ramp(r,.44,.52),.4),Subsurface_Radius=(1.,.4,.25),Subsurface_Scale=.006,Normal=t.bump(h,.05,.55)))
    t=T('cornea'); nm=t.bump(t.noise(t.coord(),6,3),.010,.12); g=t.n('ShaderNodeBsdfGlossy',Color=(1,1,1),Roughness=.022,Normal=nm); tr=t.n('ShaderNodeBsdfTransparent'); f=t.n('ShaderNodeFresnel',IOR=1.46); lp=t.n('ShaderNodeLightPath'); k=t.mul(f.outputs[0],t.math('SUBTRACT',1.,lp.outputs['Is Shadow Ray'])); return ball,t.out(t.n('ShaderNodeMixShader',i0=k,i1=tr.outputs[0],i2=g.outputs[0]))
def hair_mat():
    t=T('hair'); return t.out(t.pbr(Base_Color=(.012,.009,.008),Roughness=.28,Specular_IOR_Level=.6,Coat_Weight=.4,Coat_Roughness=.12))
def strands(name,P,R,mat,bev=1.,parent=None):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=bev; cu.bevel_resolution=1; cu.materials.append(mat)
    for p,r in zip(P,R):
        s=cu.splines.new('POLY'); s.points.add(len(p)-1); s.points.foreach_set('co',np.column_stack([p,np.ones(len(p))]).astype(np.float32).ravel()); s.points.foreach_set('radius',np.asarray(r,np.float32))
    o=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(o); return o
def add_attr(me,n,a,vec=False):
    at=me.attributes.new(n,'FLOAT_VECTOR' if vec else 'FLOAT','POINT'); at.data.foreach_set('vector' if vec else 'value',np.asarray(a,np.float32).ravel())
def build(cam):
    out=[]; sk=skin()
    for n in 'abc':
        d=np.load(f'{WORK}/posed_{n}.npz'); o=mk('shell_'+n,d['v'],d['f'],sk); me=o.data
        uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',d['uv'].astype(np.float32).ravel())
        for a in('cav1','cav2','vein','head','jaw','lip','nails','hand','tip'): add_attr(me,a,d[a] if n=='a' or a not in('head','jaw','lip') else d[a]*0)
        add_attr(me,'rest',d['rest']+dict(a=0,b=3.1,c=7.7)[n],True); out.append(o)
    H=np.load(WORK+'/headxf.npz'); X=lambda v:H['pos']+float(H['k'])*((np.asarray(v,float)-[0,-.02,1.50])@H['R'].T); XR=lambda v:np.asarray(v)@H['R'].T; I=np.load(WORK+'/throat.npz')
    def part(n,m,attrs={}):
        v,f=X(I[n+'_v']),I[n+'_f']; q=f[f[:,3]>=0]; tr=f[f[:,3]<0]; f2=q
        if len(tr): f2=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]],tr[:,:3]])
        o=mk('throat_'+n,v,f2,m); [add_attr(o.data,k,a,k=='rest') for k,a in attrs.items()]; out.append(o); return o
    part('mem',flesh(),dict(t=I['mem_t'],gum=I['mem_gum']))
    to=part('tooth',tooth(),dict(root=I['tooth_root'])); sb=to.modifiers.new('s','SUBSURF'); sb.levels=sb.render_levels=1
    part('sal',saliva()); ball,cor=eye_mats(); er=float(I['eye_r'])*float(H['k']); c=X(I['eye_c'][None])[0]
    em=bpy.data.objects.new('EYE',None); bpy.context.scene.collection.objects.link(em); em.location=c; em.rotation_euler=(Vector(cam)-Vector(c)).to_track_quat('Z','Y').to_euler(); em.scale=(er,)*3; out.append(em)
    th=np.r_[np.linspace(0,.52,110),np.linspace(.53,np.pi,90)]; m=192; ph=np.linspace(0,2*np.pi,m,endpoint=False)
    for nm,mat in(('ball',ball),('cornea',cor)):
        r=np.sin(th); z=np.cos(th)
        if nm=='ball': z=np.where(th<.489,.883-.085*np.clip(1-(r/.47)**2,0,1),z)
        else: z=z+.115*np.clip(1-(r/.50)**2,0,1)**1.2*(np.cos(th)>0); r=r*1.004; z=z*1.004
        v=np.stack([r[:,None]*np.cos(ph),r[:,None]*np.sin(ph),z[:,None]*np.ones(m)],-1).reshape(-1,3); g=np.arange(len(v)).reshape(-1,m); f=np.stack([g[:-1],g[1:],np.roll(g,-1,1)[1:],np.roll(g,-1,1)[:-1]],-1).reshape(-1,4); o=mk('eye_'+nm,v,f,mat); o.parent=em; out.append(o)
    fl2=flesh('filament',(.060,.018,.017),(.012,.006,.006),False); R=np.load(WORK+'/roots.npz',allow_pickle=True); out.append(strands('roots',list(R['p']),list(R['r']),fl2)); out[-1].data.bevel_resolution=2
    hm=hair_mat(); D=np.load(WORK+'/hair.npz'); out.append(strands('hair',D['p'],D['r'],hm)); return out,X,XR,I
