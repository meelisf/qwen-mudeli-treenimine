"""segmendid.json + ehita_gt reeglid → kantiana_vutti.json VUTT-i kirjutamiseks (22.11).

GT-leht (lipuridu pole): uus = segu-GT (VUTT-i kujul, <fw> alles), valmis = True.
Ülevaatusleht: lipuga read ja nende naabrid jäävad toorväljundiks, lipud kommentaari, valmis = False.
mudel = kettal olev toortekst (65fgpj/*.txt = VUTT-i seis klapitusel).
Kontroll: GT-lehe uus (<fw>/<catch> maha) = gt/metadata.csv transkriptsioon.
"""
import csv, json, re, sys
from pathlib import Path

sys.argv = sys.argv[:1]
import ehita_gt as E
import klapi

ALL = Path(__file__).resolve().parent
csv.field_size_limit(10**9)
seg = json.loads((ALL / "segmendid.json").read_text())
K = klapi.aa_kirjad()
ROOMA = {"X": 10, "XI": 11, "XII": 12}


def kirja_tekst(aa):
    m = re.match(r"AA (XII|XI|X) nr (\S+)", aa)
    k = (ROOMA[m.group(1)], m.group(2)) if m else None
    return klapi.aa_tekst(K[k]) if k in K else None


gtcsv = {int(re.search(r"-(\d{3})\.jpg", r["failinimi"]).group(1)): r["transkriptsioon"]
         for r in csv.DictReader(open(ALL / "gt" / "metadata.csv", encoding="utf-8"))}
cer = {int(x["leht"]): float(x["cer_vrd"]) for x in csv.DictReader(open(ALL / "tabel.tsv"), delimiter="\t")}
valja, vastuolu = [], []
for nr_s, d in sorted(seg.items(), key=lambda x: int(x[0])):
    nr = int(nr_s)
    if cer.get(nr, 9) >= E.PIIR:
        continue
    disk = (ALL / "65fgpj" / (E.TYVI.format(nr) + ".txt")).read_text(encoding="utf-8")
    res = [list(E.rida(raw, s, c)) for raw, s, c in d["read"]]
    E.uusjoonda(d["read"], res, kirja_tekst(d["aa"]))
    E.lopp_kontroll(d["read"], res)
    kovad = {i for i, (g, lipp, pehme) in enumerate(res)
             if lipp and not (pehme and E.ohutu_toores(d["read"][i][0].strip()))}
    if not kovad:
        uus = "\n".join(g for g, _, _ in res)
        if re.sub(r"</?(?:fw|catch)>", "", uus) != gtcsv.get(nr):
            vastuolu.append(nr)
    else:
        toorkujul = kovad | {j for i in kovad for j in (i - 1, i + 1)}
        uus = "\n".join(raw if i in toorkujul else g for i, ((raw, _, _), (g, _, _)) in enumerate(zip(d["read"], res)))
    lipud = [{"rida": i + 1, "pohjus": res[i][1], "ocr": d["read"][i][0].strip(), "rieger": (d["read"][i][1] or "").strip()}
             for i in sorted(kovad)]
    valja.append({"leht": f"65fgpj-{nr:03d}", "kiri": d["aa"], "mudel": disk, "uus": uus + "\n",
                  "lipud": lipud, "valmis": not kovad})
(ALL / "kantiana_vutti.json").write_text(json.dumps(valja, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"lehti {len(valja)}, Valmis {sum(o['valmis'] for o in valja)}, ülevaatus {sum(not o['valmis'] for o in valja)}, "
      f"GT-ga vastuolus {vastuolu}")
