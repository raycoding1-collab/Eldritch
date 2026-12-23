"""Shared helpers: scene reset, asset loading, numpy<->mesh, quick clay previews."""
import bpy, numpy as np, math, os, sys
from mathutils import Vector, Matrix, Euler
HBM=os.environ.get('ELD_HBM','/opt/assets/hbm/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend')
WORK=os.path.realpath(os.environ.get('ELD_WORK',os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'.work')))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def append(names, path=HBM):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects=[n for n in src.objects if n in names]
    out={}
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o); out[o.name]=o
    return out

def evaluated(o, levels=None):
    """verts (local), faces(list), from evaluated object with multires at `levels`"""
    for m in o.modifiers:
        if m.type=='MULTIRES':
            m.levels=m.render_levels=min(levels if levels is not None else m.total_levels,m.total_levels)
            m.show_viewport=True
    dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    return me

def getv(me):
    a=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); return a.reshape(-1,3).astype(np.float64)
def setv(me,v):
    me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.update()
def getn(me):
    a=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('normal',a); return a.reshape(-1,3).astype(np.float64)

def obj(name,me,mat=None,smooth=True):
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.clear(); me.materials.append(mat)
    if smooth: me.shade_smooth()
    return o

def cycles(res=(640,640),spp=24,denoise=True):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=0.03
    c.use_denoising=denoise
    if denoise: c.denoiser='OPENIMAGEDENOISE'
    s.render.resolution_x,s.render.resolution_y=res; s.render.resolution_percentage=100
    s.render.threads_mode='AUTO'; s.render.use_persistent_data=True
    return s

def camera(loc,target,lens=50,name='Cam',roll=0):
    cd=bpy.data.cameras.new(name); cd.lens=lens; cd.clip_start=.01
    c=bpy.data.objects.new(name,cd); bpy.context.scene.collection.objects.link(c)
    aim(c,loc,target,roll); bpy.context.scene.camera=c; return c
def aim(c,loc,target,roll=0):
    c.location=loc; d=Vector(target)-Vector(loc)
    q=d.to_track_quat('-Z','Y'); c.rotation_euler=(q.to_matrix()@Matrix.Rotation(math.radians(roll),3,'Z')).to_euler()

def area(loc,target,size,power,color=(1,1,1),name='L'):
    l=bpy.data.lights.new(name,'AREA'); l.size=size; l.energy=power; l.color=color
    o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o)
    o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o

def clay_mat(col=(.55,.5,.47),rough=.55):
    m=bpy.data.materials.new('clay'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; return m

def clay_scene(center,r):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.055,.065,1)
    c=Vector(center)
    area(c+Vector((-2*r,-2.2*r,2.2*r)),c,1.2*r,60*r*r,name='key'); area(c+Vector((2.5*r,1.5*r,1.2*r)),c,1*r,50*r*r,(.7,.8,1),name='rim')

def render(path,**k):
    s=bpy.context.scene; s.render.filepath=path; s.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)

def sheet(paths,out,cols=3):
    """tile PNGs with blender's numpy"""
    ims=[]
    for p in paths:
        i=bpy.data.images.load(p); w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); ims.append(a.reshape(h,w,4)); 
    h=max(i.shape[0] for i in ims); w=max(i.shape[1] for i in ims); rows=(len(ims)+cols-1)//cols
    S=np.zeros((rows*h,cols*w,4),np.float32); S[...,3]=1
    for k,i in enumerate(ims):
        r,c=divmod(k,cols); y=(rows-1-r)*h; S[y:y+i.shape[0],c*w:c*w+i.shape[1]]=i
    o=bpy.data.images.new('sheet',cols*w,rows*h); o.pixels.foreach_set(S.ravel()); o.filepath_raw=out; o.file_format='PNG'; o.save()

def mk(name,v,f,mat=None,smooth=True):
    """numpy quads -> mesh object"""
    me=bpy.data.meshes.new(name); me.vertices.add(len(v)); setv(me,v); n=len(f); k=f.shape[1]; me.loops.add(n*k); me.polygons.add(n)
    me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32)); me.polygons.foreach_set('loop_start',np.arange(0,n*k,k,dtype=np.int32)); me.update(calc_edges=True); return obj(name,me,mat,smooth)
