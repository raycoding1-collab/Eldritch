"""Cloth-simulate the blanket over the viewer's own legs."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
reset(); sc=bpy.context.scene
def col(o,th=.006,fr=8): o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=th; o.collision.cloth_friction=fr
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.93,.47)); m=bpy.context.object; m.scale=(1.26,2.02,.22); bpy.ops.object.transform_apply(scale=True); b=m.modifiers.new('b','BEVEL'); b.width=.055; b.segments=5; col(m)
def blob(pts,name):
    mb=bpy.data.metaballs.new(name); mb.resolution=.025; mb.threshold=.05; o=bpy.data.objects.new(name,mb); sc.collection.objects.link(o)
    for p,r in pts: e=mb.elements.new(); e.co=p; e.radius=r*1.35
    bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); q=obj(name,me); col(q,.005); return q
for s,tw,dy in((1,.055,0.),(-1,-.035,-.045)):
    P=[]
    for t in np.linspace(0,1,26): P.append(((s*(.095+.045*t)+.012*np.sin(3*t),.10+1.44*t+dy,.615+.055*np.exp(-((t-.55)/.16)**2)),.082-.030*t))
    for t in np.linspace(0,1,9): P.append(((s*.14+tw*t,1.565+dy+.045*np.sin(t*2.2),.625+.215*t),.050-.012*t))
    blob(P,f'leg{s}')
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,2.0,.7)); w=bpy.context.object; w.scale=(1.4,1,1); w.rotation_euler=(math.pi/2,0,0); w.scale=(1.6,1.2,1); col(w,.004,2)
n,mn=170,190; xs=np.linspace(-.92,.92,n); ys=np.linspace(.18,2.13,mn); X,Y=np.meshgrid(xs,ys); Z=.86+.012*np.sin(X*9+Y*4)+.010*np.sin(Y*13-X*5)+.0*X; Y=np.where(Y>1.95,1.95-.0*(Y-1.95),Y); Z=np.where(np.linspace(.18,2.13,mn)[:,None]>1.95,Z+(np.linspace(.18,2.13,mn)[:,None]-1.95),Z)
g=np.arange(n*mn).reshape(mn,n); f=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); c=mk('blanket',np.column_stack([X.ravel(),Y.ravel(),Z.ravel()]),f)
cl=c.modifiers.new('cl','CLOTH'); s=cl.settings; s.quality=6; s.mass=.45; s.tension_stiffness=s.compression_stiffness=18; s.shear_stiffness=6; s.bending_stiffness=.55; s.air_damping=1.5; cs=cl.collision_settings; cs.collision_quality=3; cs.distance_min=.004; cs.use_self_collision=False; cl.point_cache.frame_end=70
import time; t=time.time()
for fr in range(1,71): sc.frame_set(fr)
v=getv(c.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()); np.savez(WORK+'/blanket.npz',v=v,f=f,uv=np.column_stack([X.ravel(),np.repeat(ys,n)])); print('BLANKET',round(time.time()-t,1),v.min(0).round(2),v.max(0).round(2))
