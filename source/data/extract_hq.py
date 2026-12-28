import bpy,bmesh,json,re,sys,numpy as np,math,os
A='/home/claude/ana/';OUT='/home/claude/atlas/build/parts_hq/'
F=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=A+F+'.blend');dg=bpy.context.evaluated_depsgraph_get()
DROP=re.compile(r'Cross Section|[Hh]airs|Eyelash|-curve|-path|-profile|^Meridians|^Equator|^Kidney$|^Renal pelvis$|^Intrarenal|^Cochlea$|^Vestibule$|^Tympanic membrane$|^Auditory tube$|^Cochlear nerve$|^Vestibular nerve$|^Malleus$|^Incus$|^Stapes$|^Urogenital region$|^Triradiate cartilage$|^Hip bone$|^\?')
CAP=10**9
BIG={}
SM=re.compile(r'\.(l|r|o\d*[lr]|e\d*[lr])$')
def eva(o):
    e=o.evaluated_get(dg);m=e.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);e.to_mesh_clear()
    if o.matrix_world.determinant()<0:bmesh.ops.reverse_faces(b,faces=b.faces)
    return b
def group(o):
    p=[];q=o.parent
    while q:p.append(re.sub(r'\.(g|l|r|t|s)$','',q.name));q=q.parent
    return p
objs=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)>=2]
names={o.name for o in objs};recs=[];marks=[]
box=lambda o:(lambda c:(c.min(0),c.max(0)))(np.array([o.matrix_world@__import__('mathutils').Vector(k) for k in o.bound_box]))
def simplify(b,target,name):
    bmesh.ops.remove_doubles(b,verts=b.verts,dist=2e-5);bmesh.ops.triangulate(b,faces=b.faces)
    me=bpy.data.meshes.new('t');b.to_mesh(me);b.free();me.validate();o=bpy.data.objects.new('t',me);bpy.context.scene.collection.objects.link(o);n=len(me.polygons)
    if n>target:
        d=o.modifiers.new('d','DECIMATE');d.ratio=target/n;g=bpy.context.evaluated_depsgraph_get();e=bpy.data.meshes.new_from_object(o.evaluated_get(g));bpy.data.objects.remove(o);me=e
    else:bpy.data.objects.remove(o)
    b=bmesh.new();b.from_mesh(me);bmesh.ops.triangulate(b,faces=b.faces);b.to_mesh(me);b.free()
    nv,nf=len(me.vertices),len(me.polygons);V=np.empty(nv*3,np.float32);me.vertices.foreach_get('co',V);T=np.empty(nf*3,np.int32);me.polygons.foreach_get('vertices',T);M=np.empty(nf,np.int32);me.polygons.foreach_get('material_index',M)
    bpy.data.meshes.remove(me);return V.reshape(-1,3),T.reshape(-1,3),M,n
asym=[]
for i,o in enumerate(objs):
    n=o.name;m=SM.search(n);suf=m.group(1) if m else ''
    if re.search(r'\.(j|i|t|s|00\d)$',n):continue
    base=n[:m.start()] if m else n
    if DROP.search(base):continue
    side='m';mir=False
    if suf=='r' or suf and suf[-1]=='r':
        tw=n[:-1]+'l'
        if tw in names:
            a,b=box(o),box(bpy.data.objects[tw]);e=max(abs(a[0][0]+b[1][0]),abs(a[1][0]+b[0][0]),*np.abs(a[0][1:]-b[0][1:]),*np.abs(a[1][1:]-b[1][1:]))
            if e<=.004:continue
            asym.append((n,round(float(e),4)))
        side='r'
    elif suf:
        side='l';tw=n[:-1]+'r'
        if tw in names:
            a,b=box(o),box(bpy.data.objects[tw]);e=max(abs(a[0][0]+b[1][0]),abs(a[1][0]+b[0][0]),*np.abs(a[0][1:]-b[0][1:]),*np.abs(a[1][1:]-b[1][1:]));mir=bool(e<=.004)
    kind='attach' if suf[:1] in('o','e') and suf else 'part'
    mats=[s.name if s else '' for s in o.data.materials]
    b=eva(o)
    if F=='Regions100':
        inn={i for i,s in enumerate(mats) if s=='Skin-in'};bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in inn],context='FACES')
    if not b.faces:b.free();continue
    cap=10**9;V,T,M,n0=simplify(b,cap,n)
    if not len(T):continue
    k=f'{F[:3]}{i}';np.savez_compressed(OUT+k+'.npz',V=V,T=T,M=M)
    recs.append(dict(f=k,name=base,suf=suf,side=side,mir=mir,kind=kind,sys=F,mats=mats,path=group(o),tri=len(T),tri0=n0,area=0))
# landmarks: the point where the pointer line of a label touches the structure
from mathutils.bvhtree import BVHTree
cache={}
for o in bpy.data.objects:
    m=re.search(r'\.(t|s)$',o.name)
    if not m or not o.parent or o.parent.type!='MESH':continue
    kid=[c for c in o.children if c.type=='MESH' and len(c.data.vertices)>1];host=o.parent
    if not kid:continue
    if host.name not in cache:
        b=eva(host);cache[host.name]=BVHTree.FromBMesh(b);b.free()
    best=None
    for c in kid:
        for v in c.data.vertices:
            p=c.matrix_world@v.co;loc,nor,idx,d=cache[host.name].find_nearest(p)
            if loc is not None and(best is None or d<best[0]):best=(d,loc,nor)
    if best and best[0]<.012:marks.append(dict(name=o.name[:-2],host=host.name,p=[round(x,5) for x in best[1]],n=[round(x,3) for x in best[2]]))
json.dump(dict(recs=recs,marks=marks),open(f'/home/claude/atlas/build/hq/{F}.json','w'))
print('##',F,'parts',sum(r['kind']=='part' for r in recs),'attach',sum(r['kind']=='attach' for r in recs),'tri',sum(r['tri'] for r in recs),'marks',len(marks),'asym',len(asym),asym[:6])
