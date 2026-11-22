"""segmendid.json + ehita_gt_parrot reeglid → parrot_vutti.json VUTT-i kirjutamiseks (#664).

Iga kandidaatleht (CER < PIIR): mudel = kettal olev toortekst, uus = segu-GT read;
lipuga read jäävad VUTT-is toorväljundiks (Klingeri #576 tava), Riegeri lõik läheb kommentaari.
"""
import csv
import json
import sys
from pathlib import Path

sys.argv = sys.argv[:1]
import ehita_gt_parrot as E

ALL = Path(__file__).resolve().parent
seg = json.loads((ALL / "segmendid.json").read_text())
import klapi_parrot as KP
RK = {k["nr"]: k for k in KP.vastavus.kirjad}


def kirja_tekst(viide):
    k = RK.get(viide.replace("Rieger ", "", 1))
    return KP.kapiitel(KP.puhas_tekst(k)[0].replace("ſ", "s")) if k else None


cer = {int(x["leht"]): float(x["cer_vrd"]) for x in csv.DictReader(open(ALL / "tabel.tsv"), delimiter="\t")}
valja, probleem = [], []
for nr_s, d in sorted(seg.items(), key=lambda x: int(x[0])):
    nr = int(nr_s)
    if cer.get(nr, 9) >= E.PIIR:
        continue
    toores = (ALL / "szbnsm" / (E.TYVI.format(nr) + ".txt")).read_text(encoding="utf-8")
    if [r for r, _, _ in d["read"]] != toores.rstrip("\n").split("\n"):
        probleem.append(nr); continue
    res = [list(E.rida(raw, s, c)) for raw, s, c in d["read"]]
    E.uusjoonda(d["read"], res, kirja_tekst(d["aa"]))
    E.puhasta_tarnid(d["read"], res)
    E.lopp_kontroll(d["read"], res)
    kovad = {i for i, (g, lipp, pehme) in enumerate(res)
             if lipp and not (pehme and E.ohutu_toores(d["read"][i][0].strip()))}
    # lipurea naaber jääb toorkujule: Riegeri ümberjärjestus nihutab sõnu üle reapiiri (lk 9 r 10)
    toorkujul = kovad | {j for i in kovad for j in (i - 1, i + 1)}
    read, lipud = [], []
    for i, ((raw, s, c), (g, lipp, pehme)) in enumerate(zip(d["read"], res), 1):
        kova = i - 1 in kovad
        read.append(raw if i - 1 in toorkujul else g)
        if kova:
            lipud.append({"rida": i, "pohjus": lipp, "ocr": raw.strip(), "rieger": (s or "").strip()})
    uus = "\n".join(read) + ("\n" if toores.endswith("\n") else "")
    valja.append({"leht": f"szbnsm-{nr:03d}", "kiri": d["aa"], "mudel": toores, "uus": uus,
                  "lipud": lipud})
(ALL / "parrot_vutti.json").write_text(json.dumps(valja, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"lehti {len(valja)}, neist lipuga {sum(1 for o in valja if o['lipud'])}, "
      f"muutusteta {sum(1 for o in valja if o['uus'] == o['mudel'])}, ridade arv ei klapi: {probleem}")
