"""clay blocking of the whole scene: -- viewname out"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import glob
sys.argv=sys.argv; a=sys.argv[sys.argv.index('--')+1:]; reset(); m=clay_mat(); g=clay_mat((.25,.25,.27),.8); 
for p in sorted(glob.glob(WORK+'/posed_*.npz')): d=np.load(p); mk(os.path.basename(p)[6:-4],d['v'],d['f'],m)
def box(c,s,mat=g):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c); o=bpy.context.object; o.scale=s; o.data.materials.append(mat); return o
def tube(p,q,r,mat=g):
    p,q=Vector(p),Vector(q); bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=(q-p).length,location=(p+q)/2); o=bpy.context.object; o.rotation_euler=(q-p).to_track_quat('Z','Y').to_euler(); o.data.materials.append(mat)
v=a[0]
box((0,2,-.01),(3.8,5,.02)); 
if v=='cam': box((0,2,2.45),(3.8,5,.02)); box((-1.9,2,1.27),(.02,5,2.6)); box((1.9,2,1.27),(.02,5,2.6)); box((.62,4.35,1.27),(2.55,.06,2.6)); box((-1.75,4.35,1.27),(.3,.06,2.6)); box((-1.1,4.35,2.35),(1,.06,.5))
box((0,.98,.42),(1.3,1.95,.40)); tube((-.66,2.02,1.03),(.66,2.02,1.03),.017); 
for i in range(9):
    x=-.66+.165*i; tube((x,2.02,.1),(x,2.02,1.03),.008 if i%8 else .02)
for x in(-.14,.13): tube((x,1.62,.60),(x*1.15,1.60,.80),.055)
w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.12,.13,.15,1)
area((-1.0,.5,1.2),(0,2,1.6),.4,45,(1,.85,.7)); area((1.7,2.6,1.9),(0,2.6,1.6),.6,40,(.7,.8,1)); 
if v!='cam': area((-2,0,4),(0,2.5,1),3,200)
V=dict(cam=((.03,.12,1.10),(.0,2.0,1.50),24,(560,380)),side=((5.8,2.4,1.5),(0,2.6,1.2),38,(720,480)),top=((-3.2,-.5,4.6),(-.2,2.9,1.0),35,(720,480)),face=((.03,.12,1.10),(.04,2.0,1.78),60,(480,480)),hands=((.03,.12,1.10),(.02,1.9,.98),50,(720,400)))[v]
camera(V[0],V[1],V[2]); s=cycles(V[3],10); s.cycles.max_bounces=3; render(a[1])
