import json,glob,math,collections,sys
sys.path.insert(0,'/home/claude/rif')
from an import italy  # reuse point-in-Italy
RUNS=json.load(open('runs_it.json'));LIFTS=json.load(open('lifts_it.json'));PART=json.load(open('/home/claude/tools/part.json'))
UMB={'Dolomiti Superski','Val di Fassa'}
FOOD={'restaurant','alpine_hut','cafe','bar','Apres_Ski,_Caffe','wilderness_hut','fast_food'}
ABROAD_OK={'via-lattea-sestriere-sauze-doulx-san-sicario-claviere-monginevro'}
def mxy(lat,lon,lat0):return (lon*111320*math.cos(math.radians(lat0)),lat*110540)
def dseg(p,a,b):
    ax,ay=a;bx,by=b;px,py=p;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L));return math.hypot(px-ax-t*dx,py-ay-t*dy)
def dline(p,pts):return min((dseg(p,pts[i],pts[i+1]) for i in range(len(pts)-1)),default=math.hypot(p[0]-pts[0][0],p[1]-pts[0][1]) if pts else 1e9)
MADD=json.load(open('/home/claude/scipertutti/loc/mapadd.json'));OFIX=json.load(open('/home/claude/scipertutti/loc/osmfix.json'))
def run(OWNED):
  RES={}
  for f in sorted(glob.glob('/home/claude/scipertutti/assets/osm/*.json')):
    D=json.load(open(f))
    for slug,c in D.items():
        if not isinstance(c,dict) or 'P' not in c:continue
        if slug in OFIX:c=OFIX[slug]
        c=dict(c,P=[p+['osm'] for p in c['P']]+[p+['add'] for p in MADD.get(slug,[])])
        lat0=(c['b'][0]+c['b'][2])/2
        Ls=[(l,[mxy(a,b,lat0) for a,b in l[2]],set(x[0] for x in LIFTS.get('way/'+str(l[5]),[]) if x[1] not in UMB)) for l in c['L']]
        names={}
        for l in c['L']:
            for a in LIFTS.get('way/'+str(l[5]),[]):names[a[0]]=a[1]
        anchors=[mxy(*p['ll'],lat0) for p in PART.get(slug,[])]
        own=set()
        for l,pts,sa in Ls:
            if any(dline(a,pts)<250 for a in anchors):own|=sa
        if not own:  # nessuna partenza riconosciuta: area più presente
            cc=collections.Counter(x for _,_,sa in Ls for x in sa)
            if cc:own={cc.most_common(1)[0][0]}
        lab_l=[(pts,(sa&own) or (None if (sa-own)&(OWNED-own) else 'unk')) for l,pts,sa in Ls]
        # piste: etichetta dagli impianti vicini agli estremi
        Ts=[]
        for t in c['T']:
            pts=[mxy(a,b,lat0) for a,b in t[2]]
            if len(pts)<1:continue
            near=[lab for lp,lab in lab_l if lab and lab!='unk' and min(dline(pts[0],lp),dline(pts[-1],lp))<300]
            far=[1 for lp,lab in lab_l if lab is None and min(dline(pts[0],lp),dline(pts[-1],lp))<300]
            Ts.append((pts,'own' if near else ('other' if far else 'unk')))
        feats=[(pts,'own' if (lab and lab!='unk') else ('other' if lab is None else 'unk')) for pts,lab in lab_l]+Ts
        keep=[];drop=[]
        for p in c['P']:
            if p[1] not in FOOD:keep.append(p);continue
            q=mxy(p[2],p[3],lat0)
            best=min(((dline(q,pts),k) for pts,k in feats),default=(1e9,'none'))
            why=None
            if best[0]>600:why='lontano dalle piste (%dm)'%best[0]
            elif best[1]=='other':why='altro comprensorio'
            elif slug not in ABROAD_OK and not italy(p[2],p[3]):why='estero'
            (drop if why else keep).append((p,why) if why else p)
        oth=collections.Counter(names.get(x,x) for _,_,sa in Ls for x in sa if x not in own)
        RES[slug]=dict(dropkeys=[[p[0],p[2],p[3],p[-1]] for p,_ in drop],ownid=list(own),oth=dict(oth),own=[names.get(x,x) for x in own],n=sum(1 for p in c['P'] if p[1] in FOOD),src='fix' if slug in OFIX else 'osm',drop=[(p[0],why) for p,why in drop])
  return RES
R1=run(set())
OWNED=set(x for r in R1.values() for x in r['ownid'])
RES=run(OWNED)
json.dump(RES,open('res.json','w'),ensure_ascii=False)
tot=sum(r['n'] for r in RES.values());dr=sum(len(r['drop']) for r in RES.values())
print('rifugi',tot,'tolti',dr)
c=collections.Counter(w.split(' (')[0] for r in RES.values() for _,w in r['drop']);print(c)
for s in sys.argv[1:]:print(s,RES[s]['own'],RES[s]['n'],'tolti',len(RES[s]['drop']),RES[s]['drop'][:60])
