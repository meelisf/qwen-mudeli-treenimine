#!/usr/bin/env python3
"""Klingeri käe GT VUTT-i „Valmis"-lehtedest (#576, ADR 0067) → klinger_gt_vutt/.

Asendab automaatklapituse klinger_gt/ (21 lk): samad lehed + ülejäänud, käsitsi
pildi järgi üle vaadatud. Märgendus: clean_markup (ann maha, <m> ja <add> jäävad —
ADR 0067: interlineaar on <add> lisamiskohas). Holdout kirja kaupa samad viis kirja
mis klinger_gt-s (vastavus.txt annab lehe kirja).

  venv/bin/python data/rieger/klapitus/ehita_gt_vutt.py <lähtekaust>

22.11: lähtekaust sisaldab ka szbnsm (Parrot) ja Morgensterni uusi „Valmis"-lehti (skriptiga
märgitud, VUTT PR #865) — asendab segu-GT allikad klinger_parrot_rieger / klinger_morgenstern_rieger.
Parroti holdout (parrot/gt/holdout.txt, 3 kirja) jääb holdoutiks.
"""
import csv, glob, json, os, re, shutil, sys
sys.path.insert(0, "scripts")
from convert_marginalia import clean_markup

ALLIKAS = "klinger_vutt"
HOLDOUT_KIRJAD = {"CLII", "CXC", "CXCVIII", "CXXXI", "CXXXVIII"}
SIIN = os.path.dirname(os.path.abspath(__file__))
# Parroti holdout lehtede kaupa (szbnsm-NNN), sama mis segu-GT-s
HOLDOUT_LEHED = {l.strip().replace("parrot_", "")[:-4] for l in open(os.path.join(SIIN, "..", "..", "parrot", "gt", "holdout.txt"))
                 if l.strip() and not l.startswith("#")}
VALJA = os.path.join(SIIN, "klinger_gt_vutt")


def kurrendi_kuju(t):
    """VUTT → kurrendi GT: clean_markup teeb ¬ → - (trükipoole reegel) — ¬ kaitstakse;
    rea lõpu ⸗/= → ¬ (KURRENT_INSTRUCTION p 3, nagu build_kurrent_v5); <catch> maha, <fw> jääb (v7 juhis p 8, 24.11)."""
    t = clean_markup(t.replace("¬", "\ue000")).replace("\ue000", "¬")
    t = re.sub(r"[⸗=]$", "¬", t, flags=re.M)
    return re.sub(r"</?catch>", "", t)

def kirjad():
    """Lehe kiri: joondus (671arc + t9zd42) → ülevaatuse partii → vastavus.txt (ainult 671arc/ffqg7z)."""
    k = {}
    for rida in open(os.path.join(SIIN, "vastavus.txt"), encoding="utf-8"):
        p = rida.split()
        if len(p) > 5 and p[1].isdigit():
            k[f"{p[0]}-{p[1]}"] = (p[5], float(p[2]))
    for x in json.load(open(os.path.join(SIIN, "klinger_ulevaatus.json"), encoding="utf-8")):
        k[x["leht"]] = (x["kiri"], 1.0)
    for rida in open(os.path.join(SIIN, "joondus_kokkuvote.txt"), encoding="utf-8"):
        p = rida.split()
        if len(p) > 1 and "-" in p[0]:
            k[p[0]] = (p[1], 1.0)
    return k

def main(lahe):
    kiri = kirjad()
    os.makedirs(os.path.join(VALJA, "images"), exist_ok=True)
    read, ho, tsv = [], [], []
    for txt in sorted(glob.glob(os.path.join(lahe, "*", "*.txt"))):
        tyvi = os.path.basename(txt)[:-4]
        kood = tyvi.rsplit("-", 2)[-2] + "-" + tyvi.rsplit("-", 1)[-1]
        if json.load(open(txt[:-4] + ".json")).get("status") != "Valmis":
            continue
        tekst = kurrendi_kuju(open(txt, encoding="utf-8").read().replace("ſ", "s"))
        if not tekst.strip():
            continue
        nimi = f"klinger_{kood}.jpg"
        shutil.copy(txt[:-4] + ".jpg", os.path.join(VALJA, "images", nimi))
        read.append([f"images/{nimi}", tekst, ALLIKAS])
        k, sk = kiri.get(kood, ("?", 0.0))
        if k == "?" and tsv and tsv[-1][0][:6] == kood[:6]:
            k, sk = tsv[-1][1], 0.3  # vasteta leht = sama kirja jätk (eelmise lehe kiri)
        h = int((k in HOLDOUT_KIRJAD and sk >= 0.3) or kood in HOLDOUT_LEHED)
        if h:
            ho.append(nimi)
        tsv.append([kood, k, f"{sk:.2f}", len(tekst.split("\n")), tekst.count("<add>"), tekst.count("<m>"), h])
    with open(os.path.join(VALJA, "metadata.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"]); w.writerows(read)
    with open(os.path.join(VALJA, "holdout.txt"), "w", encoding="utf-8") as f:
        f.write(f"# Klingeri eval (#576): kirjad {sorted(HOLDOUT_KIRJAD)} (sama mis klinger_gt)\n")
        f.write("# GT = VUTT Valmis, pildi järgi üle vaadatud 12.10 (osa ajutiselt Valmis, vt VUTT git „ajutiselt Valmis\")\n")
        f.writelines(x + "\n" for x in ho)
    with open(os.path.join(VALJA, "lehed.tsv"), "w", encoding="utf-8") as f:
        f.write("leht\tkiri\tvastavus\tread\tadd\tm\tholdout\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in tsv)
    print(f"lehti {len(read)}, ridu {sum(r[3] for r in tsv)}, holdout {len(ho)} lk "
          f"({sum(r[3] for r in tsv if r[6])} rida), <add> {sum(r[4] for r in tsv)}, <m> {sum(r[5] for r in tsv)}")

if __name__ == "__main__":
    main(sys.argv[1])
