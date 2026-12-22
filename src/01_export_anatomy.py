"""Pull CC0 anatomy out of the Blender Studio bundle -> numpy, with skin weights + region masks
carried through multires subdivision as vertex groups."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *
reset(); SEX=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'male'
name=f'GEO-body_{SEX}_realistic'
o=append([name])[name]; me=o.data
v=getv(me); n=len(v)
F=[list(p.vertices) for p in me.polygons]
fs=np.zeros(len(F),np.int32); me.attributes['.sculpt_face_set'].data.foreach_get('value',fs)
E=np.array([list(e.vertices) for e in me.edges])
groups={}
if SEX=='male':
    fingers=['little','ring','middle','index','thumb']
    L={'upper.L':[21],'fore.L':[12],'hand.L':[9],'upper.R':[20],'fore.R':[11],'hand.R':[10]}
    for i,f in enumerate(fingers):
        b=64+4*i if i<4 else 80
        for j in range(3): L[f'{f}{j}.L']=[b+j]+([b+3] if j==2 else [])
    for i,f in enumerate(['thumb','index','middle','ring','little']):
        b=84+4*i
        for j in range(3): L[f'{f}{j}.R']=[b+j]+([b+3] if j==2 else [])
    lab=np.full(len(F),-1); names=list(L)
    for k,nm in enumerate(names):
        for s in L[nm]: lab[fs==s]=k
    W=np.zeros((n,len(names)+1)); 
    for f,l in zip(F,lab):
        for i in f: W[i,l]+=1          # last column (index -1) = trunk
    W/=W.sum(1,keepdims=True)
    # joints = centroid of the ring shared by neighbouring labels
    vs=[set() for _ in range(len(names)+1)]
    for f,l in zip(F,lab): vs[l].update(f)
    J={}
    def ring(a,b): 
        s=np.array(sorted(vs[a]&vs[b])); return v[s].mean(0)
    ix={nm:k for k,nm in enumerate(names)}
    for sd in 'LR':
        J['shoulder.'+sd]=ring(ix['upper.'+sd],-1); J['elbow.'+sd]=ring(ix['upper.'+sd],ix['fore.'+sd]); J['wrist.'+sd]=ring(ix['fore.'+sd],ix['hand.'+sd])
        for f in fingers:
            J[f'{f}0.{sd}']=ring(ix[f'{f}0.{sd}'],ix['hand.'+sd]); J[f'{f}1.{sd}']=ring(ix[f'{f}0.{sd}'],ix[f'{f}1.{sd}']); J[f'{f}2.{sd}']=ring(ix[f'{f}1.{sd}'],ix[f'{f}2.{sd}'])
            t=v[sorted(vs[ix[f'{f}2.{sd}']])]; J[f'{f}3.{sd}']=t[np.argmax(((t-J[f'{f}2.{sd}'])**2).sum(1))]
    # diffuse labels over the surface: few steps for fingers, many for big joints
    deg=np.bincount(E.ravel(),minlength=n)[:,None]
    def smooth(X,it):
        for _ in range(it):
            Y=np.zeros_like(X); np.add.at(Y,E[:,0],X[E[:,1]]); np.add.at(Y,E[:,1],X[E[:,0]]); X=.5*X+.5*Y/deg
        return X
    W1=smooth(W,2); W2=smooth(W,9)
    big=np.zeros(n); 
    for nm in ('upper.L','upper.R','fore.L','fore.R'): big=np.maximum(big,W2[:,ix[nm]])
    big=np.clip(np.maximum(big,W2[:,-1])*1.6,0,1)[:,None]
    W=W2*big+W1*(1-big); W/=W.sum(1,keepdims=True)
    for k,nm in enumerate(names+['trunk']): groups['w:'+nm]=W[:,k]
    np.savez(WORK+'/joints.npz',**J)
    for k in ('shoulder.L','elbow.L','wrist.L','index0.L','index3.L'): print(k,J[k].round(3))
masks=dict(nails=[67,71,75,79,83,87,91,95,99,103,37,42,43,44,45,47,51,55,59,63],eyebag=[2,3],lipU=[7],lipL=[8],ears=[4,5],legs=[13,14,15,16,23,24,18]) if SEX=='male' else {}
if SEX=='female':
    c=np.array([v[f].mean(0) for f in F])
    for k in np.unique(fs):
        q=c[fs==k]
        if q[:,2].max()>1.4 : print('FS',k,len(q),q.min(0).round(3),q.max(0).round(3))
    groups['fs']=np.zeros(n)
for k,l in masks.items():
    a=np.zeros(n); c=np.zeros(n)
    for f,s in zip(F,fs):
        for i in f: c[i]+=1; a[i]+=s in l
    groups['m:'+k]=a/c
for k,a in groups.items():
    g=o.vertex_groups.new(name=k)
    for i in np.nonzero(a>1e-3)[0]: g.add([int(i)],float(a[i]),'REPLACE')
for lv in ((2,3) if SEX=='male' else (2,)):
    m=evaluated(o,lv); D={'v':getv(m).astype(np.float32)}
    ff=np.empty(len(m.loops),np.int32); m.loops.foreach_get('vertex_index',ff); D['f']=ff.reshape(-1,4)
    uv=np.empty(len(m.loops)*2,np.float32); m.uv_layers[0].data.foreach_get('uv',uv); D['uv']=uv.reshape(-1,2)
    gi={g.index:g.name for g in o.vertex_groups}; A=np.zeros((len(D['v']),len(gi)),np.float32)
    for i,vt in enumerate(m.vertices):
        for g in vt.groups: A[i,g.group]=g.weight
    D['g']=A; D['gn']=np.array([gi[i] for i in range(len(gi))])
    np.savez(f'{WORK}/{SEX}{lv}.npz',**D); print(SEX,lv,len(D['v']),A.shape)
