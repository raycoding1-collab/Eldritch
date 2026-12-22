"""-- view out w h spp [exposure]"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import json
a=sys.argv[sys.argv.index('--')+1:]; view,out,w,h,spp=a[0],a[1],int(a[2]),int(a[3]),int(a[4]); s=bpy.context.scene; c=s.camera; M=Vector(s['mouth']); C0=c.location.copy()
V=dict(hero=None,face=(C0.lerp(M,.42),M+Vector((0,0,.05)),58,3.5),mouth=(C0.lerp(M,.55),M,100,6),hand=(Vector((-.28,.62,1.12)),(-.17,1.70,.92),50,4),side=(Vector((-1.55,1.0,1.5)),(.1,2.6,1.4),24,8),back=(Vector((1.55,.2,1.9)),(-.55,3.2,1.0),22,8),door=(Vector((-.2,1.9,1.45)),(-1.15,4.3,1.05),28,8),waist=(Vector((-.1,.6,1.3)),(.02,2.8,1.42),62,8))[view]
if V: aim(c,V[0],V[1]); c.data.lens=V[2]; c.data.dof.aperture_fstop=V[3]; c.data.dof.focus_distance=(Vector(V[1])-Vector(V[0])).length
if len(a)>5: s.view_settings.exposure=float(a[5])
for ov in a[6:]:
    k,v=ov.split('='); 
    if k=='crop': r=s.render; r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=map(float,v.split(','))
    if k in ('LAMP','MOON','HALL','EYELIGHT'): bpy.data.lights[k].energy=float(v)
cycles((w,h),spp)
for ov in a[6:]:
    k,v=ov.split('=')
    if k=='thr': s.cycles.adaptive_threshold=float(v)
if out.endswith('.exr'):
    vl=s.view_layers[0]
    for n in('LAMP','MOON','HALL','WORLD'): vl.lightgroups.add(name=n)
    for o in s.objects:
        if o.type=='LIGHT' and o.name in('LAMP','MOON','HALL'): o.lightgroup=o.name
        if o.name=='EYELIGHT': o.lightgroup='LAMP'
    s.world.lightgroup='WORLD'; s.cycles.use_denoising=True; f=s.render.image_settings; 
    try: f.media_type='MULTI_LAYER_IMAGE'
    except Exception: pass
    f.file_format='OPEN_EXR_MULTILAYER'; f.color_depth='16'; s.render.filepath=out; bpy.ops.render.render(write_still=True)
else: render(out)
