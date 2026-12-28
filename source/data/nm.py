import re,json
from collect import *
DE=dict(x.split('=',1) for l in open('de.txt') for x in l.strip().split(';') if '=' in x)
RN={'Jejunum':'Jejunum and ileum','Sigmoid colon#Z':'Rectum and anal canal','Inferior vein of left ventricle (//Posterior \'\')':'Posterior vein of left ventricle','Inferior nasal concha bone':'Inferior nasal concha','Posterior transverse collateral sulcus':'Posterior transverse collateral sulcus','Lat_Fis-ant-Horizont':'Lateral sulcus, anterior ramus','Lat_Fis-ant-Vertical':'Lateral sulcus, ascending ramus','Lat_Fis-post':'Lateral sulcus, posterior ramus','Sulcus interm_prim-Jensen':'Intermediate sulcus of Jensen','Tendon sheath - abd. pollicis longus - ext. pollicis brevis':'Tendon sheath of abductor pollicis longus and extensor pollicis brevis','Straight gyrus (Gyrus rectus)':'Straight gyrus',"Central canal'":'Central canal'}
DE['Inferior nasal concha']='Untere Nasenmuschel'
LA={'Rectum and anal canal':'Rectum et canalis analis','Jejunum and ileum':'Jejunum et ileum','Caecum':'Caecum','Ligament of ovary':'Ligamentum ovarii proprium','Greater splanchnic nerve':'Nervus splanchnicus major','Middle genicular artery':'Arteria media genus','Artery of central sulcus':'Arteria sulci centralis','Artery of precentral sulcus':'Arteria sulci precentralis','Branch to angular gyrus':'Ramus gyri angularis','Prefrontal artery':'Arteria prefrontalis','Lateral frontobasal artery':'Arteria frontobasalis lateralis','Posterior parietal artery':'Arteria parietalis posterior','Anterior temporal branch':'Ramus temporalis anterior','Posterior temporal branch':'Ramus temporalis posterior','Temporo-occipital branch':'Ramus temporooccipitalis','Distal lateral striate branches':'Rami striati laterales distales','Proximal lateral striate branches':'Rami striati laterales proximales','Insular branches of middle cerebral artery (M2-segment)':'Rami insulares arteriae cerebri mediae (M2)','Lateral sulcus, anterior ramus':'Sulcus lateralis, ramus anterior','Lateral sulcus, ascending ramus':'Sulcus lateralis, ramus ascendens','Lateral sulcus, posterior ramus':'Sulcus lateralis, ramus posterior','Intermediate sulcus of Jensen':'Sulcus intermedius primus','Paracentral gyrus and sulcus':'Gyrus et sulcus paracentralis','Inferior occipital gyrus and sulcus':'Gyrus et sulcus occipitalis inferior','Lateral occipital gyrus (Middle occipital gyrus)':'Gyrus occipitalis lateralis','Anterior occipital sulcus':'Sulcus occipitalis anterior','Posterior transverse collateral sulcus':'Sulcus collateralis transversus posterior','Cingulate gyrus and sulcus (Middle anterior part)':'Gyrus et sulcus cinguli, pars media anterior','Cingulate gyrus and sulcus (Middle posterior part)':'Gyrus et sulcus cinguli, pars media posterior','Cingulate gyrus and sulcus (Posterior dorsal part)':'Gyrus et sulcus cinguli, pars posterior dorsalis','Frenula capsulae':'Frenula capsulae','Cruciform part of fibrous sheath of digit of hand':'Pars cruciformis vaginae fibrosae digiti manus','Subfacial prepatellar bursa':'Bursa subfascialis prepatellaris','Trochanteric bursa of gluteus medius muscle':'Bursa trochanterica musculi glutei medii','Tendon sheath of extensor digiti minimi manus':'Vagina tendinis musculi extensoris digiti minimi','Tendon sheath of extensors carpi radialis':'Vagina tendinum musculorum extensorum carpi radialium','Tendon sheath of abductor pollicis longus and extensor pollicis brevis':'Vagina tendinum musculorum abductoris longi et extensoris brevis pollicis','Urinary bladder (female)':'Vesica urinaria','Sigmoid colon':'Colon sigmoideum','Mammary gland':'Glandula mammaria','Suspensory ligaments of breast':'Ligamenta suspensoria mammaria','Major alar cartilage':'Cartilago alaris major','Calcaneal tendon':'Tendo calcaneus','Pudendal nerve':'Nervus pudendus','Deltoid ligament':'Ligamentum deltoideum','Hypogastric region':'Regio hypogastrica','Posterior vein of left ventricle':'Vena posterior ventriculi sinistri','Common palmar digital branches of ulnar nerve':'Nervi digitales palmares communes nervi ulnaris','Common palmar digital branches of median nerve':'Nervi digitales palmares communes nervi mediani','Anterior semicircular canal':'Canalis semicircularis anterior','Posterior semicircular canal':'Canalis semicircularis posterior','Lateral semicircular canal':'Canalis semicircularis lateralis','Middle cerebral artery (M1-segment)':'Arteria cerebri media (M1)','Middle cerebral artery (M3-segment)':'Arteria cerebri media (M3)','Middle cerebral artery (M3 segment)':'Arteria cerebri media (M3)'}
DE.update({'Mammary gland':'Brustdrüse','Suspensory ligaments of breast':'Haltebänder der Brust'})
ON=['prima','secunda','tertia','quarta','quinta','sexta','septima','octava','nona','decima','undecima','duodecima'];EO='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split()
DF=['Daumen','Zeigefinger','Mittelfinger','Ringfinger','Kleinfinger'];DZ=['Großzehe','2. Zehe','3. Zehe','4. Zehe','Kleinzehe'];PH={'Proximal':('proximalis','Grundglied'),'Middle':('media','Mittelglied'),'Distal':('distalis','Endglied')}
def fam(n):
    """(latin, clinical, german, english) for numbered families"""
    l=n.lower()
    m=re.fullmatch(r'(\w+) rib',l)
    if m and m[1] in EO:i=EO.index(m[1]);return f'Costa {ON[i]} ({["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII"][i]})',f'Costa {i+1}',f'{i+1}. Rippe',n
    m=re.fullmatch(r'costal cartilage of (\w+) rib',l)
    if m:i=EO.index(m[1]);return f'Cartilago costalis {ON[i]}',f'Cartilago costalis {i+1}',f'{i+1}. Rippenknorpel',n
    m=re.fullmatch(r'vertebra ([ctl])(\d+)',l)
    if m:a=m[1].upper();i=int(m[2]);w=dict(C='cervicalis',T='thoracica',L='lumbalis')[a];g=dict(C='Halswirbel',T='Brustwirbel',L='Lendenwirbel')[a];return f'Vertebra {w} {ON[i-1]} ({a}{i})',f'{a if a!="T" else "Th"}{i}',f'{i}. {g} ({a if a!="T" else "Th"}{i})',f'Vertebra {a}{i}'
    m=re.fullmatch(r'intervertebral disc (\w\d+)-(\w\d+)',l)
    if m:q=f'{m[1].upper()}–{m[2].upper()}';h=q.replace('T','Th');return f'Discus intervertebralis {q}',f'Discus {h}',f'Bandscheibe {h}',f'Intervertebral disc {q}'
    m=re.fullmatch(r'nucleus pulposus (\w\d+)-(\w\d+)',l)
    if m:q=f'{m[1].upper()}–{m[2].upper()}';h=q.replace('T','Th');return f'Nucleus pulposus {q}',f'Nucleus pulposus {h}',f'Gallertkern der Bandscheibe {h}',f'Nucleus pulposus {q}'
    m=re.fullmatch(r'(proximal|middle|distal) phalanx of (\w+) finger of (hand|foot)',l)
    if m:p=PH[m[1].title()];i=EO.index(m[2]);H=m[3]=='hand';return f'Phalanx {p[0]} digiti {["primi","secundi","tertii","quarti","quinti"][i]} {"manus" if H else "pedis"}',f'Phalanx {p[0]} {"digiti" if H else "hallucis" if i==0 else "digiti"} {i+1 if H or i else ""} {"manus" if H else "pedis"}'.replace('  ',' '),f'{p[1]} {(DF if H else DZ)[i]}',f'{m[1].title()} phalanx of {(["thumb","index finger","middle finger","ring finger","little finger"] if H else ["great toe","second toe","third toe","fourth toe","little toe"])[i]}'
    m=re.fullmatch(r'(\w+) (metacarpal|metatarsal) bone',l)
    if m:i=EO.index(m[1]);c=m[2]=='metacarpal';return f'Os {"metacarpi" if c else "metatarsi"} {["primum","secundum","tertium","quartum","quintum"][i]}',f'Os {"metacarpale" if c else "metatarsale"} {i+1}',f'{i+1}. Mittel{"hand" if c else "fuß"}knochen',n
AB=[('Musculus ','M. '),('Musculi ','Mm. '),('Nervus ','N. '),('Nervi ','Nn. '),('Arteria ','A. '),('Arteriae ','Aa. '),('Vena ','V. '),('Venae ','Vv. '),('Ligamentum ','Lig. '),('Ligamenta ','Ligg. '),('Ramus ','R. '),('Rami ','Rr. '),('Articulatio ','Art. '),('Processus ','Proc. '),('Nodi lymphoidei ','Nll. '),('Nodus lymphoideus ','Nl. '),('Glandula ','Gl. '),('Ganglion ','Ggl. '),('Tuberculum ','Tub. '),('Tuberositas ','Tuber. ')]
def clin(la,en):
    c=la
    for a,b in AB:
        if c.startswith(a):c=b+c[len(a):]
    c=re.sub(r'\bmusculi\b','m.',c);c=re.sub(r'\bnervi\b','n.',c);c=re.sub(r'\barteriae\b','a.',c);c=re.sub(r'\bvenae\b(?! cavae| portae)','v.',c);return c
CLX={'Calcaneal tendon':'Achillessehne (Tendo calcaneus)','Iliotibial tract':'Tractus iliotibialis','Fibular collateral ligament':'Lig. collaterale fibulare (LCL)','Superficial part of tibial collateral ligament':'Lig. collaterale tibiale (MCL), oberflächlich','Anterior cruciate ligament':'Lig. cruciatum anterius (VKB)','Posterior cruciate ligament':'Lig. cruciatum posterius (HKB)','Anterior talofibular ligament':'Lig. talofibulare anterius (LFTA)','Calcaneofibular ligament':'Lig. calcaneofibulare (LFC)','Posterior talofibular ligament':'Lig. talofibulare posterius (LFTP)','Atlas (C1)':'Atlas (C1)','Axis (C2)':'Axis (C2)','Epicranial aponeurosis':'Galea aponeurotica','Trapezium bone':'Os trapezium (Multangulum majus)','Common fibular nerve':'N. fibularis (peroneus) communis','Scaphoid bone':'Os scaphoideum','Pubic symphysis':'Symphysis pubica'}
MUSC=re.compile(r'^(.*?)( muscle)?$')
def fixcase(s):
    w=s.split(' ');return ' '.join([w[0]]+[x if re.match(r'^[IVX(CM]|S[IVX]|\(',x) else x[0].lower()+x[1:] if x and x[0].isupper() and not re.match(r'^[A-Z]\d',x) else x for x in w[1:]]) if s else s
log=[]
def names(raw,muscle=False):
    n=RN.get(raw,raw);f=fam(n)
    if f:return dict(la=f[0],cl=f[1],de=f[2],en=f[3],ta=None,dl=0)
    t=ta(n);la=LA.get(n);tid=t[0] if t else None
    if not la:
        la=fixcase(t[1]) if t else None
        if la:
            if muscle:
                e=re.sub(r' muscle$','',n);ew=sorted(re.findall('[a-z]+',e.lower()));lw=sorted(w for w in re.findall('[a-z]+',la.lower()) if w not in('musculus',))
                if ew==lw and not re.search('part|head|belly',e):la='Musculus '+e[0].lower()+e[1:]
            if re.match('(Left|Right) ',n) and not re.search('dext|sinis',la):
                g={'A':'a','V':'a'}.get(la[0],'er');la+=' '+('dextra' if n[0]=='R' else 'sinistra') if g=='a' else ' '+('dexter' if n[0]=='R' else 'sinister')
            m=re.search(r'of (left|right) lung',n)
            if m and not re.search('pulmon|dext|sinis',la):la+=f' ({"links" if 0 else "sin." if m[1]=="left" else "dext."})'
            m=re.search(r'\((B?[IVX]+(\+B?[IVX]+)?|S[IVX]+(\+S[IVX]+)?|C\d)\)$',n)
            if m and m[1] not in la:la+=f' ({m[1]})'
    if not la:la=n;log.append(n)
    en=re.sub(r' \(female\)$','',n)
    return dict(la=la,cl=CLX.get(n) or clin(la,n),de=DE.get(n) or DE.get(re.sub(r's$','',n)),en=en,ta=tid,dl=0)
def tidy(la,en,muscle):
    if la.startswith('(') and la.endswith(')'):la=la[1:-1]
    for a,b in (('latérales','laterales'),('fontale ','frontalis '),('prepericadiaci','prepericardiaci'),('frontopolar','frontopolaris'),('thyreo','thyro'),('pedis pedis','pedis'),('articularis articularis','articulationis'),(' sup. ',' superior '),(' inf. ',' inferior '),(' lat. ',' lateralis '),(' med. ',' medialis '),(' ant. ',' anterior '),(' post. ',' posterior '),(' segm. ',' segmentalis '),(' dors. ',' dorsales '),(' ventr. ',' ventrales '),('iugul','jugul')):la=la.replace(a,b)
    la=re.sub(r'\((bv?i*x?)\)','',la);la=re.sub(r'\s+',' ',la).strip()
    la=re.sub(r'(radialis|ulnaris) carpi',r'carpi \1',la);la=re.sub(r'(superficialis|profundus|profundi|brevis|longus|longi) (digitorum|pollicis|hallucis)\b',r'\2 \1',la)
    la=re.sub(r'^(Musculus )(inferior|superior) (\w+)$',r'\1\3 \2',la)
    if re.match('Dens ',la):la=la.replace('inferioris','inferior').replace('superioris','superior')
    if la.startswith('Carotis'):la='Arteria c'+la[1:]
    if re.match(r'Musculus (fascia|tendo|vagina|septum|linea|aponeurosis|diaphragma)',la):la=la[9:];la=la[0].upper()+la[1:]
    if muscle and re.match(r'(Abductor|Adductor|Flexor|Extensor|Opponens|Levator|Depressor|Sphincter|Tensor|Pronator|Supinator|Rotator|Psoas|Obturator|Orbicularis|Corrugator) ',la) and 'sheath' not in en:la='Musculus '+la[0].lower()+la[1:]
    return la
CLX.update({'Calcaneal tendon':'Tendo calcaneus (Achillis)','Fibular collateral ligament':'Lig. collaterale fibulare (LCL)','Superficial part of tibial collateral ligament':'Lig. collaterale tibiale (MCL), pars superficialis','Deep part of tibial collateral ligament':'Lig. collaterale tibiale (MCL), pars profunda','Anterior cruciate ligament':'Lig. cruciatum anterius (ACL)','Posterior cruciate ligament':'Lig. cruciatum posterius (PCL)','Anterior talofibular ligament':'Lig. talofibulare anterius (ATFL)','Calcaneofibular ligament':'Lig. calcaneofibulare (CFL)','Posterior talofibular ligament':'Lig. talofibulare posterius (PTFL)','Flexor retinaculum of wrist':'Retinaculum mm. flexorum manus','Extensor retinaculum of wrist':'Retinaculum mm. extensorum manus','Flexor retinaculum of ankle':'Retinaculum mm. flexorum pedis','Superior extensor retinaculum of ankle':'Retinaculum mm. extensorum superius pedis','Inferior extensor retinaculum of ankle':'Retinaculum mm. extensorum inferius pedis','Interosseous membrane of leg':'Membrana interossea cruris (Syndesmose)','Gallbladder':'Vesica fellea (biliaris)','Plantar aponeurosis':'Aponeurosis plantaris','Trapezius':'M. trapezius'})
_n=names
def names(raw,muscle=False):
    d=_n(raw,muscle);n=RN.get(raw,raw)
    if not fam(n):
        d['la']=tidy(d['la'],n,muscle);c=CLX.get(n) or clin(d['la'],n);c=re.sub(r'^Nodi ','Nll. ',c);d['cl']=re.sub(r'^Nodus ','Nl. ',c)
    return d
from fixes import fix
_n2=names
def names(raw,muscle=False):
    return fix(_n2(raw,muscle),clin)
