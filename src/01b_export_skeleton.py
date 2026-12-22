import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from lib import *
import re
reset()
with bpy.data.libraries.load(HBM) as (s,d): alln=list(s.objects)
o=append(['GEO-body_male_realistic'])['GEO-body_male_realistic']; me=o.data
print('ATTR',[(a.name,a.domain,a.data_type) for a in me.attributes])
v=getv(me); np.save(WORK+'/base_v.npy',v)
f=np.array([list(p.vertices)+[-1]*(4-len(p.vertices)) for p in me.polygons]); np.save(WORK+'/base_f.npy',f)
fs=np.zeros(len(me.polygons),np.int32)
if '.sculpt_face_set' in me.attributes: me.attributes['.sculpt_face_set'].data.foreach_get('value',fs); 
np.save(WORK+'/base_fs.npy',fs)
c=v[np.where(f>=0,f,f[:,:1])].mean(1)
for k in np.unique(fs): q=c[fs==k]; print('FS',k,len(q),q.min(0).round(3),q.max(0).round(3))
import collections
ec=collections.Counter(tuple(sorted(e)) for p in me.polygons for e in p.edge_keys); b=[e for e,n in ec.items() if n==1]
bv=np.unique(np.array(b).ravel()) if b else []; print('boundary edges',len(b)); 
if len(bv): print('boundary bbox',v[bv].min(0).round(3),v[bv].max(0).round(3)); np.save(WORK+'/base_b.npy',bv)
# mouth region interior points
q=v[(abs(v[:,0])<.03)&(v[:,2]>1.46)&(v[:,2]<1.53)&(v[:,1]>-.13)&(v[:,1]<-.03)]; print('mouth interior-ish',len(q)); print(q[np.argsort(q[:,1])][:12].round(4))
# skeleton pieces in world space (subsurf 1)
names=[n for n in alln if n.startswith('GEO-skeletion')]+['Skull - Realistic','Jaw - Realistic','GEO-body_female_realistic']
os_=append(names); bpy.context.view_layer.update(); D={}
for n,ob in os_.items():
    if n.startswith('GEO-body'): continue
    for m in ob.modifiers:
        if m.type=='SUBSURF': m.levels=1
    mm=evaluated(ob); 
    if n.startswith('GEO-skel'): mm.transform(ob.matrix_world)
    vv=getv(mm); ff=np.array([list(p.vertices)+[-1]*(4-len(p.vertices)) for p in mm.polygons if len(p.vertices)<=4])
    D[n+'|v']=vv; D[n+'|f']=ff; D[n+'|o']=np.array(ob.matrix_world.translation)
np.savez(WORK+'/skel.npz',**D)
for n in sorted(os_): 
    if n.startswith('GEO-skel') and re.search('hip|rip|humer|radius|ulna|scap|clav|femur|C7|carp|sacral',n) and n.endswith(('L','hip','ripcage','sacral')): print(n,D[n+'|o'].round(3),D[n+'|v'].min(0).round(3),D[n+'|v'].max(0).round(3))
