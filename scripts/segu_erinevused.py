"""Segu-GT: sõnatasandi erinevused toorväljundi (mudel) ja GT (editsioon) vahel — need on kohad,
kus GT usaldab editsiooni mudeli asemel. Konventsioonid (ÿ/y, I/J, makron, ſ, suurtäht, kirjavahemärk) välja.
Ainult mõõtmiseks (22.11: Kantiana 6816 sõna / 388 lk). Erinevuste lahendamiseks Geminit EI kasuta (loobutud).
    cd data && python3 ../scripts/segu_erinevused.py"""
import csv, json, re, sys, difflib, unicodedata
from collections import Counter
csv.field_size_limit(10**9)
def f(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", w).translate(str.maketrans("ÿyj", "iii"))
for segf, gtf, pref in (("aa_kant/segmendid.json", "aa_kant/gt/metadata.csv", "kantiana_65fgpj-"),
                        ("parrot/segmendid.json", "parrot/gt/metadata.csv", "parrot_szbnsm-"),
                        ("morgenstern/segmendid.json", "morgenstern/gt/metadata.csv", "klinger_")):
    seg = json.load(open(segf)); n = lehti = read = 0; per = []
    for r in csv.DictReader(open(gtf)):
        nimi = r["failinimi"].split("/")[-1]; k = nimi[len(pref):-4]
        d = seg.get(k) or seg.get(str(int(k)) if k.isdigit() else k)
        T = [x[0] for x in d["read"]]; G = r["transkriptsioon"].split("\n"); m = 0
        for t, g in zip(T, G):
            a = [f(w) for w in re.sub(r"<[^>]+>", " ", t).split() if f(w)]
            b = [f(w) for w in re.sub(r"<[^>]+>", " ", g).split() if f(w)]
            e = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal")
            m += e; read += e > 0
        n += m; lehti += 1; per.append(m)
    per.sort()
    print(f"{gtf}: lehti {lehti}, erinevaid sõnu {n} (keskm {n/lehti:.1f}/lk, mediaan {per[len(per)//2]}), erinevusega ridu {read}")
