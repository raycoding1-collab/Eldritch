"""assemble -> scene.blend"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import room,creature
import time; t0=time.time(); reset(); s=bpy.context.scene; CAM=(.03,-.06,1.15)
info=room.build(); print('room',round(time.time()-t0,1)); objs,X,XR,I=creature.build(CAM); print('creature',round(time.time()-t0,1))
for o in objs: 
    c=bpy.data.collections.get('CREATURE') or bpy.data.collections.new('CREATURE')
    if c.name not in s.collection.children: s.collection.children.link(c)
    s.collection.objects.unlink(o); c.objects.link(o)
def point(n,loc,r,e,col): l=bpy.data.lights.new(n,'POINT'); l.shadow_soft_size=r; l.energy=e; l.color=col; o=bpy.data.objects.new(n,l); s.collection.objects.link(o); o.location=loc; return o
point('LAMP',info['lamp'],.085,78,(1.,.70,.43))
area((4.7,3.65,1.50),(.15,2.25,1.75),.45,1470,(.50,.68,1.),'MOON'); area((-1.0,7.45,1.5),(-1.1,4.6,.9),1.1,17,(.55,.75,.85),'HALL')
el=area((CAM[0]-.42,CAM[1]+.25,CAM[2]+.42),s_m:=tuple(X(I['eye_c'][None])[0]),.16,.55,(1.,.86,.70),'EYELIGHT'); rc=bpy.data.collections.new('THROAT_LL')
for o in objs:
    if o.name.startswith(('eye_','throat_')): rc.objects.link(o)
el.light_linking.receiver_collection=rc                      # cinematographer's eye-light: touches nothing but the eye, teeth and spit
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.5,.8,1); w.node_tree.nodes['Background'].inputs[1].default_value=.0095
camera(CAM,(.045,2.0,1.42),24,'HERO'); s.camera.data.dof.use_dof=True; s.camera.data.dof.focus_distance=2.0; s.camera.data.dof.aperture_fstop=3.2
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=0
cyc=cycles((960,640),64); cyc.cycles.max_bounces=8; cyc.cycles.transparent_max_bounces=12; cyc.cycles.sample_clamp_indirect=4; cyc.cycles.caustics_refractive=False; cyc.cycles.caustics_reflective=False; cyc.cycles.use_light_tree=True
s['mouth']=[float(q) for q in X(np.load(WORK+'/sculpt2.npz')['MC'][None])[0]]; bpy.ops.wm.save_as_mainfile(filepath=WORK+'/scene.blend',compress=False); print('saved',round(time.time()-t0,1))
