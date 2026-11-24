#!/usr/bin/env python3
"""ra_et_gt.py väljundi mudelikontroll: loeb kärped tootmise käsikirjamudeliga (8081) ja võrdleb GT-ga.

Otsib eeskätt OSALIST transkriptsiooni (kärbes on tekst, mida GT-s pole): mudeli ridu ≫ GT ridu,
pikkuse suhe mudel/GT ≫ 1. Kõrge CER üksi on eesti tekstil ootuspärane (mudel ~20–25 %).

  ~/.venvs/vutt-bench/bin/python scripts/ra_et_kontroll.py data/ra_et_test3   (edlib on ainult seal)

NB: ocr/ vahemälu võti on kärpe failinimi — rühmitusreegli muutusel ehita UUDE kausta, muidu sobitub vana lugem uue kärpega.

→ <kaust>/kontroll.tsv, jata.tsv (suhe > 1,2 → ra_et_gt.py --jata), ulevaatus.tsv (1,1–1,2 → vaata pildiga) (sorteeritud pikkuse suhte järgi) + ulevaade/kontroll.html (kahtlased ees, mudeli
lugem GT kõrval). Mudeli lugemid vahemälus <kaust>/ocr/.
"""
import csv, html, re, sys
from pathlib import Path

Q = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Q / "scripts")); sys.path.insert(0, str(Q / "data" / "aa_kant"))
import page_gt, klapi  # noqa: E402

# Suhte reegel (23.11, test 40 dok): saksa ringkiri kärbes ilma GT-ta andis 1,21 ja 1,60; puhtad kärped ≤ 1,08
JATA, VAATA = 1.2, 1.1
MARG = re.compile(r"</?(?:m|add|fw)>")
v = Path(sys.argv[1])
ok = Path(sys.argv[2]) if len(sys.argv) > 2 else v / "ocr"   # 2. argument: teise ehituse lugemite vahemälu
ok.mkdir(exist_ok=True)
read = list(csv.DictReader(open(v / "metadata.csv", encoding="utf-8")))
tul = []
for n, r in enumerate(read, 1):
    M = [l for l in page_gt.ocr(v / r["failinimi"], ok).split("\n") if l.strip()]
    G = r["transkriptsioon"].split("\n")
    # märgendid (<m> <add> <fw>) maha, sisu alles — nagu eval_kurrent.tagideta; GT kuju muutus 24.11 (<add>, <fw>)
    m_, g_ = MARG.sub("", " ".join(M)), MARG.sub("", " ".join(G))
    cer = klapi.lev(m_, g_) / max(len(g_), 1)
    suhe = len(m_) / max(len(g_), 1)
    lipp = []
    if suhe > JATA:
        lipp.append(f"JÄTA: mudel {suhe:.2f}× pikem (osaline GT)")
    elif suhe > VAATA:
        lipp.append(f"vaata üle: mudel {suhe:.2f}× pikem")
    if len(M) > len(G) * 1.3 + 2:
        lipp.append("mudelil rohkem ridu")
    if suhe < 0.75:
        lipp.append("mudel lühem (loeb vahele / GT väljaspool?)")
    tul.append((r["failinimi"], len(G), len(M), cer, suhe, "; ".join(lipp), G, M))
    print(f"{n}/{len(read)} {r['failinimi'][7:]} cer {cer:.2f} suhe {suhe:.2f} {'; '.join(lipp)}", file=sys.stderr)

tul.sort(key=lambda x: -x[4])
with open(v / "jata.tsv", "w", encoding="utf-8") as f:
    f.write("kärbe\tpõhjus\n")
    for t in tul:
        if t[4] > JATA:
            f.write(f"{Path(t[0]).name}\tmudel {t[4]:.2f}× pikem (osaline GT)\n")
with open(v / "ulevaatus.tsv", "w", encoding="utf-8") as f:
    f.write("kärbe\tsuhe\tcer\n")
    for t in tul:
        if VAATA < t[4] <= JATA:
            f.write(f"{Path(t[0]).name}\t{t[4]:.2f}\t{t[3]:.3f}\n")
with open(v / "kontroll.tsv", "w", encoding="utf-8") as f:
    f.write("kärbe\tgt_ridu\tmudeli_ridu\tcer\tpikkuse_suhe\tlipp\n")
    for t in tul:
        f.write(f"{t[0]}\t{t[1]}\t{t[2]}\t{t[3]:.3f}\t{t[4]:.2f}\t{t[5]}\n")
cs = sorted(t[3] for t in tul)
e = html.escape
with open(v / "ulevaade" / "kontroll.html", "w", encoding="utf-8") as f:
    f.write("<!doctype html><meta charset=utf-8><title>ra_et mudelikontroll</title><style>body{font:14px sans-serif;margin:1em}"
            ".k{display:flex;gap:1em;border-top:2px solid #999;padding:.8em 0}.k img{max-width:45vw;max-height:90vh}"
            "pre{white-space:pre-wrap;font:12px monospace;flex:1}.lipp{color:#c00;font-weight:bold}</style>"
            f"<h1>ra_et mudelikontroll</h1><p>{len(tul)} kärbet, CER mediaan {cs[len(cs) // 2]:.3f}. Järjestus: mudel/GT pikkuse suhe "
            "kahanevalt — üleval tõenäoliselt osaline GT.</p>")
    for t in tul:
        f.write(f"<div class=k><img loading=lazy src='../{e(t[0])}'><pre><b>GT</b> ({t[1]} rida)\n{e(chr(10).join(t[6]))}</pre>"
                f"<pre><b>mudel</b> ({t[2]} rida) cer {t[3]:.2f} suhe {t[4]:.2f} <span class=lipp>{e(t[5])}</span>\n{e(chr(10).join(t[7]))}</pre></div>")
print(f"jätta {sum(1 for t in tul if t[4] > JATA)}, üle vaadata {sum(1 for t in tul if VAATA < t[4] <= JATA)}", file=sys.stderr)
print(f"CER mediaan {cs[len(cs) // 2]:.3f}; lipuga {sum(1 for t in tul if t[5])}/{len(tul)} → {v / 'kontroll.tsv'}", file=sys.stderr)
