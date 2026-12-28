import numpy as np,json,re,trimesh,struct,sys,os
from nm import *
import parts_old as PO
P='parts_hq/'
LAY=['skin','muscle','fascia','bone','joint','nerve','brain','artery','vein','organ','lymph']
def hx(s):s=s.lstrip('#');return [int(s[i:i+2],16) for i in(0,2,4)]
BRAIN={'Frontal lobe':'#e0b3a6','Parietal lobe':'#d9b98c','Temporal lobe':'#c9a3b8','Occipital lobe':'#a9b48f','Limbic lobe':'#d39a86','Interlobar sulci':'#b98d80','Cerebellum':'#cf9f8d','Brain-Inner':'#caa195','White matter':'#ede3d6','Nucleus':'#b7848c','Nucleus (efferent fibers)':'#c8785f','Nucleus (afferent fibers)':'#6f94b8','LCR':'#9cc7d8','Cornea':'#cfe3ea','Eye':'#eee9e2','Mucosa':'#d79a90'}
def color(mat,sys,name,lay):
    m=re.sub(r'\.\d+$','',mat)
    if lay=='skin':return hx('#dcb095' if 'Nail' not in m else '#efd6cb')
    if lay=='artery':return hx('#c43c36') if 'Pulm' not in m else hx('#5b7fc0')
    if lay=='vein':return hx('#4a6fb5') if 'Pulm' not in m else hx('#c65a50')
    if lay=='nerve':return hx('#e7b93c')
    if lay=='brain':return hx(BRAIN.get(m,'#cfaea0'))
    if lay=='lymph':return hx('#7fae6a') if 'Lymph' in m else hx('#9a5f6f')
    if m=='Tendon':return hx('#ece1cf')
    if m in('Ligament',):return hx('#d6dcd3') if lay=='joint' else hx('#e2ddcf')
    if m.startswith('Cartilage'):return hx('#a9c4cf')
    if m.startswith('Teeth-roots'):return hx('#e4d5b5')
    if m.startswith('Teeth'):return hx('#f6f1e6')
    if m.startswith('Bone') or m=='Suture-1':
        h=hx('#e6d8bd');k=(sum(map(ord,name))%7-3)*2;return [min(255,v+k) for v in h]
    if m.startswith('Articular capsule'):return hx('#c9d3dc')
    if m=='Bursa':return hx('#8fb9d6')
    if m=='Fat':return hx('#efd27a')
    if lay=='fascia':return hx('#d9d2c6')
    if lay=='muscle':h=hx('#a93f3a');k=(sum(map(ord,name))%9-4)*3;return [max(0,min(255,h[0]+k)),max(0,min(255,h[1]+k//2)),h[2]+k//2]
    O={'Organ':'#9c4f45','Gland':'#d8a57f','Mucosa':'#d98f86','Intestine':'#d9a08c','Gallbladder':'#7e9a57','Ductus':'#cdb87c','Peritoneum':'#e4cf9b','Uterus':'#cb7f7c','Inner ear':'#b9a3d6','Nucleus':'#d8a57f'}
    if m in O:return hx(O[m])
    if m.startswith('Lung'):return hx(['#d79c9a','#cf9391','#dda7a3','#c98b8b'][sum(map(ord,m))%4])
    if m.startswith('Bronchi'):return hx('#b9c9cc')
    return hx('#d3b9a5')
def layer(r,n):
    s=r['sys'];M=' '.join(r['mats']);p=' '.join(r['path'])
    if s=='Regions100':return 'skin'
    if s=='SkeletalSystem100' or s=='FemaleBone':return 'bone'
    if s=='Joints100':return 'joint'
    if s=='MuscularSystem100':
        if re.search(r'[Ff]ascia\b|Tendinous arch|bursa|sheath|septum|retinacul|aponeurosis|Linea alba|tract|arch$|ligament|[Tt]endinous ring|Trochlea of|tarsus|raphe',n) and not re.search('Tensor fasci',n):return 'fascia'
        return 'muscle'
    if s=='NervousSystem100':
        if re.search('Central nervous|Meninges|Eye|eye|visual|Ear|ear|Brain|brain|Encephalon|Telenceph|cerebr|Cerebell|Spinal cord|spinal cord|ventricle|Pons|Medulla|gyri|sulci|lobe',p) and 'Peripheral' not in p and 'Cranial nerves' not in p:return 'brain'
        if re.search('ventricle|gyrus|gyri|sulcus|nucleus|tract$|Falx|Tentorium|dura|commissure|colliculus|peduncle|Aqueduct|chiasm|matter',n):return 'brain'
        return 'nerve'
    if s=='CardioVascular41':
        if re.search('ventricle$|atrium$|leaflet|papillary|valve',n):return 'organ'
        return 'vein' if any('Vein' in m or 'vein' in m for m in r['mats']) or re.search('vein|venous|sinus',n) else 'artery'
    if s=='LymphoidOrgans100':return 'lymph'
    return 'organ'
REG=['head','neck','thorax','abdomen','pelvis','shoulder','arm','forearm','hand','hip','thigh','knee','leg','foot']
def region(c,lo,hi,lay,n):
    x=abs(c[0]);z=c[2]
    if hi[2]-lo[2]>.9 and x<.12:return 'trunk'
    if re.search(r'(of|and) hand|digit|palmar|carpal|metacarp|pollic|thumb',n.lower()) and x>.2 and z<.93:return 'hand'
    if x>.135 and z>.76 and z<1.46:
        if z<.875 and x>.22:return 'hand'
        if z<1.10 and x>.17:return 'forearm'
        if z<1.33 and x>.16:return 'arm'
        if z>=1.30:return 'shoulder'
    if z<.105:return 'foot'
    if z<.375:return 'leg'
    if z<.50:return 'knee'
    if z<.80:return 'thigh'
    if z<1.0:
        if lay in('muscle','fascia','joint','nerve') and x>.07:return 'hip'
        return 'pelvis'
    if z<1.20:return 'abdomen'
    if z<1.40:return 'shoulder' if x>.12 else 'thorax'
    if z<1.525:return 'shoulder' if x>.09 else 'neck'
    return 'head'
HEADN=re.compile('of head|cerebr|crani|mandib|maxill|tongue',re.I)
MALE=re.compile(r'\b(testis|testes|testicular|epididymis|ductus deferens|ejaculatory|seminal|prostate|prostatic|penis|scrot|urethra|urinary bladder$)',re.I)
ACT={'Abductor':'abd','Adductor':'add','Extension':'ext','Flexion':'flex','External rotation':'er','Internal rotator':'ir','Internal rotation':'ir','Flexion fingers':'flexf','Extension fingers':'extf','Levator':'lev','Depressor':'dep','Orbicularis/Constrictor':'con','Extensor extremities':'extf','Extension hand/foot':'exth','Flexion hand/foot':'flexh','Biarticular':'bi','Ingestion':'swal','Phonation':'phon','Masticator':'mast','Trapezius':'trap'}
for _f in SYS:
    D[_f]=json.load(open('hq/'+_f+'.json'))
allr=[r for f in SYS for r in D[f]['recs']]
hipz=['Ilium','Ischium','Pubis']
parts=[];att=[];key={}
def geo(r):
    z=np.load(P+r['f']+'.npz');return z['V'].astype(np.float64),z['T'].astype(np.int64),z['M'].astype(int)
MUSN={clean(r['name']) for r in allr if r['kind']=='part' and r['sys']=='MuscularSystem100'}
easy=PO.EASY
def add(r,n0,V,T,M,extra=None):
    n=RN.get(n0,n0)
    if r['sys']=='VisceralSystem100' and n0=='Sigmoid colon':n='Rectum and anal canal'
    if extra:n=extra
    L=layer(r,n);nmz=names(n,L=='muscle');lo,hi=V.min(0),V.max(0);c=(lo+hi)/2
    if r['mir'] is False and r['side']=='m':side='m'
    else:side=r['side']
    sex='f' if r['sys'] in('Female','FemaleBone') else ''
    if r['sys']!='FemaleBone' and n in hipz+['Sacrum','Coccyx'] or MALE.search(n) and not sex:sex='m'
    V,T,M=refine(V,T,M)
    act=[ACT[re.sub(r'\.\d+$','',m)] for m in r['mats'] if re.sub(r'\.\d+$','',m) in ACT] if L=='muscle' else []
    k=dict(n=n,L=L,r=region(c,lo,hi,L,n),side=side,mir=bool(r['mir']),sex=sex,nm=nmz,act=act[:1],par=clean(r['path'][0]) if r['path'] else '',src={'own':1,'BodyParts3D':2,'HRA':3,'Z-Anatomy, divided':4}.get(r.get('src'),5 if extra or n!=n0 and n in('Rectum and anal canal','Jejunum and ileum') else 0),V=V,T=T,M=M,mats=r['mats'],c=c,rad=float(np.linalg.norm(hi-lo)/2))
    d=1 if n in easy else 2 if nmz['de'] or fam(n) else 3
    k['d']=d;parts.append(k)
def normals(V,T):
    a=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);N=np.zeros_like(V)
    for k in range(3):np.add.at(N,T[:,k],a)
    l=np.linalg.norm(N,axis=1);l[l==0]=1;return N/l[:,None]
def refine(V,T,M):
    for _ in range(2):
        e=np.linalg.norm(V[T[:,0]]-V[T[:,1]],axis=1);ext=np.ptp(V,axis=0).max();lim=max(.0014,min(.0038,ext/32))
        if len(T)>14000 or np.quantile(e,.6)<lim:break
        N=normals(V,T);E=np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1);u,inv=np.unique(E,axis=0,return_inverse=True);inv=inv.reshape(-1);a,b=u[:,0],u[:,1];m=(V[a]+V[b])/2
        pa=m-N[a]*((m-V[a])*N[a]).sum(1)[:,None];pb=m-N[b]*((m-V[b])*N[b]).sum(1)[:,None];co=(N[a]*N[b]).sum(1);w=np.clip((co-.55)/.25,0,1)[:,None];m=m+w*.75*((pa+pb)/2-m)
        n=len(T);k=len(V)+inv;x,y,z=k[:n],k[n:2*n],k[2*n:];V=np.vstack([V,m]);T=np.vstack([np.c_[T[:,0],x,z],np.c_[x,T[:,1],y],np.c_[z,y,T[:,2]],np.c_[x,y,z]]);M=np.tile(M,4)
    return V,T,M
def split(V,T,M,f):
    q=f(V[T].mean(1));out=[]
    for g in sorted(set(q)):
        t=T[q==g];u,i=np.unique(t,return_inverse=True);out.append((g,V[u],i.reshape(-1,3),M[q==g]))
    return out
for r in allr:
    V,T,M=geo(r);n=clean(r['name'])
    if r['kind']=='attach':
        host=clean(re.sub(r'\.(l|r)$','',r['path'][0])) if r['path'] else '';att.append(dict(n=n,e=r['suf'][0],host=host,V=V,T=T,mir=r['mir'],side=r['side'],hipc=V.mean(0)));continue
    if n=='Urogenital region' and r.get('src')!='own':continue
    if n=='Descending colon':
        for g,v,t,m in split(V,T,M,lambda c:(c[:,2]<.968).astype(int)):add(r,n,v,t,m,'Sigmoid colon' if g else 'Descending colon')
        continue
    if n=='Ascending colon':
        for g,v,t,m in split(V,T,M,lambda c:(c[:,2]<.968).astype(int)):add(r,n,v,t,m,'Caecum' if g else 'Ascending colon')
        continue
    add(r,n,V,T,M)
order={l:i for i,l in enumerate(LAY)};parts.sort(key=lambda k:(order[k['L']],REG.index(k['r']) if k['r'] in REG else 99,k['n']))
print('parts',len(parts),{l:sum(p['L']==l for p in parts) for l in LAY});from collections import Counter;print(Counter(p['r'] for p in parts))
idx={}
for i,p in enumerate(parts):idx.setdefault((p['n'],p['side'] if not p['mir'] else 'l'),i);idx.setdefault(p['n'],i)
bones=[i for i,p in enumerate(parts) if p['L']=='bone' and p['sex']!='f'];from scipy.spatial import cKDTree
hk={i:cKDTree(parts[i]['V']) for i in bones if parts[i]['n'] in hipz}
def hosti(h,c):
    if h=='Hip bone':cc=np.abs(c)*[1,0,0]+c*[0,1,1];return min(hk,key=lambda i:hk[i].query(cc)[0])
    return idx.get(RN.get(h,h))
# attachments: which bones a muscle starts from and ends on
miss=Counter();org={};ins={}
for a in att:
    a['b']=hosti(a['host'],a['hipc']);cand=[i for i,p in enumerate(parts) if p['n']==a['n'] and p['L'] in('muscle','fascia')]
    if not cand:
        base=re.sub(r'( muscle)?$','',a['n']);cand=[i for i,p in enumerate(parts) if p['L'] in('muscle','fascia') and re.search(r'\b'+re.escape(base)+r'\b',p['n'],re.I)]
    if not cand:
        X={'Triceps surae muscle':['Lateral head of gastrocnemius','Medial head of gastrocnemius','Soleus muscle'],'Quadriceps femoris muscle':['Rectus femoris muscle','Vastus lateralis muscle','Vastus medialis muscle','Vastus intermedius muscle'],'Erector spinae':['Iliocostalis lumborum muscle','Longissimus thoracis muscle'],'Common extensor tendon':['Extensor digitorum','Extensor carpi radialis brevis','Extensor digiti minimi','Humeral head of extensor carpi ulnaris'],'Trochanteric insertion':[]}.get(a['n'],[]);cand=[i for i,p in enumerate(parts) if p['n'] in X]
    if not cand:miss[a['n']]+=1
    a['m']=cand[:4]
    for m in a['m']:
        if a['b'] is not None:(org if a['e']=='o' else ins).setdefault(m,[]).append(a['b'])
print('attachments without muscle',dict(miss))
# areas that the source gives for the right side only: move them to the left side and mirror them like the rest
fl_=0
for a in att:
    if a['b'] is not None and parts[a['b']]['mir'] and a['V'][:,0].min()<-.01:a['V']=a['V']*[-1,1,1];a['T']=a['T'][:,::-1];a['mir']=True;fl_+=1
print('flipped areas',fl_)
# landmarks
marks=[];seen=set()
for f in SYS:
    for m in D[f]['marks']:
        h=m['host'];s='r' if h.endswith('.r') else 'l' if h.endswith('.l') else 'm'
        if s=='r':continue
        hn=clean(re.sub(r'\.(l|r)$','',h));n=clean(m['name'])
        if hn in('Kidney','Malleus','Incus','Stapes','Cochlea','Vestibule','Heart') or 'of kidney' in n:continue
        i=hosti(hn,np.array(m['p']))
        if i is None:continue
        k=(n,i)
        if k in seen:continue
        seen.add(k);q=names(n);marks.append([i,q['la'],q['cl'],q['de'] or 0,q['en'],[round(v,4) for v in m['p']],m['n']])
print('landmarks',len(marks))
# ---------- geometry per layer: ambient occlusion, colours, packing
LO=np.array([-.45,-.26,-.10]);SP=2.0
rng=np.random.default_rng(1)
def fib(n):
    i=np.arange(n)+.5;ph=np.arccos(1-i/n);th=np.pi*(1+5**.5)*i;return np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]
HEM=fib(72)
def bake(V,N,scene,dist):
    out=[]
    for q in range(0,len(V),400000):
        v,n=V[q:q+400000],N[q:q+400000];acc=np.zeros(len(v));t=np.where(np.abs(n[:,[2]])<.9,[[0,0,1.]],[[1.,0,0]]);u=np.cross(t,n);u/=np.linalg.norm(u,axis=1)[:,None]+1e-9;w=np.cross(n,u)
        for d in HEM:
            dr=u*d[0]+w*d[1]+n*d[2];h=scene.run((v+n*.0005).astype(np.float32),dr.astype(np.float32),query='DISTANCE');acc+=np.minimum(h,dist)/dist*d[2]
        out.append(acc/HEM[:,2].sum())
    return np.concatenate(out)
from embreex import rtcore_scene as rtcs;from embreex.mesh_construction import TriangleMesh
os.makedirs('bin',exist_ok=True);files={}
CNT=0
for L in LAY+['attach']:
    items=[(i,p) for i,p in enumerate(parts) if p['L']==L] if L!='attach' else None
    Vs=[];Ts=[];Ns=[];Cs=[];Ids=[];o=0;fl=[]
    src=items if items is not None else list(enumerate(att))
    for i,p in src:
        V,T=p['V'],p['T'];N=normals(V,T)
        if items is not None:
            pal=np.array([color(m,None,p['n'],L) for m in (p['mats'] or [''])],float);fc=pal[np.clip(p['M'],0,len(pal)-1)];C=np.zeros((len(V),3));w=np.zeros(len(V))
            for k in range(3):np.add.at(C,T[:,k],fc);np.add.at(w,T[:,k],1)
            C/=np.maximum(w,1)[:,None];ten=np.array([1. if re.match('Tendon|Ligament',m) else 0 for m in (p['mats'] or [''])]);tw=np.zeros(len(V))
            for k in range(3):np.add.at(tw,T[:,k],ten[np.clip(p['M'],0,len(ten)-1)])
            tw/=np.maximum(w,1);pid=i
        else:
            V=V+N*.0004;C=np.tile(hx('#d9534a' if p['e']=='o' else '#3f7fd0'),(len(V),1)).astype(float);tw=np.zeros(len(V));pid=i
        Vs.append(V);Ts.append(T+o);Ns.append(N);Cs.append(np.c_[C,tw*255]);Ids.append(np.full(len(V),pid));o+=len(V)
    V=np.vstack(Vs);T=np.vstack(Ts);N=np.vstack(Ns);C=np.vstack(Cs);I=np.concatenate(Ids)
    if L=='attach':ao=np.ones(len(V))
    else:
        sx=np.array([parts[k]['sex'] or '-' for k in range(len(parts))])[I];mk=np.array([parts[k]['mir'] for k in range(len(parts))])[I];ao=np.ones(len(V))
        # male and female variants overlap: each is shaded without the other
        for own,other in ((sx!='f','f'),(sx=='f','m')):
            if not own.any():continue
            K=T[sx[T[:,0]]!=other];sc=rtcs.EmbreeScene();TriangleMesh(sc,V[K].astype(np.float32));Tm=K[mk[K[:,0]]]
            if len(Tm):TriangleMesh(sc,(V*[-1,1,1])[Tm[:,::-1]].astype(np.float32))
            ao[own]=bake(V[own],N[own],sc,.012 if L in('skin','lymph','artery','vein','nerve') else .03)
        ao=.28+.72*ao**.85
    buf=np.zeros(len(V),dtype=[('p','<f4',3),('n','<i2',3),('i','<u2'),('c','u1',4),('a','u1'),('z','u1',3)]);buf['p']=V;buf['n']=np.clip(np.round(N*32767),-32767,32767);buf['i']=I;buf['c']=np.clip(np.round(C),0,255);buf['a']=np.clip(np.round(ao*255),0,255)
    buf.tofile(f'bin/{L}.v');T.astype('<u4').tofile(f'bin/{L}.i');files[L]=[len(V),len(T)*3];print(L,len(V),len(T),'ao',ao.mean().round(2),flush=True)
def axis(V):
    c=V-V.mean(0);w,v=np.linalg.eigh(c.T@c);return v[:,2]
data=dict(files=files,layers=LAY,parts=[],att=[[a['b'] if a['b'] is not None else -1,a['m'],a['e'],int(bool(a['mir']))] for a in att],marks=marks)
for i,p in enumerate(parts):
    q=p['nm'];par=idx.get((p['par'],p['side'])) if (p['par'],p['side']) in idx else idx.get(p['par']);par=par if par is not None and par!=i and p['L'] in('artery','vein','nerve','organ') else -1
    u=lambda d:sorted(set(d.get(i,[])),key=lambda b:parts[b]['n'])
    data['parts'].append([LAY.index(p['L']),p['r'],p['side'] if not p['mir'] else 'b',p['sex'],q['la'],q['cl'],q['de'] or 0,q['en'],p['act'][0] if p['act'] else 0,par,u(org),u(ins),p['src'],p['d'],[round(float(v),4) for v in p['c']],round(p['rad'],4),[round(float(v),2) for v in axis(p['V'])] if p['L']=='muscle' else 0,q['ta'] or 0])
json.dump(data,open('data.json','w'),ensure_ascii=False,separators=(',',':'));print('json',os.path.getsize('data.json'))
