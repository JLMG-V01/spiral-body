# divide the hip bone; keep the neutral groin surface
s=open('/home/claude/ana/ex.py').read()
import re
a=s.index('CAP=dict');pre=s[:a]
exec(pre)
import numpy as np
o={}
for k,b in hip.items():
    bmesh.ops.remove_doubles(b,verts=b.verts,dist=2e-5);bmesh.ops.triangulate(b,faces=b.faces);b.verts.ensure_lookup_table();b.verts.index_update()
    me=bpy.data.meshes.new('h');b.to_mesh(me);ob=bpy.data.objects.new('h',me);sc.collection.objects.link(ob);d=ob.modifiers.new('d','DECIMATE');d.ratio=1;e=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()));e.calc_loop_triangles()
    o[k[1:]+'V']=np.array([v.co[:] for v in e.vertices]);o[k[1:]+'T']=np.array([t.vertices[:] for t in e.loop_triangles])
t=bm_of(src[('Regions100','Urogenital region.l')]);bmesh.ops.remove_doubles(t,verts=t.verts,dist=1e-4);flat(t);t.verts.index_update();o['GV']=np.array([v.co[:] for v in t.verts]);bmesh.ops.triangulate(t,faces=t.faces);o['GT']=np.array([[v.index for v in f.verts] for f in t.faces])
np.savez('/home/claude/atlas/build/hip_hq.npz',**o);print('HIP',{k:v.shape for k,v in o.items()})
