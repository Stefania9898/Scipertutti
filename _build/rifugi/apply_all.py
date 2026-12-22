import json,re,glob,collections
import numpy as np
R=json.load(open('res.json'))
DK={s:set((d[0],round(d[1],5),round(d[2],5),d[3]) for d in r['dropkeys']) for s,r in R.items()}
key=lambda p,src:(p[0],round(p[2],5),round(p[3],5),src)
s=open('index.bak.html').read();n1=0
def fix(m):
    global n1
    D=json.loads(m.group(2))
    for slug,c in D.items():
        if isinstance(c,dict) and 'P' in c and slug in DK:
            b=len(c['P']);c['P']=[p for p in c['P'] if key(p,'osm') not in DK[slug]];n1+=b-len(c['P'])
    return m.group(1)+json.dumps(D,ensure_ascii=False,separators=(',',':'))+m.group(3)
s=re.sub(r'(<script type="application/json" id="osmd-[a-z]+">)(.*?)(</script>)',fix,s,flags=re.S)
open('/home/claude/scipertutti/index.html','w').write(s)
F=json.load(open('osmfix.bak.json'));n2=0
for slug,c in F.items():
    if slug in DK:b=len(c['P']);c['P']=[p for p in c['P'] if key(p,'osm') not in DK[slug]];n2+=b-len(c['P'])
json.dump(F,open('/home/claude/scipertutti/loc/osmfix.json','w'),ensure_ascii=False,separators=(',',':'))
A=json.load(open('mapadd.bak.json'));n3=0
for slug,L in A.items():
    if slug in DK:b=len(L);A[slug]=[p for p in L if key(p,'add') not in DK[slug]];n3+=b-len(A[slug])
json.dump(A,open('/home/claude/scipertutti/loc/mapadd.json','w'),ensure_ascii=False,separators=(',',':'))
print('2D tolti: osmd',n1,'osmfix',n2,'mapadd',n3)
idx=open('index.bak.html').read();OS={}
for m in re.finditer(r'<script type="application/json" id="osmd-[a-z]+">(.*?)</script>',idx,re.S):OS.update(json.loads(m.group(1)))
F0=json.load(open('osmfix.bak.json'));A0=json.load(open('mapadd.bak.json'))
tot=0;few=[]
for f in sorted(glob.glob('/home/claude/scipertutti-3d-*/*/data.json')):
    slug=f.split('/')[-2]
    if slug not in R or not R[slug]['dropkeys']:continue
    c=F0.get(slug) or OS.get(slug);P=list(c['P'])+A0.get(slug,[])
    d=json.load(open(f));pois=d['pois'];byn=collections.defaultdict(list)
    for p in P:byn[p[0]].append(p)
    drop=set((k[0],round(k[1],5),round(k[2],5)) for k in R[slug]['dropkeys'])
    pairs=[(byn[q['n']][0],q) for q in pois if len(byn.get(q['n'],[]))==1]
    if len(pairs)>=3:
        ax=np.linalg.lstsq(np.array([[p[3],1] for p,q in pairs]),np.array([q['p'][0] for p,q in pairs]),rcond=None)[0]
        ay=np.linalg.lstsq(np.array([[p[2],1] for p,q in pairs]),np.array([q['p'][1] for p,q in pairs]),rcond=None)[0]
        keep=[]
        for q in pois:
            best=None;bd=1e9
            for p in byn.get(q['n'],[]):
                dd=abs(ax[0]*p[3]+ax[1]-q['p'][0])+abs(ay[0]*p[2]+ay[1]-q['p'][1])
                if dd<bd:bd,best=dd,p
            if best is not None and bd<150 and (best[0],round(best[2],5),round(best[3],5)) in drop:continue
            keep.append(q)
    else:
        cnt=collections.Counter(p[0] for p in P);dn=set(k[0] for k in drop if cnt[k[0]]==1);keep=[q for q in pois if q['n'] not in dn];few.append(slug)
    tot+=len(pois)-len(keep);d['pois']=keep
    json.dump(d,open(f,'w'),ensure_ascii=False,separators=(',',':'))
print('3D tolti',tot,'pochi abbinamenti',few)
