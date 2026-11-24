#!/usr/bin/env python3
"""ra_et GT kahtlased sõnad: GT-s haruldane sõna, mille asemel mudel loeb korpuses sagedat sõna ühe tähe
kaugusel („jelle" → „selle", ERA.31.4.1670 lk 120, kasutaja 24.11 — HTR-abil tehtud GT, üle vaatamata).

Sagedus = sõnavormi esinemised kogu ra_et GT-s (väiketähed). Kandidaat: sõnajoonduse asendus 1↔1, mudeli vorm
≥ --sage korda JA ≥ 30 × GT vormi sagedus (korduv viga „jelle" ×4), Levenshtein 1, ≥ 3 tähte.
24.11 v7: 364 kandidaati / 290 kärbet, ~40 % päris vigu (~0,07 % sõnadest), ülejäänu vana kirjaviis („sele",
„kaa", „olnd") — kasutaja otsus: jäävad sisse, nimekiri teadmiseks.
  python3 scripts/ra_et_sonavead.py <kaust> <ocr-kaust>  → <kaust>/sonavead.tsv (kärbe, rida, GT → mudel)
"""
import collections, csv, difflib, re, sys
from pathlib import Path

v, ok = Path(sys.argv[1]), Path(sys.argv[2])
SAGE = int(sys.argv[sys.argv.index("--sage") + 1]) if "--sage" in sys.argv else 20
sona = lambda t: re.findall(r"[^\W\d_]+", re.sub(r"<[^>]+>", " ", t).replace("¬", ""))


def lev1(a, b):
    if abs(len(a) - len(b)) > 1:
        return False
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal") == 1


meta = [(Path(r["failinimi"]).name, r["transkriptsioon"]) for r in csv.DictReader(open(v / "metadata.csv", encoding="utf-8"))]
sag = collections.Counter(w.lower() for _, t in meta for w in sona(t))
tul = []
for k, t in meta:
    f = ok / (Path(k).stem + ".txt")
    if not f.exists():
        continue
    G, M = sona(t), sona(f.read_text(encoding="utf-8"))
    gl, ml = [w.lower() for w in G], [w.lower() for w in M]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, gl, ml, autojunk=False).get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1:
            for a, b in zip(range(i1, i2), range(j1, j2)):
                g, m = gl[a], ml[b]
                if len(g) >= 3 and sag[m] >= SAGE and sag[m] >= 30 * sag[g] and lev1(g, m):   # suhe: korduv viga (jelle ×4)
                    tul.append((k, G[a], M[b], sag[g], sag[m]))
with open(v / "sonavead.tsv", "w", encoding="utf-8") as fo:
    fo.write("kärbe\tgt\tmudel\tgt_sagedus\tmudeli_sagedus\n")
    for x in tul:
        fo.write("\t".join(map(str, x)) + "\n")
paarid = collections.Counter((x[1].lower(), x[2].lower()) for x in tul)
print(f"kandidaate {len(tul)} ({len({x[0] for x in tul})} kärbes) → {v / 'sonavead.tsv'}")
for (g, m), n in paarid.most_common(40):
    print(f"  {g} → {m}  ×{n}")
