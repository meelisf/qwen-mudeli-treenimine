"""segmendid.json + ehita_gt_morgenstern reeglid → morgenstern_vutti.json VUTT-i kirjutamiseks (#576 jätk).

mudel = VUTT-i kettal olev tekst (v4 re-OCR 11.10, turvakontrolliks); uus = v5 (kurrent-20261013)
reajaotus, Riegeri sõnad; lipuga read ja nende naabrid jäävad v5 toorväljundiks.
"""
import csv, json, sys
from pathlib import Path

sys.argv = sys.argv[:1]
import ehita_gt_morgenstern as E
import klapi_morgenstern as KP

ALL = Path(__file__).resolve().parent
seg = json.loads((ALL / "segmendid.json").read_text())
RK = {k["nr"]: k for k in KP.vastavus.kirjad}


def kirja_tekst(viide):
    k = RK.get(viide.replace("Rieger ", "", 1))
    return KP.kapiitel(KP.puhas_tekst(k)[0].replace("ſ", "s")) if k else None


cer = {x["leht"]: float(x["cer_vrd"]) for x in csv.DictReader(open(ALL / "tabel.tsv"), delimiter="\t")}
valja = []
for nr, d in sorted(seg.items()):
    if cer.get(nr, 9) >= E.PIIR:
        continue
    disk = next((ALL / "vutt").glob(f"*/*-{nr}.txt")).read_text(encoding="utf-8")
    res = [list(E.rida(raw, s, c)) for raw, s, c in d["read"]]
    E.uusjoonda(d["read"], res, kirja_tekst(d["aa"]))
    E.puhasta_tarnid(d["read"], res)
    E.lopp_kontroll(d["read"], res)
    kovad = {i for i, (g, lipp, pehme) in enumerate(res)
             if lipp and not (pehme and E.ohutu_toores(d["read"][i][0].strip()))}
    toorkujul = kovad | {j for i in kovad for j in (i - 1, i + 1)}
    read, lipud = [], []
    for i, ((raw, s, c), (g, lipp, pehme)) in enumerate(zip(d["read"], res), 1):
        read.append(raw if i - 1 in toorkujul else g)
        if i - 1 in kovad:
            lipud.append({"rida": i, "pohjus": lipp, "ocr": raw.strip(), "rieger": (s or "").replace("*", "").strip()})
    valja.append({"leht": nr, "kiri": d["aa"], "mudel": disk, "uus": "\n".join(read) + "\n", "lipud": lipud})
(ALL / "morgenstern_vutti.json").write_text(json.dumps(valja, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"lehti {len(valja)}, lipuga {sum(1 for o in valja if o['lipud'])}")
