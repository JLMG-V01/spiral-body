import numpy as np,json,trimesh,re,sys
sys.argv=['x']
exec(open('shot.py').read().split("if __name__")[0])
from scipy.spatial import cKDTree
OUT='parts_hq/';recs=[];n=[0]
def smooth(P,k=40):
    from scipy.interpolate import CubicSpline
    P=np.array(P,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.5)];return CubicSpline(d,P)(np.linspace(0,d[-1],k))
def tube(P,r,seg=8,k=40,flat=None,cap=True,sm=True):
    seg=max(20,seg*2);k=k*3 if sm else k
    if not sm:
        P=np.array(P,float);r=np.interp(np.linspace(0,1,len(P)*3),np.linspace(0,1,len(P)),np.broadcast_to(r,len(P)) if np.ndim(r)==0 else r);P=smooth(P,len(P)*3)
    C=smooth(P,k) if sm and len(P)>2 else np.array([np.array(P[0])+(np.array(P[-1])-np.array(P[0]))*t for t in np.linspace(0,1,k)]) if len(P)==2 else np.array(P);k=len(C)
    r=np.interp(np.linspace(0,1,k),np.linspace(0,1,len(np.atleast_1d(r))),np.atleast_1d(r)) if np.ndim(r) else np.full(k,r)
    t=np.gradient(C,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];u=np.cross(t[0],[0,0,1]);u=u if np.linalg.norm(u)>.1 else np.cross(t[0],[1,0,0]);V=[]
    if flat is not None:u=np.array(flat[0],float)
    for i in range(k):
        u=u-t[i]*(u@t[i]);u/=np.linalg.norm(u);w=np.cross(t[i],u);a=np.linspace(0,2*np.pi,seg,endpoint=False);b=flat[1] if flat is not None else 1
        V.append(C[i]+r[i]*(np.outer(np.cos(a),u)*1+np.outer(np.sin(a),w)*b))
    V=np.vstack(V);T=[]
    for i in range(k-1):
        for j in range(seg):
            p,q=i*seg+j,i*seg+(j+1)%seg;T+=[(p,q,q+seg),(p,q+seg,p+seg)]
    if cap:
        a,b=len(V),len(V)+1;V=np.vstack([V,C[0],C[-1]])
        for j in range(seg):T+=[(a,(j+1)%seg,j),(b,(k-1)*seg+j,(k-1)*seg+(j+1)%seg)]
    return V,np.array(T)
def ell(c,r,R=None,s=2):
    m=trimesh.creation.icosphere(subdivisions=s+2);v=m.vertices*np.array(r)
    if R is not None:v=v@np.array(R).T
    return v+np.array(c),m.faces
def join(*ms):
    V=[];T=[];o=0
    for v,t in ms:V.append(v);T.append(np.array(t)+o);o+=len(v)
    return np.vstack(V),np.vstack(T)
def sheet(rows,thick=.0006):
    # rows: list of polylines with equal point count
    R=np.array(rows,float);a,b,_=R.shape;V=R.reshape(-1,3);T=[]
    for i in range(a-1):
        for j in range(b-1):
            p=i*b+j;T+=[(p,p+1,p+b+1),(p,p+b+1,p+b)]
    m=trimesh.Trimesh(V,T,process=False);N=m.vertex_normals;V2=np.vstack([V+N*thick,V-N*thick]);T=np.array(T);return V2,np.vstack([T,T[:,::-1]+len(V)])
def save(name,mesh,sys,path,mat,side='m',mir=False,src='own',cap=None):
    V,T=mesh;m=trimesh.Trimesh(V,T,process=False)
    if src=='own' and m.is_watertight and m.volume<0:T=np.array(T)[:,::-1]
    k=f'X{n[0]:03d}';n[0]+=1;np.savez_compressed(OUT+k+'.npz',V=np.float32(V),T=np.int32(T),M=np.zeros(len(T),np.int32));recs.append(dict(f=k,name=name,suf='l' if side=='l' else 'r' if side=='r' else '',side=side,mir=mir,kind='part',sys=sys,mats=[mat],path=path,tri=len(T),tri0=len(T),src=src))
mm=.001
# ---------- BodyParts3D parts, fitted into this body
bp=lambda f:trimesh.load('/home/claude/ana/bpstl/'+f+'.stl')
PA=[];PB=[]
def corr(b,z):
    a=bp(b).bounds;V=np.vstack([z] if isinstance(z,np.ndarray) else [load(*q)[0] for q in z]);PA.append(a.mean(0));PB.append((V.min(0)+V.max(0))/2);PA.append(a[1]);PB.append(V.max(0));PA.append(a[0]);PB.append(V.min(0))
for b,z in (('left femur',[('Femur','l')]),('sacrum',[('Sacrum','m')]),('left clavicle',[('Clavicle','l')]),('left patella',[('Patella','l')]),('fifth lumbar vertebra',[('Vertebra L5','m')]),('occipital bone',[('Occipital bone','m')]),('mandible',[('Mandible','m')]),('left scapula',[('Scapula','l')])):corr(b,z)
PA=np.array(PA)*mm;PB=np.array(PB);X=np.c_[PA,np.ones(len(PA))];M,_,_,_=np.linalg.lstsq(X,PB,rcond=None);print('fit residual mm',np.abs(X@M-PB).mean(0)*1000,'\n',M.round(3))
def reg(names,zz):
    global PA,PB;PA=[];PB=[]
    for b,z in zip(names,zz):corr(b,z)
    A=np.array(PA)*mm;B=np.array(PB);ma,mb=A.mean(0),B.mean(0);s=((A-ma)*(B-mb)).sum(0)/((A-ma)**2).sum(0);res=np.abs((A-ma)*s+mb-B).mean()*1000;print('local fit',names,s.round(3),'res mm',round(res,2));return lambda v:(v*mm-ma)*s+mb
def dec(m,t):
    import bpy;me=bpy.data.meshes.new('q');me.from_pydata(m.vertices.tolist(),[],m.faces.tolist());o=bpy.data.objects.new('q',me);bpy.context.scene.collection.objects.link(o)
    import bmesh;b=bmesh.new();b.from_mesh(me);bmesh.ops.remove_doubles(b,verts=b.verts,dist=.02);b.to_mesh(me);b.free();s=o.modifiers.new('s','SMOOTH');s.iterations=2;d=o.modifiers.new('d','DECIMATE');d.ratio=min(1,max(t*7,16000)/len(me.polygons));e=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));e.calc_loop_triangles();return np.array([v.co[:] for v in e.vertices]),np.array([t.vertices[:] for t in e.loop_triangles])
a=bp('fifth lumbar vertebra').bounds.mean(0)*mm;b=(lambda V:(V.min(0)+V.max(0))/2)(load('Vertebra L5')[0]);trunk=lambda v:(v*mm-a)*1.031+b
neck=reg(['occipital bone','mandible','atlas'],[[('Occipital bone','m')],[('Mandible','m')],[('Atlas (C1)','m')]])
for sd,f in(('l','left kidney'),('r','right kidney')):
    v,t=dec(bp(f),3200);v=trunk(v);save('Kidney',(v,t),'VisceralSystem100',['Urinary system'],'Organ',sd,src='BodyParts3D');K=v
    # renal pelvis: funnel from the hilum to the ureter
    s=1 if sd=='l' else -1;U,_=load('Ureter',sd);top=U[U[:,2]>U[:,2].max()-.006].mean(0);c=(v.min(0)+v.max(0))/2;h=c.copy();h[0]-=s*.004;h[2]=(h[2]*2+top[2])/3 if abs(h[2]-top[2])<.04 else h[2];ms=[tube([h,(h+top)/2+[0,-.001,-.002],top],[.0075,.0055,.0023],10,24,(np.array([0,0,1.]),.55))]
    for dz,dx in((.024,.006),(.003,.010),(-.022,.006)):e=h+np.array([s*dx,.0,dz]);ms.append(tube([h,(h+e)/2+[s*.001,0,0],e],[.0035,.0028,.0046],8,14))
    save('Renal pelvis',join(*ms),'VisceralSystem100',['Urinary system'],'Ductus',sd)
    print('kidney',sd,v.min(0).round(3),v.max(0).round(3),'ureter top',top.round(3))
v,t=dec(bp('left semispinalis capitis'),2600);v=neck(v);save('Semispinalis capitis muscle',(v,t),'MuscularSystem100',['Semispinalis','Muscles of back'],'Extension','l',True,src='BodyParts3D');print('semispinalis',v.min(0).round(3),v.max(0).round(3))
# ---------- female organs (HuBMAP), fitted into the pelvis
g=lambda f:trimesh.load('/home/claude/ana/hra/'+f+'.glb')
def nodes(s):
    o={}
    for k in s.graph.nodes_geometry:T,q=s.graph[k];m=s.geometry[q];v=trimesh.transform_points(m.vertices,T);o[k]=(np.c_[v[:,0],-v[:,2],v[:,1]],m.faces)
    return o
FP=nodes(g('VH_F_Pelvis'));cen=lambda V:(V.min(0)+V.max(0))/2
hb=np.load('/home/claude/atlas/build/hip_hq.npz') if __import__('os').path.exists('/home/claude/atlas/build/hip_hq.npz') else None

I,Is,Pu=hb['IliumV'],hb['IschiumV'],hb['PubisV'];mr=np.array([-1,1,1])
tgt=np.vstack([I,Is,Pu,I*mr,Is*mr,Pu*mr,load('Sacrum')[0],load('Coccyx')[0]]);srcp=np.vstack([v for k,(v,_) in FP.items() if 'compact' in k or k.endswith(('sacrum','coccyx'))]);hipk=lambda sd:np.vstack([v for k,(v,_) in FP.items() if 'compact' in k and k.endswith(sd)])
A=np.array([cen(hipk('L')),cen(hipk('R')),cen(FP['VH_F_sacrum'][0]),cen(FP['VH_F_coccyx'][0])]);HL=np.vstack([I,Is,Pu]);B=np.array([cen(HL),cen(HL*mr),cen(load('Sacrum')[0]),cen(load('Coccyx')[0])])
def ume(A,B):
    ma,mb=A.mean(0),B.mean(0);U_,S_,Vt=np.linalg.svd((B-mb).T@(A-ma));Dg=np.diag([1,1,np.sign(np.linalg.det(U_@Vt))]);Ro=U_@Dg@Vt;return (S_*np.diag(Dg)).sum()/((A-ma)**2).sum(),Ro,ma,mb
ap=lambda q,v:q[0]*(v-q[2])@q[1].T+q[3]
q=ume(A,B);sub=srcp[::7];tr=cKDTree(tgt);chain=[q];cur=ap(q,sub);t2=None
for it in range(60):
    d,i=tr.query(cur);kd=cKDTree(cur);d2,i2=kd.query(tgt[::3]);k1=d<np.quantile(d,.85);k2=d2<np.quantile(d2,.85);q=ume(np.vstack([cur[k1],cur[i2][k2]]),np.vstack([tgt[i][k1],tgt[::3][k2]]));chain.append(q);cur=ap(q,cur)
def fem(v):
    for q in chain:v=ap(q,v)
    return v
d,_=tr.query(cur);print('female fit scale',round(float(np.prod([q[0] for q in chain])),3),'median mm',round(np.median(d)*1000,1),'90% mm',round(np.quantile(d,.9)*1000,1))
UT=nodes(g('VH_F_Uterus'));pf=['Female genital organs']
def fsave(name,keys,D,t,mat,side='m'):
    v,f=join(*[D[k] for k in keys]);m=trimesh.Trimesh(v*1000,f,process=False);v,f=dec(m,t);save(name,(fem(v/1000),f),'Female',pf,mat,side,src='HRA')
fsave('Body of uterus',['VH_F_body_of_uterus','VH_F_lower_uterine_segment'],UT,1800,'Uterus');fsave('Fundus of uterus',['VH_F_fundus_of_uterus','VH_F_cornua'],UT,900,'Uterus');fsave('Cervix of uterus',['VH_F_cervix'],UT,1200,'Mucosa')
pfb=['Hip bone','Bones of lower limb']
for sd in 'LR':
    for k,nm in(('ilium','Ilium'),('ischium','Ischium'),('pubis','Pubis')):fsave(nm,[f'VH_F_{k}_compact_bone_{sd}'],FP,2600,'Bone-4.001',sd.lower());recs[-1].update(sys='FemaleBone',path=pfb)
for k,nm in(('sacrum','Sacrum'),('coccyx','Coccyx')):fsave(nm,['VH_F_'+k],FP,3600 if k=='sacrum' else 900,'Bone-4.001');recs[-1].update(sys='FemaleBone',path=['Vertebral column','Axial skeleton'])
# mammary glands, placed on the chest over pectoralis major
pmj=load('Sternocostal head of pectoralis major muscle','l')[0]
for sd,sg in(('L',1),('R',-1)):
    G=nodes(trimesh.load('/home/claude/ana/hra/f/3d-vh-f-mammary-gland-'+sd.lower()+'.glb'));lob=[k for k in G if 'lobes' in k or 'ducts' in k or 'sinuses' in k];allv=np.vstack([G[k][0] for k in G if 'fat' in k]);c=cen(allv);S9=.86
    tgt=np.array([sg*.088,0,1.285]);lv=np.vstack([G[k][0] for k in lob]);ch=pmj[(abs(pmj[:,0]-.095)<.022)&(abs(pmj[:,2]-1.285)<.035)];cy=np.quantile(ch[:,1],.5);tgt[1]=cy-.002-(np.quantile(lv[:,1],.97)-c[1])*S9
    for keys,nm,t,mat in((lob,'Mammary gland',4200,'Gland'),([k for k in G if 'suspensory' in k],'Suspensory ligaments of breast',2600,'Ligament')):
        v,f=join(*[G[k] for k in keys]);m=trimesh.Trimesh(v*1000,f,process=False);v,f=dec(m,t);save(nm,((v/1000-c)*S9+tgt,f),'Female',['Breast','Integument'],mat,sd.lower(),src='HRA')
TB=nodes(g('VH_F_Fallopian_Tube_L'));TB.update(nodes(g('VH_F_Fallopian_Tube_R')))
for sd in 'LR':
    fsave('Uterine tube',[k for k in TB if k.endswith('_'+sd)],TB,2600,'Mucosa',sd.lower());O=nodes(g('VH_F_Ovary_'+sd));fsave('Ovary',list(O),O,420,'Gland',sd.lower())
BL=nodes(g('VH_F_Urinary_Bladder'));print('bladder',list(BL));fsave('Urinary bladder (female)',list(BL),BL,2200,'Mucosa')
cx=fem(cen(UT['VH_F_external_cervical_os'][0])[None])[0];print('cervix',cx.round(3))
# vagina: flattened tube from the cervix to the vestibule, about 8 cm
v0=np.array([0,-.004,.795]);print('vagina length mm',round(np.linalg.norm(cx-v0)*1000));save('Vagina',tube([cx+[0,.0,.004],cx*.55+v0*.45+[0,.006,0],v0],[.013,.0125,.010],16,30,(np.array([1.,0,0]),.42),cap=False),'Female',pf,'Mucosa')
for sd,s in(('l',1),('r',-1)):
    Ov=[r for r in recs if r['name']=='Ovary' and r['side']==sd][0];oc=cen(np.load(OUT+Ov['f']+'.npz')['V']);fu=fem(cen(UT['VH_F_cornua'][0])[None])[0]+[s*.018,0,0];save('Ligament of ovary',tube([fu,(fu+oc)/2+[0,.002,-.001],oc-[s*.006,0,0]],.0012,6,14),'Female',pf,'Ligament',sd)
    ir=np.array([s*.060,-.045,.885]);save('Round ligament of uterus',tube([fu+[0,-.004,-.003],(fu+ir)/2+[s*.006,-.004,.006],ir,[s*.040,-.066,.862],[s*.022,-.072,.838]],[.0020,.0017,.0010],6,30),'Female',pf,'Ligament',sd)
# ---------- hip bone, groin
for k in('Ilium','Ischium','Pubis'):save(k,(hb[k+'V'],hb[k+'T']),'SkeletalSystem100',['Hip bone','Bones of lower limb'],'Bone-4.001','l',True,src='Z-Anatomy, divided')
save('Urogenital region',(hb['GV'],hb['GT']),'Regions100',['Regions of perineum'],'Skin-2','l',True)
# ---------- ear
c0=np.array([.0398,.0003,.5]);c0[2]=1.5800;ax=np.array([.62,-.74,-.26]);ax/=np.linalg.norm(ax);e1=np.cross(ax,[0,0,1]);e1/=np.linalg.norm(e1);e2=np.cross(ax,e1)
th=np.linspace(0,2.6*2*np.pi,150);rr=3.55*np.exp(-.088*th)*mm;hh=4.1*mm*(1-np.exp(-.13*th))/(1-np.exp(-.13*th[-1]));ph=2.6
C=c0-ax*.0019+np.outer(rr*np.cos(th+ph),e1)+np.outer(rr*np.sin(th+ph),e2)+np.outer(hh,ax);save('Cochlea',tube(C,np.linspace(1.05,.48,150)*mm,10,sm=False),'NervousSystem100',['Internal ear','Ear'],'Inner ear','l',True)
ve=np.array([.0396,.0075,1.5822]);save('Vestibule',join(ell(ve,(.0019,.0027,.0024)),tube([ve+[0,-.001,-.001],C[0]],[.0014,.00105],8,10)),'NervousSystem100',['Internal ear','Ear'],'Inner ear','l',True)
def canal(nm,R,out,up,r=.00062):
    out=np.array(out,float);out/=np.linalg.norm(out);up=np.array(up,float);up-=out*(up@out);up/=np.linalg.norm(up);c=ve+out*(R+.0006)*.95;a=np.linspace(np.pi*.80,-np.pi*.80,46);P=c+R*(np.outer(np.cos(a),out)+np.outer(np.sin(a),up));rad=np.full(46,r);rad[3:9]=r*1.75;P=np.vstack([ve,P,ve]);rad=np.r_[r,rad,r];save(nm,tube(P,rad,8,sm=False),'NervousSystem100',['Internal ear','Ear'],'Inner ear','l',True)
canal('Anterior semicircular canal',.0032,(.35,-.35,.87),(.6,-.6,-.4));canal('Posterior semicircular canal',.0031,(-.05,.92,.30),(0,-.30,.92));canal('Lateral semicircular canal',.0023,(.80,.55,.10),(-.5,.8,-.15))
ty=np.array([.0483,.0045,1.5775]);tn=np.array([.80,-.35,-.48]);tn/=np.linalg.norm(tn);t1=np.cross(tn,[0,0,1]);t1/=np.linalg.norm(t1);t2=np.cross(tn,t1)
rows=[[ty-tn*.0016*(1-q)+q*(t1*.0041*np.cos(a)+t2*.0046*np.sin(a)) for a in np.linspace(0,2*np.pi,73)] for q in(.02,.3,.6,.85,1)];save('Tympanic membrane',sheet(rows,.00008),'NervousSystem100',['Middle ear','Ear'],'Mucosa','l',True)
umbo=ty-tn*.0014;mh=np.array([.0480,.0042,1.5847]);save('Malleus',join(ell(mh,(.0012,.0013,.0014)),tube([mh,mh+[-.0002,.0001,-.0020],(mh+umbo)/2+[-.0003,0,.0002],umbo],[.0010,.0006,.00065,.0004],8,16),tube([mh+[0,0,-.0026],mh+[.0014,.0,-.0029]],[.0005,.0003],6,5),tube([mh+[0,0,-.0024],mh+[0,-.0026,-.0032]],[.0004,.0002],6,6)),'SkeletalSystem100',['Auditory ossicles'],'Bone-1.001','l',True)
ib=np.array([.0474,.0066,1.5842]);sh=np.array([.0446,.0056,1.5803]);save('Incus',join(ell(ib,(.0010,.0016,.0015)),tube([ib,ib+[.0,.0032,.0002]],[.0010,.0004],8,8),tube([ib,ib+[-.0003,.0004,-.0026],sh+[.0014,.0004,.0002],sh+[.0006,0,0]],[.0009,.0006,.0004,.0004],8,14)),'SkeletalSystem100',['Auditory ossicles'],'Bone-1.001','l',True)
sf=np.array([.0417,.0066,1.5812]);sx=(sf-sh)/np.linalg.norm(sf-sh);sy=np.cross(sx,[0,0,1]);sy/=np.linalg.norm(sy);sz=np.cross(sx,sy);cr=[tube([sh+sx*.0004,sh+sx*.0014+sy*s*.0011,sf+sy*s*.0011],[.00034,.00022,.00026],6,12) for s in(1,-1)];save('Stapes',join(ell(sh,(.0004,.0004,.0004),s=1),*cr,ell(sf,(1,1,1),np.c_[sx*.00016,sy*.0015,sz*.0007],2)),'SkeletalSystem100',['Auditory ossicles'],'Bone-1.001','l',True)
save('Auditory tube',tube([[.0440,.0005,1.5795],[.035,-.0045,1.5775],[.0240,-.0105,1.5745],[.0150,-.0165,1.5720]],[.0014,.0009,.0015,.0032],10,26,(np.array([0,0,1.]),.55),cap=False),'NervousSystem100',['Middle ear','Ear'],'Mucosa','l',True)
save('Cochlear nerve',tube([[.0205,.0062,1.5803],[.028,.0035,1.5798],[.0362,.0018,1.5800]],[.0007,.0007,.0010],8,16),'NervousSystem100',['Vestibulocochlear nerve (VIII)','Cranial nerves','Peripheral nervous system'],'Nerve-8','l',True)
save('Vestibular nerve',tube([[.0205,.0066,1.5810],[.028,.0060,1.5818],[.0380,.0072,1.5824]],[.0007,.0007,.0011],8,16),'NervousSystem100',['Vestibulocochlear nerve (VIII)','Cranial nerves','Peripheral nervous system'],'Nerve-8','l',True)
# ---------- nerves
pn=lambda *p:[*p,'Peripheral nervous system'];cp=pn('Cervical plexus','Spinal nerves')
def nerve(name,paths,r,path,side='l',mir=True,mat='Nerve-2'):save(name,join(*[tube(p,r if i==0 else r*.7,7,max(14,int(np.linalg.norm(np.diff(np.array(p),axis=0),axis=1).sum()/.0028))) for i,p in enumerate(paths)]),'NervousSystem100',path,mat,side,mir)
heart=np.vstack([load(k)[0] for k in('Left ventricle','Right ventricle','Left atrium','Right atrium')]);
def out(z,s,y):h=heart[(abs(heart[:,2]-z)<.006)&(abs(heart[:,1]-y)<.012)];return [s*((h[:,0]*s).max()+.0035) if len(h) else s*.03,y,z]
nerve('Phrenic nerve',[[[.021,.012,1.487],[.029,.002,1.472],[.0335,-.0085,1.452],[.030,-.012,1.425],[.029,-.017,1.402],[.0345,-.026,1.375],[.040,-.034,1.345],out(1.318,1,-.036),out(1.295,1,-.038),out(1.272,1,-.038),out(1.250,1,-.036)],[[.022,.014,1.476],[.031,.0,1.466],[.0335,-.0085,1.452]],[[.022,.014,1.500],[.027,.006,1.482],[.0335,-.0085,1.452]]],.0010,cp,'l',False)
nerve('Phrenic nerve',[[[-.021,.012,1.487],[-.029,.002,1.472],[-.0335,-.0085,1.452],[-.030,-.013,1.425],[-.0295,-.018,1.400],[-.0320,-.020,1.365],out(1.330,-1,-.026),out(1.305,-1,-.026),out(1.280,-1,-.026),out(1.258,-1,-.022)],[[-.022,.014,1.476],[-.031,.0,1.466],[-.0335,-.0085,1.452]],[[-.022,.014,1.500],[-.027,.006,1.482],[-.0335,-.0085,1.452]]],.0010,cp,'r',False)
sk=trimesh.util.concatenate([trimesh.Trimesh(*load(k,s),process=False) for k,s in(('Occipital bone','m'),('Parietal bone','l'),('Temporal bone','l'))]);hc=np.array([0,.015,1.615])
def scalp(p,o=.004):
    p=np.array(p,float);d=p-hc;d/=np.linalg.norm(d);loc,_,_=sk.ray.intersects_location([hc+d*.2],[-d]);return hc+d*(max((loc-hc)@d)+o) if len(loc) else p
nerve('Greater occipital nerve',[[[.012,.036,1.535],[.017,.050,1.531],[.018,.066,1.546],scalp([.018,.09,1.574]),scalp([.027,.11,1.600]),scalp([.034,.11,1.632]),scalp([.036,.10,1.668]),scalp([.036,.08,1.695])],[scalp([.027,.11,1.600]),scalp([.018,.11,1.632]),scalp([.017,.10,1.672])],[scalp([.027,.11,1.600]),scalp([.045,.09,1.632]),scalp([.052,.07,1.665])]],.0011,pn('Spinal nerves'))
nerve('Lesser occipital nerve',[[[.024,.020,1.515],[.042,.030,1.508],[.054,.041,1.522],[.059,.050,1.548],scalp([.062,.050,1.578]),scalp([.065,.055,1.605]),scalp([.066,.052,1.632])]],.0009,cp)
nerve('Great auricular nerve',[[[.024,.020,1.505],[.043,.030,1.495],[.054,.028,1.500],[.061,.010,1.522],[.065,.002,1.550]],[[.061,.010,1.522],[.066,.014,1.552],[.066,.018,1.575]]],.0010,cp)
nerve('Transverse cervical nerve',[[[.024,.020,1.500],[.043,.030,1.489],[.054,.018,1.487],[.050,-.010,1.486],[.036,-.030,1.482]],[[.050,-.010,1.486],[.036,-.030,1.500],[.024,-.040,1.508]],[[.050,-.010,1.486],[.034,-.030,1.462],[.022,-.034,1.447]]],.0009,cp)
nerve('Supraclavicular nerves',[[[.024,.018,1.487],[.044,.026,1.474],[.056,.010,1.450],[.050,-.030,1.424],[.045,-.055,1.405]],[[.044,.026,1.474],[.066,.012,1.448],[.088,-.026,1.426],[.092,-.044,1.408]],[[.044,.026,1.474],[.072,.020,1.450],[.112,.0,1.436],[.140,.004,1.425]]],.0009,cp)
nerve('Superior laryngeal nerve',[[[.0265,.002,1.540],[.0235,-.002,1.520],[.0225,-.010,1.504],[.0170,-.020,1.4965]],[[.0225,-.010,1.504],[.0225,-.018,1.480],[.0165,-.021,1.463]]],.0008,pn('Vagus nerve (X)','Cranial nerves'))
nerve('Recurrent laryngeal nerve',[[[.021,-.022,1.390],[.022,-.018,1.362],[.0165,-.004,1.352],[.0140,.012,1.362],[.0140,.012,1.400],[.0140,.008,1.435],[.0135,.002,1.4605]]],.0009,pn('Vagus nerve (X)','Cranial nerves'),'l',False)
nerve('Recurrent laryngeal nerve',[[[-.0235,-.022,1.425],[-.0240,-.015,1.408],[-.0205,-.004,1.4035],[-.0165,.006,1.415],[-.0145,.007,1.438],[-.0135,.002,1.4605]]],.0009,pn('Vagus nerve (X)','Cranial nerves'),'r',False)
mx=pn('Maxillary nerve','Trigeminal nerve (V)','Cranial nerves')
nerve('Nasopalatine nerve',[[[.0140,-.0335,1.5765],[.0070,-.0350,1.5790],[.0022,-.0400,1.5775],[.0022,-.0560,1.5680],[.0022,-.0730,1.5570],[.0020,-.0795,1.5510],[.0008,-.0808,1.5440]]],.00065,mx)
nerve('Greater palatine nerve',[[[.0150,-.0335,1.5765],[.0168,-.0400,1.5640],[.0170,-.0465,1.5520],[.0145,-.0600,1.5480],[.0095,-.0720,1.5465],[.0050,-.0780,1.5455]],[[.0170,-.0465,1.5520],[.0125,-.0560,1.5490],[.0080,-.0640,1.5480]]],.0007,mx)
nerve('Inferior gluteal nerve',[[[.036,.046,.904],[.046,.058,.893],[.060,.069,.888],[.080,.076,.895]],[[.046,.058,.893],[.060,.072,.868],[.082,.074,.858]],[[.046,.058,.893],[.054,.074,.858],[.072,.074,.830]]],.0014,pn('Lumbosacral plexus','Spinal nerves'))
nerve('Greater splanchnic nerve',[[[.0310,.0480,1.290],[.0250,.0400,1.262],[.0225,.0330,1.230],[.0190,.0220,1.195],[.0140,.0060,1.168],[.0120,-.0060,1.150]],[[.0310,.0480,1.262],[.0250,.0400,1.243],[.0225,.0330,1.230]],[[.0310,.0460,1.236],[.0245,.0370,1.220],[.0212,.0290,1.212]]],.0010,pn('Sympathetic part','Autonomic division'),mat='Nerve-5')
# ---------- craniocervical ligaments
jp=['Atlanto-occipital joint','Atlanto-axial joints','Joints of vertebral column'];J='Joints100';oc=load('Occipital bone')[0];lo=oc[(abs(oc[:,0])<.004)&(oc[:,1]<.02)&(oc[:,2]<1.575)];ba=lo[lo[:,2].argmin()];ba=np.array([0,ba[1],ba[2]]);ho=oc[(abs(oc[:,0])<.004)&(oc[:,1]>.035)&(oc[:,2]<1.60)];op=ho[(ho[:,1]-ho[:,2]*0).argmin()];op=np.array([0,op[1],op[2]]);print('basion',ba.round(4),'opisthion',op.round(4))
dn=np.array([0,.0100,1.5505]);save('Alar ligament',tube([[.0035,.0110,1.5490],[.0090,.0118,1.5528],[.0145,.0128,1.5555]],[.0022,.0019,.0024],8,12),J,jp,'Ligament','l',True)
save('Apical ligament of dens',tube([dn,(dn+ba)/2,ba+[0,.001,.0]],[.0010,.0009,.0012],7,8),J,jp,'Ligament')
save('Transverse ligament of atlas',tube([[-.0125,.0085,1.5432],[-.0070,.0140,1.5432],[0,.0162,1.5432],[.0070,.0140,1.5432],[.0125,.0085,1.5432]],[.0024,.0026,.0030,.0026,.0024],10,26,(np.array([0,0,1.]),.42)),J,jp,'Ligament')
xs=np.linspace(-1,1,33);row=lambda c,w,b=0:[np.array(c)+[x*w,b*x*x,0] for x in xs]
save('Tectorial membrane',sheet([row([0,.0175,1.5230],.0065),row([0,.0182,1.5380],.0080),row([0,.0182,1.5490],.0095),row(ba+[0,.0045,.0045],.0110),row(ba+[0,-.0010,.0125],.0110)],.0004),J,jp,'Ligament')
save('Anterior atlanto-occipital membrane',sheet([row([0,-.0010,1.5475],.0150,.009),row([0,-.0005,1.5520],.0150,.010),row(ba+[0,-.0035,.0005],.0140,.011)],.0004),J,jp,'Ligament')
save('Posterior atlanto-occipital membrane',sheet([row([0,.0420,1.5445],.0180,-.016),row([0,.0440,1.5490],.0170,-.016),row(op+[0,.0,-.0004],.0160,-.014)],.0004),J,jp,'Ligament')
# ---------- lymphatic ducts
az=load('Azygos vein')[0]
def azy(z,dx=.0062):q=az[abs(az[:,2]-z)<.006];q=q[q[:,1]>-.02];m=q.mean(0);return [m[0]+dx,m[1]-.001,z]
L='LymphoidOrgans100';lp=['Lymphatic trunks and ducts'];D=[[-.0045,-.0085,1.128]]+[azy(z) for z in(1.165,1.195,1.225,1.255,1.285,1.315)]+[[.0035,.0310,1.345],[.0150,.0270,1.372],[.0200,.0190,1.400],[.0240,.0110,1.428],[.0290,.0020,1.4365],[.0325,-.0080,1.428],[.0310,-.0150,1.4145]]
save('Thoracic duct',tube(D,[.0016,.0014,.0013,.0015,.0017],8,110),L,lp,'Lymph-3');save('Cisterna chyli',tube([[-.0055,-.0150,1.086],[-.0055,-.0140,1.103],[-.0050,-.0105,1.119],[-.0045,-.0085,1.128]],[.0010,.0036,.0033,.0016],10,24),L,lp,'Lymph-3')
save('Right lymphatic duct',tube([[-.0290,.0020,1.4350],[-.0320,-.0070,1.428],[-.0305,-.0150,1.4150]],.0013,7,14),L,lp,'Lymph-3')
# ---------- small muscles
def mus(name,P,r,path,flat,mat='Ingestion'):save(name,tube(P,r,10,18,(np.array(flat[0],float),flat[1])),'MuscularSystem100',path,mat,'l',True)
pal=['Muscles of soft palate and fauces'];per=['Perineal muscles','Muscles of pelvis']
mus('Levator veli palatini muscle',[[.0225,-.0085,1.5690],[.0165,-.0155,1.5620],[.0100,-.0230,1.5550],[.0025,-.0290,1.5535]],[.0014,.0024,.0024,.0020],pal,([0,0,1],.7));mus('Tensor veli palatini muscle',[[.0205,-.0160,1.5745],[.0185,-.0240,1.5640],[.0158,-.0300,1.5520]],[.0042,.0032,.0010],pal,([0,1,0],.28))
mus('Palatoglossus muscle',[[.0060,-.0300,1.5490],[.0145,-.0300,1.5420],[.0165,-.0320,1.5320],[.0140,-.0360,1.5250]],[.0016,.0018,.0020,.0016],pal,([0,1,0],.6));mus('Styloglossus muscle',[[.0370,-.0030,1.5470],[.0290,-.0160,1.5360],[.0190,-.0280,1.5270],[.0155,-.0500,1.5240]],[.0010,.0022,.0026,.0014],['Muscles of tongue'],([0,0,1],.5))
mus('Superficial transverse perineal muscle',[[.0470,.0330,.8080],[.0250,.0300,.8010],[.0015,.0300,.8000]],[.0018,.0030,.0022],per,([0,1,0],.6),'Orbicularis/Constrictor');mus('Ischiocavernosus muscle',[[.0450,.0300,.8060],[.0360,.0100,.8090],[.0250,-.0080,.8140],[.0140,-.0250,.8200]],[.0016,.0042,.0040,.0014],per,([0,0,1],.55),'Orbicularis/Constrictor');mus('Bulbospongiosus muscle',[[.0020,.0290,.7990],[.0090,.0150,.7980],[.0095,-.0030,.8010],[.0040,-.0190,.8070]],[.0018,.0040,.0040,.0014],per,([0,0,1],.6),'Orbicularis/Constrictor')
json.dump(dict(recs=recs,marks=[]),open('hq/Own.json','w'));print(len(recs),'own parts, tri',sum(r['tri'] for r in recs))
