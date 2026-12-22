"""web.blend -> .work/web/<mesh>.npz : triangles, split normals/uvs, weights (Blender axes, world space).  blender -b .work/web.blend -P src/11_dump.py"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
O=WORK+'/web/'
for o in bpy.data.collections['WEB'].objects:
    me=o.data; me.calc_loop_triangles(); nt=len(me.loop_triangles); T=np.empty(nt*3,np.int32); me.loop_triangles.foreach_get('loops',T); li=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); N=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',N); N=N.reshape(-1,3)
    eye=o.name=='web_eye'; M=np.array(o.matrix_world); v=getv(me)
    if not eye: v=v@M[:3,:3].T+M[:3,3]; N=N@np.linalg.inv(M[:3,:3]); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
    else: N=v[li].copy()
    U=np.zeros((len(li),2),np.float32)
    if me.uv_layers: me.uv_layers.active.data.foreach_get('uv',(u:=np.empty(len(li)*2,np.float32))); U=u.reshape(-1,2)
    w=np.zeros(len(v),np.float32); br=np.zeros(len(v),np.float32); A=me.attributes
    if 'head' in A and o.name in('web_head','web_body'):
        A['head'].data.foreach_get('value',w); r=np.empty(len(v)*3,np.float32); A['rest'].data.foreach_get('vector',r); r=r.reshape(-1,3); s=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); br=s(r[:,2],1.02,1.16)*(1-s(r[:,2],1.32,1.42))*(1-s(abs(r[:,0]),.13,.20))*(1-w)
    elif o.name in('web_mem','web_teeth','web_sal','web_hair','web_eye'): w[:]=1
    K=np.concatenate([li[:,None],np.round(U*8192).astype(np.int32),np.round(N*40).astype(np.int32)],1); _,first,inv=np.unique(K,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); vi=li[first]
    np.savez(O+o.name+'.npz',v=v[vi].astype(np.float32),n=N[first],uv=U[first],i=inv[T].astype(np.uint32),src=vi,w=w[vi],br=br[vi],M=M,nsrc=len(v)); print('DUMP',o.name,len(vi),nt,flush=True)
L=bpy.data.lights; print('DUMP lights',[(k,L[k].energy,tuple(round(x,3) for x in L[k].color),[round(x,3) for x in bpy.data.objects[k].location]) for k in('LAMP','MOON','HALL','EYELIGHT')])
