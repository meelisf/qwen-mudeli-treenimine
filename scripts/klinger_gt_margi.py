"""Klingeri treening-GT (VUTT Valmis) kahtlased kohad: GT ≠ algne OCR, GT kuju Riegeris, ümbrus klapib.
Sisend: data/klinger_gt_kontroll/klinger_vutt.json (VUTT eksport). Väljund: /tmp/klinger_margitud.json {leht: {tekst_ann, ann:[...], kohad:[...]}}."""
import json,re,difflib,csv,collections,sys
V=json.load(open("data/klinger_gt_kontroll/klinger_vutt.json",encoding="utf-8"))
kiri={r["leht"]:r["kiri"] for r in csv.DictReader(open("data/rieger/klapitus/klinger_gt_vutt/lehed.tsv",encoding="utf-8"),delimiter="\t")}
for r in csv.DictReader(open("data/parrot/gt/lehed.tsv",encoding="utf-8"),delimiter="\t"):
    kiri[f"szbnsm-{int(r['leht']):03d}"]=r["osa"]
K={}
for f in ["data/rieger/klapitus/rieger_kirjad.json","data/parrot/parrot_kirjad.json"]:
    for k in json.load(open(f,encoding="utf-8")): K[k["nr"]]=k
def norm(w): return w.replace("ſ","s").lower()
TAG=re.compile(r"</?[a-zA-Z]+\d*/?>")
SONA=re.compile(r"[^\W\d_]+",re.U)
def riegeri_sonad(nr):
    k=K[nr]; t=" ".join([k.get("datum","")]+k["read"]) if isinstance(k["read"],list) else k["read"]
    t=re.sub(r"-\s+(?=[a-zäöü])","",t)          # poolitus
    tok=[norm(w) for w in SONA.findall(t)]
    return set(tok), " "+" ".join(tok)+" "
def tokenid(t):
    """Sõnad (tekst, algus, lõpp); ¬-poolitus liidetakse üheks sõnaks, ulatus = esimene pool."""
    mask=TAG.sub(lambda m:" "*len(m.group()),t)
    ms=list(SONA.finditer(mask)); out=[]; i=0
    while i<len(ms):
        m=ms[i]; w=m.group()
        while i+1<len(ms) and re.fullmatch(r"\s*[¬-]\s*\n\s*",mask[ms[i].end():ms[i+1].start()]):
            i+=1; w+=ms[i].group()
        out.append((w,m.start(),m.end())); i+=1
    return out
def sarn(a,b): return difflib.SequenceMatcher(None,a,b).ratio()
def orto(w): return re.sub(r"(.)\1",r"\1",w.replace("ß","s").replace("th","t").replace("y","i").replace("j","i").replace("c","k").replace("dt","t"))
def variant(a,b):
    """b on a vana kirjaviisi / lühendi / e-kao variant (mitte juhuslik OCR-viga)."""
    if b.startswith(a) or a.startswith(b): return True            # u/und, lühend
    if orto(a)==orto(b): return True
    return a.replace("e","")==b.replace("e","") and abs(len(a)-len(b))==1
import glob
V5={re.search(r"(szbnsm-\d{3})\.txt$",f).group(1):open(f,encoding="utf-8").read() for f in glob.glob("data/parrot/szbnsm/*.txt") if re.search(r"szbnsm-\d{3}\.txt$",f)}
# korpuse sõnavara (kurrendi v7 GT, ilma klingerita): OCR-i alternatiiv peab olema päris sõna
SV=collections.Counter()
for r in csv.DictReader(open("data/kurrent_v7/metadata.csv",encoding="utf-8",newline="")):
    if r["allikas"]!="klinger_vutt": SV.update(norm(w) for w in SONA.findall(r["transkriptsioon"]))
def sona(w): return SV[w]>=1 or len(w)<=2
KONTEKST=2; MAX=3
tulemus={}; stat=collections.Counter()
for leht,v in sorted(V.items()):
    nr=kiri.get(leht)
    if not nr or nr not in K: stat["kirjata"]+=1; continue
    Rw,Rt=riegeri_sonad(nr)
    ocr=V5.get(leht,v["ocr"]); g=tokenid(v["tekst"]); o=tokenid(ocr)
    gn=[norm(x[0]) for x in g]; on=[norm(x[0]) for x in o]
    ops=difflib.SequenceMatcher(None,gn,on,autojunk=False).get_opcodes()
    kohad=[]
    for idx,(op,i1,i2,j1,j2) in enumerate(ops):
        if op=="equal": continue
        if i2-i1>MAX or j2-j1>MAX: continue
        eel=ops[idx-1] if idx>0 else None; jar=ops[idx+1] if idx+1<len(ops) else None
        gs=gn[i1:i2]; os_=on[j1:j2]
        lahedane = op=="replace" and i2-i1==j2-j1 and all(sarn(a,b)>=0.6 or b.startswith(a) or a.startswith(b) for a,b in zip(gs,os_))
        kt = 1 if lahedane else KONTEKST
        ok_e = eel is None or (eel[0]=="equal" and eel[2]-eel[1]>=kt)
        ok_j = jar is None or (jar[0]=="equal" and jar[2]-jar[1]>=kt)
        if not (ok_e and ok_j): continue
        tugev = (eel is None or eel[2]-eel[1]>=KONTEKST) and (jar is None or jar[2]-jar[1]>=KONTEKST)
        def yks(a,b):  # üks täheasendus/-lisandus
            return len(a)>=4 and sum(1 for o in difflib.SequenceMatcher(None,a,b).get_opcodes() if o[0]!="equal")==1 and abs(len(a)-len(b))<=1
        if os_ and not all(sona(w) or (lahedane and (variant(a,w) or (tugev and yks(a,w)))) for a,w in zip(gs+[""]*len(os_),os_)):
            stat["ocr_mitte_sona"]+=1; continue
        # positsiooniline Riegeri kontroll: naaber + segment + naaber Riegeri tekstis järjestikku
        ve=gn[i1-1:i1]; vj=gn[i2:i2+1]
        def riegeris(seg): return (" "+" ".join(ve+seg+vj)+" ") in Rt
        if op in("replace","delete"):
            if not riegeris(gs): continue                      # GT kuju ei tule (siit kohast) Riegerist
            if os_ and riegeris(os_): continue
            a,b=i1,i2
        else:  # insert: OCR-is on sõnu, mida GT-s ega Riegeris pole
            if not riegeris([]) or riegeris(os_): continue
            a,b=(i1-1,i1) if i1>0 else (i1,i1+1)
        kohad.append({"liik":"variant" if lahedane else "sõna","op":op,"g":(a,b),"gt":" ".join(x[0] for x in g[i1:i2]),"ocr":" ".join(x[0] for x in o[j1:j2])})
        stat[op]+=1
    if not kohad: stat["puhas"]+=1; continue
    # annotatsioonid tekstisse (lõpust alguse poole, et positsioonid ei nihkuks)
    t=v["tekst"]; ann=list(v["ann"]); nid=max([a["id"] for a in ann],default=0)+1
    spans=[]
    for k in kohad:
        a,b=k["g"]; s,e=g[a][1],g[b-1][2]
        if "\n" in t[s:e] or "<" in t[s:e]: e=g[a][2]
        spans.append((s,e,k))
    spans.sort(key=lambda x:x[0]); puhas=[]; viim=-1
    for s,e,k in spans:
        if s<viim: continue
        puhas.append((s,e,k)); viim=e
    for n,(s,e,k) in enumerate(puhas):
        k["id"]=nid+n
    for s,e,k in reversed(puhas):
        t=t[:s]+f"<ann{k['id']}>"+t[s:e]+f"</ann{k['id']}>"+t[e:]
    for s,e,k in puhas:
        if k["op"]=="insert":
            c=f"Kontrolli pildilt: algne OCR luges siin lisaks „{k['ocr']}“ — Riegeris puudub (väljajätt?)."
        elif k["op"]=="delete":
            c=f"Kontrolli pildilt: „{k['gt']}“ on Riegeris, algses OCR-is puudub (Riegeri lisandus?)."
        elif k["liik"]=="variant":
            c=f"Lähedane kuju: GT „{k['gt']}“ = Rieger, mudel luges „{k['ocr']}“ — Riegeri normaliseerimine või mudeli viga? Kontrolli pildilt."
        else:
            c=f"Erinev sõna: GT „{k['gt']}“ = Rieger, mudel luges „{k['ocr']}“ (sageli mudeli viga). Kontrolli pildilt."
        ann.append({"id":k["id"],"comment":c,"author":"Klingeri GT kontroll","created_at":"2026-11-25T12:00:00Z"})
    tulemus[leht]={"tekst":v["tekst"],"tekst_ann":t,"ann":ann,"kohad":[k for _,_,k in puhas],"jpg":v["jpg"],"fail":v["fail"],"kiri":nr}
json.dump(tulemus,open("data/klinger_gt_kontroll/klinger_margitud.json","w"),ensure_ascii=False,indent=1)
print(collections.Counter(k["liik"] for x in tulemus.values() for k in x["kohad"]))
print(stat, "märgitud lehti",len(tulemus),"kohti",sum(len(x["kohad"]) for x in tulemus.values()))
for leht in sys.argv[1:]:
    for k in tulemus.get(leht,{}).get("kohad",[]): print(leht,k["op"],"| GT:",k["gt"],"| OCR:",k["ocr"])
