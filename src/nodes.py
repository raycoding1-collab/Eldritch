"""tiny node DSL"""
import bpy
class T:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.x=0
    def n(s,ty,props=None,**i):
        d=s.t.nodes.new(ty); s.x+=40; d.location=(s.x,-(s.x%400))
        for k,v in (props or {}).items(): setattr(d,k,v)
        for k,v in i.items(): s.set(d,k,v)
        return d
    def set(s,d,k,v):
        k=k.replace('_',' ') if not k.startswith('i') or not k[1:].isdigit() else int(k[1:]); q=d.inputs[k]
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,q)
        elif isinstance(v,bpy.types.Node): s.t.links.new(v.outputs[0],q)
        elif isinstance(v,(tuple,list)) and len(v)==3 and q.type=='RGBA': q.default_value=(*v,1)
        else: q.default_value=v
    def attr(s,name,vec=False): d=s.n('ShaderNodeAttribute',dict(attribute_name=name)); return d.outputs['Vector'] if vec else d.outputs['Fac']
    def coord(s,k='Object'): return s.n('ShaderNodeTexCoord').outputs[k]
    def scale(s,v,k): return s.n('ShaderNodeVectorMath',dict(operation='MULTIPLY'),i0=v,i1=k if isinstance(k,tuple) else (k,k,k)).outputs[0]
    def noise(s,v,sc,det=4,rough=.55,dist=0,out='Fac'): return s.n('ShaderNodeTexNoise',Vector=v,Scale=sc,Detail=det,Roughness=rough,Distortion=dist).outputs[out]
    def vor(s,v,sc,feat='F1',out='Distance'): return s.n('ShaderNodeTexVoronoi',dict(feature=feat),Vector=v,Scale=sc).outputs[out]
    def math(s,op,a,b=0.,c=0.,clamp=False): return s.n('ShaderNodeMath',dict(operation=op,use_clamp=clamp),i0=a,i1=b,i2=c).outputs[0]
    def mul(s,a,b): return s.math('MULTIPLY',a,b)
    def add(s,a,b,clamp=False): return s.math('ADD',a,b,clamp=clamp)
    def ramp(s,v,a,b,lo=0.,hi=1.): return s.n('ShaderNodeMapRange',dict(interpolation_type='SMOOTHSTEP'),Value=v,From_Min=a,From_Max=b,To_Min=lo,To_Max=hi).outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        d=s.n('ShaderNodeMix',dict(data_type='RGBA',blend_type=mode)); 
        for k,v in((0,f),(6,a),(7,b)): s.set(d,f'i{k}',v)
        return d.outputs[2]
    def img(s,path,v,nc=False,ext='EXTEND'):
        im=bpy.data.images.load(path,check_existing=True); 
        if nc: im.colorspace_settings.name='Non-Color'
        return s.n('ShaderNodeTexImage',dict(image=im,extension=ext),Vector=v).outputs['Color']
    def bump(s,h,dist,strength=1.,nrm=None):
        d=s.n('ShaderNodeBump',Height=h,Distance=dist,Strength=strength); 
        if nrm is not None: s.set(d,'Normal',nrm)
        return d.outputs[0]
    def pbr(s,**k): return s.n('ShaderNodeBsdfPrincipled',**k)
    def out(s,sh,disp=None): o=s.n('ShaderNodeOutputMaterial'); s.t.links.new(sh.outputs[0] if isinstance(sh,bpy.types.Node) else sh,o.inputs[0]); return s.m
