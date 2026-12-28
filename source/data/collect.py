import json,re
SYS=['Regions100','MuscularSystem100','SkeletalSystem100','Joints100','NervousSystem100','CardioVascular41','VisceralSystem100','LymphoidOrgans100','Own']
D={f:json.load(open(f+'.json')) for f in SYS}
def clean(n):
    n=n.strip();n=re.sub(r"\*|'+$|\.$",'',n).strip()
    m=re.fullmatch(r'\((.*)\)',n);n=m.group(1) if m else n
    return re.sub(r'\s+',' ',n).strip()
TA={}
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
for i,l in enumerate(open('/home/claude/ana/TA2.csv',encoding='utf-8-sig')):
    p=l.strip().strip('"').split(';')
    if len(p)>3 and p[1] and p[2]:TA.setdefault(norm(p[1]),(p[0],p[2].strip(),p[1].strip()))
SY={'oesoph':'esoph','ae':'e'}
def ta(n):
    n0=re.sub(r'\s*\((?!C1|C2|I|V|X).*?\)','',n);c=[n,n0]
    for v in list(c):c+= [re.sub(r' (muscle|bone|nerve|artery|vein|ligament)$','',v),v+' muscle',v+' bone',re.sub(r's$','',v),v+'s',re.sub(r' of (left|right) (kidney|lung)$','',v),re.sub(r'^(Left|Right) ','',v),re.sub(r' \([IVX+B]+\)$','',v),re.sub(r' \(.*\)$','',v),v.replace(' muscles',' muscle'),v.replace('arteries','artery').replace('veins','vein').replace('nerves','nerve')]
    for v in c:
        if norm(v) in TA:return TA[norm(v)]
if __name__=='__main__':
    U={}
    for f in SYS:
        for r in D[f]['recs']:
            if r['kind']=='part':U.setdefault(clean(r['name']),f)
    M={}
    for f in SYS:
        for m in D[f]['marks']:M.setdefault(clean(m['name']),f)
    A=[n for n in U if not ta(n)];B=[n for n in M if not ta(n) and n not in U]
    print(len(U),'structures, unmatched',len(A),'|',len(M),'landmarks, unmatched',len(B));print('A:','; '.join(A));print('B:','; '.join(B))
    json.dump([sorted(U),sorted(set(M)-set(U))],open('names_all.json','w'))
