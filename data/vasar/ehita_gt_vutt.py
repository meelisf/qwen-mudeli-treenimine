#!/usr/bin/env python3
"""jbc88t (Academia Gustaviana põhikiri, Baumanni ärakiri) GT VUTT-i „Valmis"-lehtedest → gt/.

Lehed: Vasari klapitus (15.10) + kasutaja ülevaatus pildi järgi (03.–04.11) + käsikirja „&"
taastamine Gemini 3.8 Flashiga ja „Valmis" skriptiga (22.11, VUTT PR #862).
Teisendus kurrendi kujule: clean_markup; <catch> märgend maha (sisu jääb, v6-s pole <catch>);
rea lõpu sidekriips sõna järel → ¬. Lk 3 (tühi) on juba vutt_horedad-is → välja (topelt).
Holdout: 3 lehte (seed 3407).

  cd data/vasar && ../../venv/bin/python ehita_gt_vutt.py
"""
import csv, glob, json, os, random, re, sys
from pathlib import Path
SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN.parents[1] / "scripts"))
from convert_marginalia import clean_markup   # noqa: E402
from kurrent_kuju import vutt_kurrendiks as kurrendi_kuju   # noqa: E402  ühine teisendus (v8, 07.12)

ALLIKAS = "vasar_jbc88t"
VALJA = SIIN / "gt"
VALJA_JATTA = {"003"}   # tühi leht, juba vutt_horedad




def main():
    (VALJA / "images").mkdir(parents=True, exist_ok=True)
    read = []
    # v8 (07.12): --lahe <VUTT-i teose kaust snapshot'is>; vaikimisi vana kohalik eksport SIIN/vutt (22.11)
    lahe = sys.argv[sys.argv.index("--lahe") + 1] if "--lahe" in sys.argv else str(SIIN / "vutt" / "*")
    for txt in sorted(glob.glob(os.path.join(lahe, "*.txt"))):
        tyvi = os.path.basename(txt)[:-4]
        lid = tyvi.rsplit("jbc88t-", 1)[1]
        if lid in VALJA_JATTA or json.load(open(txt[:-4] + ".json")).get("status") != "Valmis":
            continue
        t = kurrendi_kuju(open(txt, encoding="utf-8").read())
        t = re.sub(r"(?<=[^\W\d_])-$", "¬", t, flags=re.MULTILINE)
        nimi = f"vasar_jbc88t-{lid}.jpg"
        dst = VALJA / "images" / nimi
        if not dst.exists():
            os.link(txt[:-4] + ".jpg", dst)
        read.append([f"images/{nimi}", t.strip("\n"), ALLIKAS])
    with open(VALJA / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"]); w.writerows(read)
    vana = VALJA / "holdout.txt"                 # v8: olemasolev holdout jääb (v7-ga võrreldavus)
    ho = sorted(l.strip() for l in open(vana) if l.strip() and not l.startswith("#")) if vana.exists() else \
        sorted(random.Random(3407).sample([r[0].split("/")[1] for r in read], 3))
    (VALJA / "holdout.txt").write_text("# jbc88t (Vasar) holdout: 3 lehte, seed 3407\n" + "".join(x + "\n" for x in ho))
    print(f"lehti {len(read)}, ridu {sum(r[1].count(chr(10)) + 1 for r in read)}, "
          f"¬ {sum(r[1].count('¬') for r in read)}, & {sum(r[1].count('&') for r in read)}, "
          f"<add> {sum(r[1].count('<add>') for r in read)}, holdout {ho}")


if __name__ == "__main__":
    main()
