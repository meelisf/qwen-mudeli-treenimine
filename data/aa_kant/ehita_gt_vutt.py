#!/usr/bin/env python3
"""Kantiana 65fgpj GT VUTT-i „Valmis"-lehtedest → gt_vutt/ (allikas kantiana_vutt, 22.11).

Asendab segu-GT allika kantiana_aa (gt/): 420 lehte kirjutati VUTT-i ja märgiti „Valmis"
(VUTT PR #866); edaspidi on VUTT tõeallikas (ülevaatuselt „Valmis"-iks saanud lehed tulevad kaasa).
Teisendus: clean_markup; <catch> märgend maha, <fw> jääb (v7, 24.11). Holdout = gt/holdout.txt (68 lk,
üks kiri kirjutaja kohta) + ülevaatuselt lisanduvad lehed samast kirjast (lehe osa järgi, parts_65fgpj.txt).

  cd data/aa_kant && ../../venv/bin/python ehita_gt_vutt.py <lähtekaust: VUTT-i 65fgpj kaust>
"""
import csv, glob, json, os, re, sys
from pathlib import Path
SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN.parents[1] / "scripts"))
from convert_marginalia import clean_markup   # noqa: E402

ALLIKAS = "kantiana_vutt"
VALJA = SIIN / "gt_vutt"



def kurrendi_kuju(t):
    """VUTT → kurrendi GT: clean_markup teeb ¬ → - (trükipoole reegel) — ¬ kaitstakse;
    rea lõpu ⸗/= → ¬ (KURRENT_INSTRUCTION p 3, nagu build_kurrent_v5); <catch> maha, <fw> jääb (v7 juhis p 8, 24.11)."""
    t = clean_markup(t.replace("¬", "\ue000")).replace("\ue000", "¬")
    t = re.sub(r"[⸗=]$", "¬", t, flags=re.M)
    return re.sub(r"</?catch>", "", t)

def osa_lehed():
    """leht (int) → osa id (kiri)."""
    t = (SIIN / "parts_65fgpj.txt").read_text()
    k = {}
    for o in json.loads(t[t.index("{"):])["parts"]:
        for p in o.get("pages") or []:
            k.setdefault(int(p), o["id"])
    return k


def main(lahe):
    osa = osa_lehed()
    ho_lehed = {int(re.search(r"-(\d{3})\.jpg", l).group(1)) for l in open(SIIN / "gt" / "holdout.txt")
                if l.strip() and not l.startswith("#")}
    ho_osad = {osa.get(n) for n in ho_lehed} - {None}
    (VALJA / "images").mkdir(parents=True, exist_ok=True)
    read, ho = [], []
    for txt in sorted(glob.glob(os.path.join(lahe, "*.txt"))):
        nr = int(re.search(r"-(\d{3})\.txt$", txt).group(1))
        if json.load(open(txt[:-4] + ".json")).get("status") != "Valmis":
            continue
        t = kurrendi_kuju(open(txt, encoding="utf-8").read())
        if not t.strip():
            continue
        nimi = f"kantiana_65fgpj-{nr:03d}.jpg"
        dst = VALJA / "images" / nimi
        if not dst.exists():
            os.link(txt[:-4] + ".jpg", dst)
        read.append([f"images/{nimi}", t.strip("\n"), ALLIKAS])
        if nr in ho_lehed or osa.get(nr) in ho_osad:
            ho.append(nimi)
    with open(VALJA / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"]); w.writerows(read)
    (VALJA / "holdout.txt").write_text("# Kantiana (kantiana_vutt) holdout: gt/holdout.txt kirjad (üks kiri kirjutaja kohta)\n"
                                       + "".join(x + "\n" for x in ho))
    print(f"lehti {len(read)}, ridu {sum(r[1].count(chr(10)) + 1 for r in read)}, holdout {len(ho)}")


if __name__ == "__main__":
    main(sys.argv[1])
