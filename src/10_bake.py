"""bake web.blend.   blender -b .work/web.blend -P src/10_bake.py -- maps SET size  |  -- light LAMP|MOON spp room_px  |  -- pano
   maps  : albedo / roughness-metal-coat / tangent normal textures for head body rear blanket shell props eye
   light : Cycles irradiance of one light family -> per-vertex (creature) and lightmaps (room)"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
a=sys.argv[sys.argv.index('--')+1:]; t0=time.time(); say=lambda *x: print('BAKE',a[:3],round(time.time()-t0,1),*x,flush=True)
for i in bpy.data.images:
    if i.filepath: i.filepath=WORK+'/tex/'+os.path.basename(i.filepath.replace('\\','/')); i.reload()
D=bpy.data.objects; sc=bpy.context.scene; OUT=WORK+'/web/'; os.makedirs(OUT,exist_ok=True); W=[o for o in bpy.data.collections['WEB'].objects]; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.use_denoising=False; sc.render.use_persistent_data=True
def sel(obs,act): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=act
def image(n,s,flt=False,nc=True): im=bpy.data.images.new(n,s,s,alpha=False,float_buffer=flt); im.colorspace_settings.name='Non-Color' if nc else 'sRGB'; return im
def target(m,im):
    nt=m.node_tree; n=nt.nodes.get('BAKE_T') or nt.nodes.new('ShaderNodeTexImage'); n.name='BAKE_T'; n.image=im; [setattr(x,'select',False) for x in nt.nodes]; n.select=True; nt.nodes.active=n
def principled(m): return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
ORIG={}
def mode(m,k):
    """k: orig | col | orm - reroute the surface to an emission of the wanted channel"""
    nt=m.node_tree; out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); 
    if m.name not in ORIG: ORIG[m.name]=out.inputs[0].links[0].from_socket
    if k=='orig': nt.links.new(ORIG[m.name],out.inputs[0]); return
    e=nt.nodes.get('BAKE_E') or nt.nodes.new('ShaderNodeEmission'); e.name='BAKE_E'; p=principled(m); [nt.links.remove(l) for l in list(e.inputs[0].links)]
    def put(sock,dst):
        if sock.links: nt.links.new(sock.links[0].from_socket,dst)
        else:
            v=sock.default_value; dst.default_value=tuple(v) if hasattr(v,'__len__') else v
    if k=='col':
        if p: put(p.inputs['Base Color'],e.inputs[0])
        else:
            d=next((n for n in nt.nodes if n.type=='BSDF_DIFFUSE'),None)
            if d: put(d.inputs['Color'],e.inputs[0])
    else:
        c=nt.nodes.get('BAKE_C') or nt.nodes.new('ShaderNodeCombineColor'); c.name='BAKE_C'; [nt.links.remove(l) for s in c.inputs for l in list(s.links)]
        for s,i in(('Roughness',0),('Metallic',1),('Coat Weight',2)): put(p.inputs[s],c.inputs[i])
        nt.links.new(c.outputs[0],e.inputs[0])
    nt.links.new(e.outputs[0],out.inputs[0])
def save(im,n,q=93):
    s=im.size[0]; p=np.empty(s*s*4,np.float32); im.pixels.foreach_get(p); np.save(OUT+n+'.npy',p.reshape(s,s,4)[...,:3][::-1].astype(np.float16)); say('saved',n)
if a[0]=='maps':
    st,size=a[1],int(a[2]); sc.cycles.samples=int(a[3]) if len(a)>3 else 4; sc.cycles.max_bounces=0
    S2A=dict(head=('web_head',['shell_a'],.006),body=('web_body',['shell_a'],.008),rear=('web_rear',['shell_b','shell_c'],.010),blanket=('web_blanket',['blanket'],.008)).get(st)
    if S2A:
        lo=D[S2A[0]]; hi=[D[n] for n in S2A[1]]; lm=bpy.data.materials.new('lo'); lm.use_nodes=True; lo.data.materials.clear(); lo.data.materials.append(lm); act=lo; obs=hi+[lo]; tm=[lm]; sm={m for o in hi for m in o.data.materials}
    elif st=='eye': lo=D['web_eye']; obs=[lo]; act=lo; tm=sm=[lo.data.materials[0]]
    else:
        obs=[D[n] for n in D['web_'+st]['src']]
        for o in obs:                                                       # one mesh, one bake: remember each part's own shader coordinates first
            v=getv(o.data); o.data.attributes.new('objco','FLOAT_VECTOR','POINT').data.foreach_set('vector',v.astype(np.float32).ravel())
        for m in {m for o in obs for m in o.data.materials if m}:
            nt=m.node_tree
            for t in [n for n in nt.nodes if n.type=='TEX_COORD' and n.outputs['Object'].links]:
                a_=nt.nodes.new('ShaderNodeAttribute'); a_.attribute_name='objco'; [nt.links.new(a_.outputs['Vector'],l.to_socket) for l in list(t.outputs['Object'].links)]
        sel(obs,obs[0]); bpy.ops.object.join(); obs=[bpy.context.view_layer.objects.active]; me=obs[0].data; me.uv_layers['UVMap'].active_render=True; me.uv_layers.active=me.uv_layers['ATLAS']; act=obs[0]; say('joined',len(me.polygons)); tm=sm=list({m for o in obs for m in o.data.materials if m})
    if st=='head': hi[0].data.flip_normals()      # the head hangs in a mirrored frame; turn the source right side out too
    keep=set(obs)
    for o in D:
        if o.type in('MESH','CURVE') and o not in keep: o.hide_render=True
    sel(obs,act); kw=dict(use_clear=False,margin=12,margin_type='EXTEND')
    if S2A: kw.update(use_selected_to_active=True,cage_extrusion=S2A[2],max_ray_distance=S2A[2]*2.2)
    for n in('col','orm','nrm'):
        im=image(n,size,True); [target(m,im) for m in tm]; [mode(m,'orig' if n=='nrm' else n) for m in sm]
        if n=='nrm': sc.cycles.samples=1
        bpy.ops.object.bake(type='NORMAL' if n=='nrm' else 'EMIT',normal_space='TANGENT',**kw); save(im,f'{st}_{n}')
elif a[0]=='light':
    which,spp,px=a[1],int(a[2]),int(a[3]); sc.cycles.samples=spp; sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=3; sc.cycles.transmission_bounces=2; sc.cycles.sample_clamp_indirect=4.
    fam=dict(LAMP=('LAMP','EYELIGHT'),MOON=('MOON','HALL'))[which]
    for o in D:
        if o.type=='LIGHT': o.hide_render=o.name not in fam
        elif o.type in('MESH','CURVE'): o.hide_render=o not in W
    if which=='LAMP': sc.world.node_tree.nodes['Background'].inputs[1].default_value=0
    for n in('web_pane','web_sal'): D[n].hide_render=True
    rc=bpy.data.collections.get('THROAT_LL'); [rc.objects.link(D[n]) for n in('web_eye','web_mem','web_teeth') if n not in rc.objects]
    def flat(n,c,tl=False):
        m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); d=nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*c,1); s=d
        if tl: t=nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(*c,1); s=nt.nodes.new('ShaderNodeMixShader'); s.inputs[0].default_value=.5; nt.links.new(d.outputs[0],s.inputs[1]); nt.links.new(t.outputs[0],s.inputs[2])
        nt.links.new(s.outputs[0],o.inputs[0]); return m
    skin=flat('L_skin',(.38,.30,.25)); room=flat('L_room',(.13,.115,.085)); blk=flat('L_dark',(.03,.02,.02)); cur=flat('L_cur',(.5,.5,.5),True)
    VL=['web_head','web_body','web_rear','web_mem','web_teeth','web_hair','web_roots','web_eye','web_sal','web_curtain0','web_curtain1']; LM=['web_shell','web_props','web_blanket']
    D['web_lamp_shade'].hide_render=True
    for n in VL+LM:
        o=D[n]; m=(cur if 'curtain' in n else blk if n in('web_hair','web_roots') else room if n in LM else skin).copy(); o.data.materials.clear(); o.data.materials.append(m)
        o.data.attributes.new('E_'+which,'FLOAT_COLOR','POINT') if 'E_'+which not in o.data.attributes else None; o.data.attributes.active_color=o.data.attributes['E_'+which]
    only=a[4].split(',') if len(a)>4 else VL+LM
    for n in [n for n in VL if n in only]:
        o=D[n]; o.hide_render=False; sel([o],o); c=n.startswith('web_curtain')
        if c: bpy.ops.object.bake(type='COMBINED',target='VERTEX_COLORS',pass_filter={'DIRECT','INDIRECT','DIFFUSE','TRANSMISSION'})
        else: bpy.ops.object.bake(type='DIFFUSE',target='VERTEX_COLORS',pass_filter={'DIRECT','INDIRECT'})
        q=np.empty(len(o.data.vertices)*4,np.float32); o.data.attributes['E_'+which].data.foreach_get('color',q); np.save(OUT+f'{n}_{which}.npy',q.reshape(-1,4)[:,:3]*(2. if c else 1.)); say(n,q.reshape(-1,4)[:,:3].mean(0).round(4))
        if n=='web_sal': o.hide_render=True
    sc.cycles.samples=max(8,int(spp*.5))
    for n in [n for n in LM if n in only]:
        o=D[n]; im=image(n,px if n!='web_blanket' else px*2//3,True); target(o.data.materials[0],im); sel([o],o); bpy.ops.object.bake(type='DIFFUSE',target='IMAGE_TEXTURES',pass_filter={'DIRECT','INDIRECT'},margin=6,margin_type='EXTEND',use_clear=False); save(im,f'{n}_{which}')
elif a[0]=='vcol':          # albedo of the parts that live on vertices
    sc.cycles.samples=16
    for n in('web_mem','web_teeth','web_roots','web_curtain0','web_curtain1','web_lamp_shade'):
        o=D[n]; sel([o],o); [mode(m,'col') for m in o.data.materials if n!='web_lamp_shade']; 
        for x in D:
            if x.type in('MESH','CURVE'): x.hide_render=x is not o
        o.data.attributes.new('ALB','FLOAT_COLOR','POINT'); o.data.attributes.active_color=o.data.attributes['ALB']; bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS'); q=np.empty(len(o.data.vertices)*4,np.float32); o.data.attributes['ALB'].data.foreach_get('color',q); np.save(OUT+n+'_ALB.npy',q.reshape(-1,4)[:,:3]); say(n,q.reshape(-1,4)[:,:3].mean(0).round(3))
        if 'curtain' in n:      # moth holes
            nt=o.data.materials[0].node_tree; mx=next(x for x in nt.nodes if x.type=='MIX_SHADER' and any(l.from_node.type=='BSDF_TRANSPARENT' for i in x.inputs for l in i.links)); e=nt.nodes['BAKE_E']; k=[i.links[0].from_node.type=='BSDF_TRANSPARENT' if i.links else False for i in list(mx.inputs)[1:]]; [nt.links.remove(l) for l in list(e.inputs[0].links)]; nt.links.new(mx.inputs[0].links[0].from_socket,e.inputs[0]); bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS'); q=np.empty(len(o.data.vertices)*4,np.float32); o.data.attributes['ALB'].data.foreach_get('color',q); q=q.reshape(-1,4)[:,:3]; q=q if k[0] else 1-q; np.save(OUT+n+'_HOL.npy',q); say(n,'cloth coverage',q.mean().round(3))
elif a[0]=='pano':          # what wet things reflect
    for o in D:
        if o in W or o.users_collection[0].name=='CREATURE': o.hide_render=True
    cd=bpy.data.cameras.new('p'); cd.type='PANO'; cd.panorama_type='EQUIRECTANGULAR'; c=bpy.data.objects.new('p',cd); sc.collection.objects.link(c); c.location=(.05,1.15,1.45); c.rotation_euler=(np.pi/2,0,0); sc.camera=c; cd.clip_start=.02
    cycles((512,256),64); f=sc.render.image_settings; f.file_format='OPEN_EXR'; f.color_depth='16'; sc.render.filepath=OUT+'pano.exr'; bpy.ops.render.render(write_still=True); say('pano')
