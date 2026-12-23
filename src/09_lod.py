"""scene.blend -> web.blend : light-weight meshes with clean atlases, next to the full-res originals they are baked from.
   blender -b .work/scene.blend -P src/09_lod.py"""
import sys,os,re,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
from mathutils.kdtree import KDTree
t0=time.time(); say=lambda *a: print('LOD',round(time.time()-t0,1),*a,flush=True)
sc=bpy.context.scene; W=bpy.data.collections.new('WEB'); sc.collection.children.link(W)
def sel(obs,act=None):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=act or obs[0]
def newmesh(name,V,F,N=None,LT=None):
    """F: list of index arrays (ngons allowed) or (n,k) array; N: per-corner normals"""
    me=bpy.data.meshes.new(name); 
    if isinstance(F,np.ndarray): F=F.tolist()
    me.from_pydata(V,[],F); me.update(); me.shade_smooth()
    if N is not None: me.normals_split_custom_set(N.tolist())
    o=bpy.data.objects.new(name,me); W.objects.link(o); return o
def vnormals(me): a=np.empty(len(me.vertices)*3,np.float32); me.vertex_normals.foreach_get('vector',a); return a.reshape(-1,3)
def decimate(src,name,ratio,dens=None,drop=()):
    o=src.copy(); o.data=bpy.data.meshes.new_from_object(src.evaluated_get(bpy.context.evaluated_depsgraph_get()),preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); o.name=name; o.data.name=name; [c.objects.unlink(o) for c in list(o.users_collection)]; W.objects.link(o)
    sel([o]); used=np.zeros(len(o.data.vertices),bool); li=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',li); used[li]=True
    if not used.all():
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(o.data); bm.free(); dens=dens[used] if dens is not None else None
    if dens is not None:
        g=o.vertex_groups.new(name='d'); q=np.round(1-dens,1)
        for k in np.unique(q): g.add(np.flatnonzero(q==k).tolist(),float(k),'REPLACE')
    m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; m.use_collapse_triangulate=True
    if dens is not None: m.vertex_group='d'; m.vertex_group_factor=4.
    sel([o]); bpy.ops.object.modifier_apply(modifier='d'); o.vertex_groups.clear(); say(name,len(o.data.vertices),'v',len(o.data.polygons),'f'); return o
def keep_faces(o,mask):
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f,k in zip(bm.faces,mask) if not k],context='FACES'); bm.to_mesh(o.data); bm.free()
def hires_normals(o,srcs):
    P=[];N=[]
    for s in srcs: M=s.matrix_world; R=np.array(M.to_3x3().inverted().transposed()); P.append(getv(s.data)@np.array(M.to_3x3()).T+np.array(M.translation)); n=vnormals(s.data)@R.T; N.append(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9))
    P=np.concatenate(P);N=np.concatenate(N); k=KDTree(len(P)); [k.insert(p,i) for i,p in enumerate(P)]; k.balance(); v=getv(o.data)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation); own=vnormals(o.data); out=np.empty_like(own)
    for i,p in enumerate(v):
        ii=[j for _,j,_ in k.find_n(p,4)]; n=N[ii]; n=n[(n@own[i])>0.2]; q=n.sum(0) if len(n) else own[i]; out[i]=q/max(np.linalg.norm(q),1e-9)
    o.data.normals_split_custom_set_from_vertices(out.tolist())
def unspike(o):
    """collapsing edges across UV seams leaves stretched triangles lying over other islands: give each of them its own true-to-size patch"""
    me=o.data; n=len(me.polygons); li=np.empty(n*3,np.int32); me.loops.foreach_get('vertex_index',li); P=getv(me)[li].reshape(n,3,3); u=np.empty(n*6,np.float32); lay=me.uv_layers.active; lay.data.foreach_get('uv',u); u=u.reshape(n,3,2).astype(float)
    e3=np.linalg.norm(np.roll(P,-1,1)-P,axis=2); e2=np.linalg.norm(np.roll(u,-1,1)-u,axis=2); ar=lambda q: np.sqrt(np.maximum(np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1),1e-14)); med=np.median(ar(np.pad(u,((0,0),(0,0),(0,1))))/ar(P)); k=e2/np.maximum(e3,2e-4)
    bad=(k.max(1)>4.5*med)|(e2.max(1)>14*np.median(e2)); me.polygons.foreach_set('select',bad); sel([o]); bpy.context.tool_settings.mesh_select_mode=(False,False,True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(angle_limit=1.3,island_margin=.0004,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); say(o.name,'re-cut',int(bad.sum()),'of',n)
def repack(o,margin=.0014):
    unspike(o)
    sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=margin,rotate=True,shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
def attr(me,n): a=np.empty(len(me.vertices),np.float32); me.attributes[n].data.foreach_get('value',a); return a
D=bpy.data.objects
# ---- creature
A=D['shell_a']; hd=np.clip(attr(A.data,'head'),0,1); hn=np.clip(attr(A.data,'hand'),0,1); lo=decimate(A,'web_skin',.16,.10+.55*np.maximum(hd,hn*.9)); hires_normals(lo,[A])
h=attr(lo.data,'head'); f=np.empty(len(lo.data.loops),np.int32); lo.data.loops.foreach_get('vertex_index',f); fh=h[f].reshape(-1,3).mean(1)>.45
hdo=lo.copy(); hdo.data=lo.data.copy(); hdo.name=hdo.data.name='web_head'; W.objects.link(hdo); keep_faces(hdo,fh); lo.name=lo.data.name='web_body'; keep_faces(lo,~fh); repack(hdo); repack(lo); say('head/body',len(hdo.data.polygons),len(lo.data.polygons))
b=decimate(D['shell_b'],'web_b',.42); c=decimate(D['shell_c'],'web_c',.30); hires_normals(b,[D['shell_b']]); hires_normals(c,[D['shell_c']]); sel([b,c]); bpy.ops.object.join(); b.name=b.data.name='web_rear'; repack(b)
decimate(D['throat_mem'],'web_mem',.13); decimate(D['throat_tooth'],'web_teeth',.36); decimate(D['throat_sal'],'web_sal',.6)
def lumen(o):      # does the winding of a throat part look at the throat's axis?
    v=getv(o.data)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation); f=np.empty(len(o.data.polygons)*3); o.data.polygons.foreach_get('normal',f); f=f.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T; c=np.array([v[list(p.vertices)].mean(0) for p in o.data.polygons]); th=np.load(WORK+'/throat.npz'); a=v.mean(0); u=np.linalg.svd(c-a,full_matrices=False)[2][0]; r=(c-a)-((c-a)@u)[:,None]*u; return float((-(r*f).sum(1)).mean())
# the head hangs in a mirrored frame, so its winding is inside out: Cycles does not mind, a browser would
for n in('web_head','web_teeth','web_sal'): bpy.data.objects[n].data.flip_normals()
if lumen(bpy.data.objects['web_mem'])<0: bpy.data.objects['web_mem'].data.flip_normals(); say('membrane flipped')
q=bpy.data.objects['web_head'].data; cn=np.empty(len(q.loops)*3,np.float32); q.corner_normals.foreach_get('vector',cn); pn=np.repeat(np.array([p.normal for p in q.polygons]),3,0); say('head normals agree',round(float(((cn.reshape(-1,3)*pn).sum(1)>0).mean()),3))
def tubes(name,P,R,sides,mat):
    V=[];F=[];n0=0; a=np.linspace(0,2*np.pi,sides,endpoint=False)
    for p,r in zip(P,R):
        p=np.asarray(p,float); r=np.asarray(r,float)*np.ones(len(p)); m=len(p); t=np.gradient(p,axis=0); t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-9); u=np.cross(t,[.31,.94,.12]); u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-9); w=np.cross(t,u)
        V.append((p[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*w[:,None])).reshape(-1,3)); g=n0+np.arange(m*sides).reshape(m,sides); q=np.roll(g,-1,1); F.append(np.stack([g[:-1],q[:-1],q[1:],g[1:]],-1).reshape(-1,4)); n0+=m*sides
    o=newmesh(name,np.concatenate(V),np.concatenate(F)); o.data.materials.append(mat); say(name,n0); return o
def rs(p,r,n): p=np.asarray(p,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.linspace(0,s[-1],n); r=np.asarray(r,float)*np.ones(len(p)); return np.stack([np.interp(t,s,p[:,k]) for k in range(3)],-1),np.interp(t,s,r)
H=np.load(WORK+'/hair.npz'); q=[rs(p,r,22) for p,r in zip(H['p'],H['r'])]; o=tubes('web_hair',[a for a,_ in q],[a for _,a in q],3,D['hair'].data.materials[0]); o.matrix_world=D['hair'].matrix_world.copy()
R=np.load(WORK+'/roots.npz',allow_pickle=True); q=[rs(p,r,26) for p,r in zip(R['p'],R['r'])]; o=tubes('web_roots',[a for a,_ in q],[a for _,a in q],5,D['roots'].data.materials[0]); o.matrix_world=D['roots'].matrix_world.copy()
# the eye: front hemisphere, planar map along the gaze
e=D['eye_ball']; g=np.linspace(0,2*np.pi,64,endpoint=False); V=[(0,0,1)]; RR=np.r_[np.linspace(.05,.98,18),1.]; 
for r_ in RR: V+=[(r_*np.cos(x),r_*np.sin(x),np.sqrt(max(1-r_*r_,0))) for x in g]
F=[(0,1+k,1+(k+1)%64) for k in range(64)]+[(1+j*64+k,1+(j+1)*64+k,1+(j+1)*64+(k+1)%64,1+j*64+(k+1)%64) for j in range(len(RR)-1) for k in range(64)]
o=newmesh('web_eye',V,F); o.matrix_world=e.matrix_world.copy(); o.data.materials.append(e.data.materials[0]); u=o.data.uv_layers.new(name='UVMap'); li=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',(np.array(V)[li][:,:2]*.48+.5).astype(np.float32).ravel())
# ---- blanket
def topsheet(o):
    """the solidified wool shares its uvs top and bottom; only the top is ever seen, so keep the faces whose uv winding matches the upward ones"""
    me=o.data; n=len(me.polygons); u=np.empty(n*6,np.float32); me.uv_layers.active.data.foreach_get('uv',u); u=u.reshape(n,3,2); ar=np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0]); nz=np.empty(n*3,np.float32); me.polygons.foreach_get('normal',nz); nz=nz.reshape(-1,3)[:,2]; s=np.sign((ar*nz).sum()); keep_faces(o,(ar*s>1e-9)); say('blanket top',int((ar*s>1e-9).sum()),'of',n)
bl=decimate(D['blanket'],'web_blanket',.032); u=bl.data.uv_layers.active; a=np.empty(len(u.data)*2,np.float32); u.data.foreach_get('uv',a); a=a.reshape(-1,2); a=(a-a.min(0))/(a.max(0)-a.min(0))*.99+.005; u.data.foreach_set('uv',a.ravel()); topsheet(bl)
# ---- room: freeze modifiers, one combined mesh per atlas; atlas UVs are copied back onto the originals so their object-space shaders can be baked
SHELL=('wall_','ceiling','board','cornice','skirt'); skip=('pane','lamp_shade','curtain','blanket'); room=[o for o in D if o.type=='MESH' and o.name not in W.objects and o.users_collection[0].name!='CREATURE' and not o.name.startswith(skip)]
sel(room); bpy.ops.object.convert(target='MESH')
# keep only faces that somebody standing (or floating) in the room could ever see
dg=bpy.context.evaluated_depsgraph_get(); CP=[Vector((x,y,z)) for x in(-1.7,-.9,-.1,.8,1.7) for y in(-.35,.6,1.6,2.8,3.9) for z in(.25,1.1,2.25)]
for n in('pane','curtain0','curtain1','lamp_shade'): D[n].hide_viewport=True
def seen(p,n,t=0):
    for q in CP:
        d=q-p; L=d.length
        if d.dot(n)>1e-3*L and not sc.ray_cast(dg,p+n*.0025,d/L,distance=L-.003)[0]: return True
    return False
def is_shell(o): return o.name.startswith(SHELL) or (o.data.materials and re.match('paint_trim|hall|window_frame|scratch',o.data.materials[0].name))
def combine(name,obs,margin):
    V=[];F=[];N=[];K=[];n0=0;l0=0;fz=0; dg.update()
    for o in obs:
        me=o.data; M=np.array(o.matrix_world); v=getv(me)@M[:3,:3].T+M[:3,3]; Ri=np.linalg.inv(M[:3,:3]).T; n=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',n); n=n.reshape(-1,3)@Ri.T; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); fl=np.linalg.det(M[:3,:3])<0
        li=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); 
        for p in me.polygons:
            q=li[p.loop_start:p.loop_start+p.loop_total]; vs=v[q]; c_=vs.mean(0); nn=Vector(np.array(p.normal)@Ri.T).normalized(); L=np.arange(p.loop_start,p.loop_start+p.loop_total)+l0
            look=lambda m: seen(Vector(c_),m) or (p.area>2e-4 and any(seen(Vector(c_*.12+x*.88),m) for x in vs))
            if o.name.startswith('peel'):                                   # curls of paper show both faces: bake the one seen from the bed
                h=Vector((.03,-.06,1.15))-Vector(c_); front=h.dot(nn)>0 if not sc.ray_cast(dg,Vector(c_)+nn*(.003 if h.dot(nn)>0 else -.003),h.normalized(),distance=h.length-.01)[0] else look(nn); ok1=front; look=lambda m,ok1=ok1,nn=nn: ok1 if m is nn else True
            if look(nn): F.append((q+n0).tolist()); K+=L.tolist()
            elif look(-nn): F.append((q[::-1]+n0).tolist()); K+=L[::-1].tolist(); n[p.loop_start:p.loop_start+p.loop_total]*=-1; fz+=1
        l0+=len(me.loops)
        V.append(v); N.append(n); n0+=len(v)
        if fl: say('mirrored',o.name)
    K=np.array(K); c=newmesh(name,np.concatenate(V),F,np.concatenate(N)[K]); c.data.uv_layers.new(name='UVMap'); sel([c]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=margin,area_weight=0,correct_aspect=False,scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=margin,rotate=True,shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    a=np.empty(len(c.data.loops)*2,np.float32); c.data.uv_layers['UVMap'].data.foreach_get('uv',a); a_=a.reshape(-1,2); a=np.full((l0,2),-5.,np.float32); a[K]=a_; k=0
    for o in obs:
        me=o.data
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        at=me.uv_layers.new(name='ATLAS'); n=len(me.loops); at.data.foreach_set('uv',a[k:k+n].ravel()); k+=n; me.uv_layers['UVMap'].active_render=True; me.uv_layers.active=me.uv_layers['ATLAS']
    ar=sum(p.area for p in c.data.polygons); say(name,len(c.data.polygons),'f area',round(ar,1),'m2, rewound',fz); c['src']=[o.name for o in obs]; return c
combine('web_shell',[o for o in room if is_shell(o)],.0015); combine('web_props',[o for o in room if not is_shell(o)],.0015)
for k in(0,1): o=D[f'curtain{k}'].copy(); o.data=o.data.copy(); o.name=o.data.name=f'web_curtain{k}'; W.objects.link(o)
for n in('pane','curtain0','curtain1','lamp_shade'): D[n].hide_viewport=False
for n in('pane','lamp_shade'): o=D[n].copy(); o.data=o.data.copy(); o.name=o.data.name='web_'+n; W.objects.link(o)
say('total tris',sum(sum(p.loop_total-2 for p in o.data.polygons) for o in W.objects)); [setattr(o,'hide_viewport',False) for o in W.objects]; bpy.ops.wm.save_as_mainfile(filepath=WORK+'/web.blend'); say('saved')
