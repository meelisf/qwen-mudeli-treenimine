#!/usr/bin/env python3
"""Jõgeveri Iliase tõlke käsikiri (Transkribus 906943, VUTT-i varasem töö) → kurrendi GT (22.11.2026).

Eesti keel, ladina kursiiv; Transkribus FINAL (PyLaia 38230 eeltuvastus 2022, käsitsi parandatud).
Kontroll: tootmismudel CER mediaan 5,2 %, struktuurikontroll 0 puuduvat rida. Pildid = telefonifotod →
EXIF järgi püsti. Värsinumbrid jäävad rea algusse (GT kuju). Holdout 3 lk (seed 3407) = eesti alam-CER.
  cd data/raw_xml/jogever_ilias && ../../../venv/bin/python ehita_gt.py → ../../jogever_ilias/
"""
import csv, random, re, sys
from pathlib import Path
from PIL import Image, ImageOps
ALL = Path(__file__).resolve().parent
sys.argv = sys.argv[:1]
exec(open(ALL / "jog.py").read().split("def ocr")[0].replace("from imaging import fit_to_grid", "")
     .replace("from prompt import KURRENT_INSTRUCTION_V5", "").replace("import klapi", ""))
VALJA = ALL.parents[1] / "jogever_ilias"; (VALJA / "images").mkdir(parents=True, exist_ok=True)
# välja (22.11, struktuurikontroll): 3. laul 0022 — GT-s 4 rida, lehel 39 (pooleli, kuigi FINAL);
# 16. laul 0012 — tiitlileht, GT-st puudub tõenäoliselt „Ilias", „35"
VALJA_JATTA = {"0022_20220121_121427", "0012_20220121_140333", "0042_20220121_140635"}   # 0042 = sama lehe teine foto (16. laul 0041)
read_ = []
for x in sorted(x for SRC in SRCS for x in (SRC / "page").glob("*.xml")):
    SRC = x.parent.parent
    if x.stem in VALJA_JATTA:
        continue
    G = [re.sub(r"\s+", " ", g.replace("\r", "")).strip() for g in read(x)]
    G = [g for g in G if g]
    if not G:
        continue
    laul = re.sub(r"^Jõgever_Ilias_", "", SRC.name).replace("_tervik", "")
    nimi = f"jogever_ilias_{laul}_" + re.sub(r"^\d+_Jõgever_Ilias_\d+_", "", x.stem) + ".jpg"
    d = VALJA / "images" / nimi
    if not d.exists():
        ImageOps.exif_transpose(Image.open(SRC / (x.stem + ".jpg"))).convert("RGB").save(d, quality=92)
    read_.append([f"images/{nimi}", "\n".join(G), "jogever_ilias"])
with open(VALJA / "metadata.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"]); w.writerows(read_)
# holdout: üks terve laul (12. laul) — eesti alam-CER kogu laulu peal
ho = sorted(r[0].split("/")[1] for r in read_ if r[0].split("/")[1].startswith("jogever_ilias_12_"))
(VALJA / "holdout.txt").write_text("# Jõgever Ilias holdout (eesti keel, ladina kursiiv): kogu 12. laul\n" + "".join(x + "\n" for x in ho))
print("lehti", len(read_), "ridu", sum(r[1].count("\n") + 1 for r in read_), "holdout", ho)
