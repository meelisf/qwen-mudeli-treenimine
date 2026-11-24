#!/usr/bin/env python3
"""ra_et kärbetes transkribeerimata read (keset kärbet ilma TextLine'ita read, mis GT-st puuduvad).

Näited (kasutaja 24.11): EAA.923.1.7918 lk 5 „Man ollid: / Pääkohtomees: Jaan Sire / Kohtmees: …",
EAA.923.1.2658 lk 4 „Pro vera copia Gemeindeschreiber …". Pikkuse suhe tabab neid ainult osaliselt (1,09 / 1,18).

Välja: ≥ 2 võõrast mudelirida VÕI 1 võõras + tühik; 1 võõras ilma tühikuta → puudu_ulevaatus.tsv. Tunnused:
  tühik — ra_et_gt.py suurim_tyhik (karped.tsv märkus „tühik X"): GT põhiridade vahel ≥ --tyhik rea kõrgust;
  võõras rida — mudeli rida (≥ 6 tähte), mille parim tähemärgisarnasus (difflib ratio) GT ühe rea või kahe
          järjestikuse rea liitega < --lavi 0,45 (halvasti loetud päris rida ~0,6+, saksa/vene/vormi rida mitte;
          pikima ühise lõigu reegel lõikus „th"/„ts" vahetusel ja märkis päris ridu).
Ainult ridade arv ei sobi: mudel jagab tabelilahtreid ridadeks (EAA.3525.1.5 lk 28: +12, GT täielik).

  python3 scripts/ra_et_puudu.py <kaust> <ocr-kaust> [--tyhik 1.5]  → <kaust>/puudu.tsv, puudu_jata.tsv (ra_et_gt.py --jata), puudu_ulevaatus.tsv
"""
import csv, difflib, re, sys
from pathlib import Path

v, ok = Path(sys.argv[1]), Path(sys.argv[2])
LAVI = float(sys.argv[sys.argv.index("--lavi") + 1]) if "--lavi" in sys.argv else 0.45
TYH = float(sys.argv[sys.argv.index("--tyhik") + 1]) if "--tyhik" in sys.argv else 1.5


def norm(l):
    l = re.sub(r"<[^>]+>", " ", l).lower().replace("ſ", "s").replace("¬", "")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", l)).strip()


tyhik = {}
for r in csv.DictReader(open(v / "karped.tsv", encoding="utf-8"), delimiter="\t"):
    m = re.search(r"tühik ([\d.]+)", r["märkus"])
    tyhik[r["kärbe"]] = float(m.group(1)) if m else 0.0
tul = []
for r in csv.DictReader(open(v / "metadata.csv", encoding="utf-8")):
    k = Path(r["failinimi"]).name
    f = ok / (Path(k).stem + ".txt")
    if not f.exists():
        continue
    G = [x for x in (norm(l) for l in r["transkriptsioon"].split("\n")) if x]
    kand = G + [a + " " + b for a, b in zip(G, G[1:])]
    vooras = []
    for l in f.read_text(encoding="utf-8").split("\n"):
        m = norm(l)
        if sum(c.isalpha() for c in m) < 6:
            continue
        sm = difflib.SequenceMatcher(None, m, "", autojunk=False); parim = 0.0
        for x in kand:
            sm.set_seq2(x)
            if sm.real_quick_ratio() > parim and sm.quick_ratio() > parim:
                parim = max(parim, sm.ratio())
        if parim < LAVI:
            vooras.append(f"{parim:.2f} {m[:60]}")
    if vooras:
        tul.append((k, tyhik.get(k, 0.0), len(vooras), " ‖ ".join(vooras)))
tul.sort(key=lambda x: (-(x[1] >= TYH), -x[2]))
with open(v / "puudu.tsv", "w", encoding="utf-8") as fo:
    fo.write("kärbe\ttühik\tvõõraid\tread\n")
    for t in tul:
        fo.write(f"{t[0]}\t{t[1]:.1f}\t{t[2]}\t{t[3]}\n")
# välja: ≥ 2 võõrast rida VÕI 1 + tühik (kasutaja 24.11: parem jätta hea kärbe välja kui halb GT sisse —
# EAA.926.1.2304 lk 4 „Pääkohtumees / Jaan Luin / …" ilma tühikuta); 1 võõras ilma tühikuta → ülevaatus
jata = [t for t in tul if t[2] >= 2 or t[1] >= TYH]
with open(v / "puudu_ulevaatus.tsv", "w", encoding="utf-8") as fo:
    fo.write("kärbe\tread\n")
    for t in tul:
        if t not in jata:
            fo.write(f"{t[0]}\t{t[3]}\n")
with open(v / "puudu_jata.tsv", "w", encoding="utf-8") as fo:
    fo.write("kärbe\tpõhjus\n")
    for t in jata:
        fo.write(f"{t[0]}\ttranskribeerimata read (tühik {t[1]:.1f}, võõraid mudeliridu {t[2]})\n")
print(f"võõra mudelireaga {len(tul)} kärbet → jätta {len(jata)} (≥ 2 võõrast või tühik ≥ {TYH}), "
      f"ülevaatus {len(tul) - len(jata)} ({v / 'puudu_jata.tsv'})")
