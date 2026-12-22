"""blender -b -P clay.py -- file.npz out.png view1 view2 ...   (quick look at a numpy mesh)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]; reset(); d=np.load(a[0]); v,f=d['v'],d['f']
    mk('b',v,f,clay_mat()); P=dict(face=((0,-.05,1.55),.21,[(0,-1,-.05),(-.8,-1,.1),(1,-.12,0),(.5,-1,-.7)]),body=((0,0,1.25),.5,[(0,-1,0),(-.8,-1,.1),(1,0,0),(.3,1,.2)]),hand=((.39,-.1,.81),.13,[(1,-.3,.2),(-1,-.4,.1),(0,-1,0),(.5,1,.3)]))
    c,r,vs=P[a[2]]; c=Vector(c); clay_scene(c,r); cycles((400,480),8); ps=[]
    for i,dd in enumerate(vs): camera(c+Vector(dd).normalized()*r*4.4,c,85); p=f'{WORK}/k_{a[2]}{i}.png'; render(p); ps.append(p)
    sheet(ps,a[1],4)
