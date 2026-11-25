"""Herrnhuti testikomplekt (mkn-kurrent-gt, Gemein-Nachrichten): 20 lehte kahest tervest dokumendist.

Mõte (kasutaja 24.11): holdouti KÕRVAL vaadata, kuidas tootmismudel ja v7 käituvad sihtmaterjalil, mida
kumbki treeningus ei näinud. Allikal on päris GT (PAGE, Public Domain, pistekontroll CER 1–5 %) → päris CER.

Dokumendid GN_1771_4_GN_A_158 (1771, 24 lk) ja GN_1806_4_GN_A_354 (1806, 103 lk) on sellega
**v8 mkn-allika holdout** — terved dokumendid, v8 ehitaja EI TOHI neid treeningusse panna, muidu
on komplekt järgmise võrdluse jaoks kulunud.

  python scripts/mkn_test.py            # → data/mkn_test/{metadata.csv,holdout.txt,images/}
  python scripts/eval_kurrent.py --data-dir=data/mkn_test --endpoint … --prompt kurrent_v5 <nimi>

GT teisendus: rea lõpu ⸗ tähe järel → ¬ (stiilijuhend). ſ ja ülakriips→makron teeb eval ise.
Välja: lehed `〚〛`-ga (toimetaja märgend, lehel pole) ja alla 8 rea lehed (tiitel/tühjad).
"""
import csv, glob, random, re, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, "scripts")
from gt_read import gt_read

ALLIKAS = "mkn_herrnhut"
DOKUMENDID = {"GN_1771_4_GN_A_158": 10, "GN_1806_4_GN_A_354": 10}
SEED = 3407
JUUR = Path("data/raw_xml/mkn-kurrent-gt/data")
O = Path("data/mkn_test")


def gt_kuju(read):
    t = "\n".join(read)
    return re.sub(r"(?<=\w)[⸗=]$", "¬", t, flags=re.M)


def main():
    (O / "images").mkdir(parents=True, exist_ok=True)
    rnd = random.Random(SEED)
    read_csv, ho = [], []
    for dok, n in DOKUMENDID.items():
        d = JUUR / dok
        mets = (d / "mets.xml").read_text(encoding="utf-8")
        kandidaadid = []
        for x in sorted((d / "GT-PAGE").glob("*.xml")):
            s = x.read_text(encoding="utf-8")
            G = gt_read(s)
            if len(G) < 8 or "〚" in s:
                continue
            kandidaadid.append((x.stem, G))
        valik = sorted(rnd.sample(kandidaadid, n))
        print(f"{dok}: {len(kandidaadid)} sobivat lehte, valitud {[v[0] for v in valik]}")
        for nr, G in valik:
            url = next(u for u in re.findall(r'xlink:href="(https://digital\.slub[^"]*)"', mets)
                       if f"/{nr}.tif.original.jpg" in u)
            nimi = f"{dok}_{nr}.jpg"
            p = O / "images" / nimi
            if not p.exists():
                p.write_bytes(urllib.request.urlopen(url, timeout=120).read())
                time.sleep(1)
            read_csv.append([f"images/{nimi}", gt_kuju(G), ALLIKAS])
            ho.append(f"images/{nimi}")
    with open(O / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["failinimi", "transkriptsioon", "allikas"])
        w.writerows(read_csv)
    with open(O / "holdout.txt", "w", encoding="utf-8") as f:
        f.write(f"# mkn_test.py: Herrnhuti testikomplekt, seed {SEED}; dokumendid = v8 mkn holdout\n")
        f.writelines(f"{ALLIKAS}\t{h}\n" for h in ho)
    print(f"{len(ho)} lehte → {O}")


if __name__ == "__main__":
    main()
