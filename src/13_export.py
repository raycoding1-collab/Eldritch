"""deliverables: model/eldritch_creature.glb, model/eldritch_scene.glb (baked, light) and model/eldritch.blend (full resolution, procedural shaders).
   blender -b .work/web.blend -P src/13_export.py -- glb     |     blender -b .work/scene_final.blend -P src/13_export.py -- blend"""
import sys,os,shutil; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=R+'/model/'; os.makedirs(OUT,exist_ok=True); D=bpy.data.objects
if sys.argv[-1]=='glb':
    VD=R+'/viewer/data/'; T=WORK+'/glbtex/'; os.makedirs(T,exist_ok=True)
    def im(n,nc): i=bpy.data.images.load((T if n.endswith('_mr') else VD)+n+'.jpg'); i.colorspace_settings.name='Non-Color' if nc else 'sRGB'; return i
    def mat(n,tex=None,col=None,rough=.4,emit=None,alpha=1.,coat=0.):
        m=bpy.data.materials.new('eld_'+n); m.use_nodes=True; nt=m.node_tree; p=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value=rough; p.inputs['Coat Weight'].default_value=coat; N=nt.nodes.new
        if tex:
            t=N('ShaderNodeTexImage'); t.image=im(tex+'_col',False); nt.links.new(t.outputs[0],p.inputs['Base Color'])
            if os.path.exists(T+tex+'_mr.jpg'): t=N('ShaderNodeTexImage'); t.image=im(tex+'_mr',True); s=N('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],p.inputs['Roughness']); nt.links.new(s.outputs[2],p.inputs['Metallic'])
            if os.path.exists(VD+tex+'_nrm.jpg'): t=N('ShaderNodeTexImage'); t.image=im(tex+'_nrm',True); k=N('ShaderNodeNormalMap'); nt.links.new(t.outputs[0],k.inputs['Color']); nt.links.new(k.outputs[0],p.inputs['Normal'])
        elif col=='ALB': a=N('ShaderNodeVertexColor'); a.layer_name='Color'; nt.links.new(a.outputs[0],p.inputs['Base Color'])
        elif col: p.inputs['Base Color'].default_value=(*col,1)
        if emit: p.inputs['Emission Color'].default_value=(*emit,1); p.inputs['Emission Strength'].default_value=1.
        if alpha<1: p.inputs['Alpha'].default_value=alpha; m.surface_render_method='BLENDED'
        return m
    SPEC=dict(web_head=mat('head','head'),web_body=mat('body','body'),web_rear=mat('rear','rear'),web_mem=mat('membrane',col='ALB',rough=.25,coat=.5),web_teeth=mat('teeth',col='ALB',rough=.24,coat=.4),web_sal=mat('saliva',col=(.9,.9,.85),rough=.03,alpha=.18),web_hair=mat('hair',col=(.012,.009,.008),rough=.3),web_roots=mat('filaments',col='ALB',rough=.26,coat=.5),web_eye=mat('eye','eye',rough=.06),web_shell=mat('room','shell'),web_props=mat('furniture','props'),web_blanket=mat('blanket','blanket',rough=.95),web_curtain0=mat('curtain',col='ALB',rough=.9),web_curtain1=None,web_pane=mat('window',col=(.02,.03,.04),rough=.1,emit=(.10,.15,.24)),web_lamp_shade=mat('lamp_shade',col=(.5,.3,.15),emit=(1.,.5,.2))); SPEC['web_curtain1']=SPEC['web_curtain0']
    for o in D:
        if not o.name.startswith('web_'): o.name='src_'+o.name
    for n,m in SPEC.items():
        o=D[n]; me=o.data; me.materials.clear(); me.materials.append(m); f=WORK+f'/web/{n}_ALB.npy'
        for a in [a.name for a in me.attributes if a.name not in('position','UVMap','custom_normal','sharp_face','sharp_edge','material_index') and not a.is_internal]: me.attributes.remove(me.attributes[a])
        if m.node_tree.nodes.get('Color Attribute') or any(x.type=='VERTEX_COLOR' for x in m.node_tree.nodes):
            a=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); c=np.load(f); a.data.foreach_set('color',np.concatenate([c,np.ones((len(c),1),np.float32)],1).astype(np.float32).ravel()); me.color_attributes.active_color=a
        o.name=o.data.name=n[4:]
    CR=[D[n[4:]] for n in SPEC if n[4:] in('head','body','rear','mem','teeth','sal','hair','roots','eye')]; root=bpy.data.objects.new('ELDRITCH',None); bpy.context.scene.collection.objects.link(root); [setattr(o,'parent',root) for o in CR]
    RM=[D[n[4:]] for n in SPEC if D[n[4:]] not in CR]; rr=bpy.data.objects.new('ROOM',None); bpy.context.scene.collection.objects.link(rr); [setattr(o,'parent',rr) for o in RM]
    kw=dict(export_format='GLB',use_selection=True,export_yup=True,export_apply=False,export_image_format='AUTO',export_vertex_color='MATERIAL',export_animations=False,export_skins=False,export_morph=False)
    def go(path,obs): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=obs[0]; bpy.ops.export_scene.gltf(filepath=OUT+path,**kw); print('EXPORT',path,round(os.path.getsize(OUT+path)/1e6,1),'MB',flush=True)
    go('eldritch_creature.glb',[root]+CR); go('eldritch_scene.glb',[root,rr]+CR+RM)
else:
    TX=OUT+'textures/'; os.makedirs(TX,exist_ok=True)
    for i in bpy.data.images:
        if not i.filepath: continue
        b=os.path.splitext(os.path.basename(bpy.path.abspath(i.filepath)))[0]; assert os.path.exists(TX+b+'.jpg'),b; i.filepath=TX+b+'.jpg'
    me=D['shell_a'].data; h=np.empty(len(me.vertices),np.float32); me.attributes['head'].data.foreach_get('value',h); n=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',n); q=h[n].reshape(-1,4).mean(1)>.45 if len(n)==4*len(me.polygons) else None
    [p.flip() for p,k in zip(me.polygons,q) if k]; me.update(); [D[o].data.flip_normals() for o in('throat_tooth','throat_sal','throat_mem')]       # the head hangs in a mirrored frame: turn its faces right side out
    bpy.data.orphans_purge(do_recursive=True); p=OUT+'eldritch.blend'; bpy.ops.wm.save_as_mainfile(filepath=p,compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True); print('EXPORT blend',round(os.path.getsize(p)/1e6,1),'MB')
