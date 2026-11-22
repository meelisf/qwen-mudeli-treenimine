#!/usr/bin/env python3
"""Kurrendi treeningmaterjali STRUKTUURIKONTROLL (22.11): GT vs mudeli lugem (gt_kontroll väljundid).

Sisulised vead, mitte ortograafia (ß/ss, lühendid = stiil, kasutaja 22.11). Joondus sõnade kaupa üle
kogu lehe (mitte rea indeksi järgi). Leiud lehe kohta:
  topelt   — GT rea viimane sõna = järgmise rea esimene, mudelil üks kord (t9zd42-058 tüüp)
  gt_puudu — mudelil terve rida (≥5 sõna), mida GT-s pole (mudeli tsükkel välja)
  gt_lisa  — GT-s terve rida (≥5 sõna), mida mudel ei lugenud (võib olla ka mudeli väljajätt!)
  nihe     — ridade arv klapib (±10 %), aga GT reapiir langeb mudeli rea sisse (sõna valel pool)
Mudel on lehti treeningul näinud → alahindab; allikate VÕRDLUS on informatiivsem kui üksikleht.

  python3 scripts/struktuur_kontroll.py [--v data/kurrent_v6] [--valjundid data/kurrent/gt_kontroll/kurrent-20261002-Q8_0/valjundid]
  → data/kurrent_v6/struktuur/{lehed.tsv, kokkuvote.md}
"""
import csv, difflib, os, re, sys, unicodedata
from collections import Counter, defaultdict
csv.field_size_limit(10**9)

V = sys.argv[sys.argv.index("--v") + 1] if "--v" in sys.argv else "data/kurrent_v6"
VAL = sys.argv[sys.argv.index("--valjundid") + 1] if "--valjundid" in sys.argv else "data/kurrent/gt_kontroll/kurrent-20261002-Q8_0/valjundid"


def fold(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", w.replace("ſ", "s").replace("ß", "ss"))


MREAD = {}


def read(t, mlipp=None):
    """→ [[sõna, ...] rea kohta], ainult sisuga read; märgendid maha, sisu jääb. mlipp: list, kuhu <m>-rea tunnus."""
    out = []
    for l in t.split("\n"):
        m = "<m>" in l
        l = re.sub(r"<[^>]+>", " ", l)
        w = [fold(x) for x in l.split()]
        w = [x for x in w if x]
        if w:
            out.append(w)
            if mlipp is not None:
                mlipp.append(m)
    return out


def leidub(seg, tekst):
    """Kas seg (≥60 % pikkusest) leidub tekstis järjest — siis on rida mujal (järjekord), mitte puudu."""
    if not seg:
        return False
    return difflib.SequenceMatcher(None, seg, tekst, autojunk=False).find_longest_match(0, len(seg), 0, len(tekst)).size >= 0.6 * len(seg)


def kontroll(gt, mu):
    gm = []
    G, M = read(gt, gm), read(mu)
    gtekst = " ".join(w for l in G for w in l); mtekst = " ".join(w for l in M for w in l)
    if not G or not M:
        return None
    gw = [(w, i) for i, l in enumerate(G) for w in l]
    mw = [(w, i) for i, l in enumerate(M) for w in l]
    sm = difflib.SequenceMatcher(None, [w for w, _ in gw], [w for w, _ in mw], autojunk=False)
    vaste = {}
    leiud = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                vaste[i1 + k] = j1 + k
        # terve rida ühel pool puudu
        if op in ("insert", "replace") and j2 - j1 >= 5:
            ml = Counter(mw[j][1] for j in range(j1, j2))
            for li, n in ml.items():
                if n >= 5 and n >= 0.8 * len(M[li]):
                    seg = " ".join(w for w, _ in mw[j1:j2])
                    naaber = " ".join(w for w, _ in mw[max(0, j1 - 40):j1] + mw[j2:j2 + 40])
                    rida = " ".join(M[li])
                    if difflib.SequenceMatcher(None, seg, naaber).find_longest_match(0, len(seg), 0, len(naaber)).size >= 0.6 * len(seg):
                        continue                                    # mudeli tsükkel/kordus
                    leiud.append(("järjekord" if leidub(rida, gtekst) else "gt_puudu", f"M{li + 1}: {rida[:60]}"))
        if op in ("delete", "replace") and i2 - i1 >= 5:
            gl = Counter(gw[i][1] for i in range(i1, i2))
            for li, n in gl.items():
                if n >= 5 and n >= 0.8 * len(G[li]):
                    rida = " ".join(G[li])
                    liik = "järjekord" if leidub(rida, mtekst) else ("gt_lisa_m" if gm[li] else "gt_lisa")
                    leiud.append((liik, f"G{li + 1}: {rida[:60]}"))
    # topelt reapiiril
    pos = 0
    algus = []
    for l in G:
        algus.append(pos); pos += len(l)
    for i in range(len(G) - 1):
        a, b = G[i][-1], G[i + 1][0]
        if gm[i] or gm[i + 1]:
            continue                                   # veeris kordab sageli teksti nime (Svea „Lars | <m>Lars Carplan")
        if a == b and len(a) > 2:
            ia, ib = algus[i] + len(G[i]) - 1, algus[i + 1]
            if ia in vaste and ib not in vaste:
                leiud.append(("topelt", f"G{i + 1}/{i + 2}: …{' '.join(G[i][-3:])} | {' '.join(G[i + 1][:3])}…"))
    # nihe: ridade arv klapib, GT piiri mõlemad servasõnad samal mudeli real
    if abs(len(G) - len(M)) <= max(1, 0.1 * len(G)):
        for i in range(len(G) - 1):
            ia, ib = algus[i] + len(G[i]) - 1, algus[i + 1]
            if ia in vaste and ib in vaste and mw[vaste[ia]][1] == mw[vaste[ib]][1]:
                leiud.append(("nihe", f"G{i + 1}/{i + 2}: …{' '.join(G[i][-2:])} | {' '.join(G[i + 1][:2])}…"))
    return leiud, len(G), len(M)


def halb_valjund(VAL):
    """Tsükkel või kärbitud (finish_reason length) mudeli väljund → leht kontrollist välja."""
    import json
    sys.path.insert(0, "scripts")
    from loop_detect import is_looped
    halvad = set()
    meta = os.path.join(os.path.dirname(VAL), "meta.jsonl")
    if os.path.exists(meta):
        for l in open(meta):
            try:
                m = json.loads(l)
            except Exception:
                continue
            if (m.get("finish") or m.get("finish_reason")) not in (None, "stop"):
                halvad.add(str(m.get("tyvi") or m.get("stem") or m.get("failinimi") or ""))
    return halvad, is_looped


def main():
    out = os.path.join(V, "struktuur"); os.makedirs(out, exist_ok=True)
    halvad, is_looped = halb_valjund(VAL)
    vahele = Counter()
    per = defaultdict(Counter); lk = Counter(); ridu = []
    for r in csv.DictReader(open(os.path.join(V, "metadata.csv"), encoding="utf-8")):
        tyvi = os.path.basename(r["failinimi"])[:-4]
        f = os.path.join(VAL, tyvi + ".txt")
        if not os.path.exists(f):
            continue
        mu = open(f, encoding="utf-8").read()
        if tyvi in halvad or is_looped(mu):
            vahele[r.get("allikas", "?")] += 1
            continue
        k = kontroll(r["transkriptsioon"], mu)
        if k is None:
            continue
        leiud, ng, nm = k
        a = r.get("allikas", "?"); lk[a] += 1
        liigid = Counter(x for x, _ in leiud)
        for x in liigid:
            per[a][x] += 1
        if leiud:
            ridu.append((a, r["failinimi"], ng, nm, dict(liigid), " ‖ ".join(f"{x}: {d}" for x, d in leiud[:4])))
    with open(os.path.join(out, "lehed.tsv"), "w", encoding="utf-8") as f:
        f.write("allikas\tfailinimi\tgt_ridu\tmudeli_ridu\tliigid\tnäited\n")
        for x in ridu:
            f.write("\t".join(map(str, x)) + "\n")
    L = ["# Struktuurikontroll (v6 GT vs v4 mudeli lugem)", "", "Lehti allikas / lehti, kus leid (osakaal).", "",
         "gt_lisa_m = GT lisarida on <m> (veeris; v4 mudel jättis veerise sageli vahele). järjekord = rida on mõlemas, eri kohas.", "",
         "| allikas | lk | topelt | gt_puudu | gt_lisa | gt_lisa_m | järjekord | nihe |", "|---|---|---|---|---|---|---|---|"]
    for a in sorted(lk, key=lambda a: -lk[a]):
        L.append(f"| {a} | {lk[a]} | " + " | ".join(f"{per[a][x]} ({100 * per[a][x] / lk[a]:.0f}%)" for x in ("topelt", "gt_puudu", "gt_lisa", "gt_lisa_m", "järjekord", "nihe")) + " |")
    L += ["", f"Vahele (mudeli tsükkel/kärbitud): {sum(vahele.values())} lk — {dict(vahele.most_common(6))}",
          "", "**gt_lisa / gt_lisa_m on enamasti MUDELI väljajätt** (v4 jättis lehe alguse/veerise vahele, blv3_1193882_0234) —",
          "GT vea signaal on gt_puudu, topelt, nihe."]
    open(os.path.join(out, "kokkuvote.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
