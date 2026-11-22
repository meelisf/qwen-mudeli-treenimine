"""Klingeri kirjad Morgensternile (VUTT 671arc, ffqg7z, t9zd42): Valmis-märkimata lehed ↔ Riegeri
Briefbuch. #576 oktoobris ülevaatusest välja jäänud lehed uue torustikuga (klapi_parrot.py koopia).

Lehe kiri: vastavus.py 5-grammide katvus (Klingeri töövoog, #576). Joondus ja lõiked:
aa_kant/klapi.py kiri() (edlib, joonda.py loogika). Riegeri tekst: joonda2.puhas_tekst
(poognasignatuur, Morgensterni/toimetaja lisandid maha). Kapiitlis kuupäevarida
(„S. PETERSB.“, „JULY“) → suur algustäht: Rieger kirjutab lühendid käsikirja järgi.

  ~/.venvs/vutt-bench/bin/python klapi_morgenstern.py   → segmendid.json, tabel.tsv, kirjad.tsv, vastavus.tsv
"""
import csv, glob, json, os, re, sys
from collections import defaultdict
from pathlib import Path

SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN.parent / "rieger" / "klapitus"))
sys.path.insert(0, str(SIIN.parent / "aa_kant"))
import vastavus                                                      # noqa: E402
from joonda2 import puhas_tekst                                      # noqa: E402
import klapi                                                         # noqa: E402



def kapiitel(t):
    return re.sub(r"\b([A-ZÄÖÜ])([A-ZÄÖÜ]+)\b", lambda m: m.group(1) + m.group(2).lower(), t)


def jargmine(a, b):
    """b on a järel samas teoses (vahel kuni üks vasteta leht)."""
    ta, na = a.split("-"); tb, nb = b.split("-")
    return ta == tb and 0 < int(nb) - int(na) <= 2


def main():
    kirjad = vastavus.kirjad
    toores = {}
    for f in glob.glob(str(SIIN / "vutt" / "*" / "*.txt")):
        m = re.search(r"-([a-z0-9]{6})-(\d{3})\.txt$", f)
        toores[f"{m.group(1)}-{m.group(2)}"] = Path(f).read_text(encoding="utf-8")
        v5 = SIIN / "ocr_v5" / Path(f).name           # v5 (kurrent-20261013) uus lugem, kui olemas
        if v5.exists():
            toores[f"{m.group(1)}-{m.group(2)}"] = v5.read_text(encoding="utf-8")
    vast = {}
    with open(SIIN / "vastavus.tsv", "w") as out:
        out.write("leht\tkiri\tkatvus\tteine\tmärke\n")
        for nr in sorted(toores):
            p = vastavus.norm(toores[nr])
            if len(p) < 60 or toores[nr].startswith("[tühi"):
                continue
            t = vastavus.parim(p)
            (s1, i1, _), (s2, _, _) = t[0], t[1]
            out.write(f"{nr}\t{kirjad[i1]['nr']}\t{s1:.2f}\t{s2:.2f}\t{len(p)}\n")
            if s1 >= 0.4:
                vast[nr] = i1
    # rühmad: järjestikused lehed sama kirjaga (tühjad lehed vahel lubatud)
    ryhmad = []
    for nr in sorted(vast):
        g = ryhmad[-1] if ryhmad else None
        if g and vast[g[-1]] == vast[nr] and jargmine(g[-1], nr):
            g.append(nr)
        else:
            ryhmad.append([nr])
    tood = []
    for g in ryhmad:
        k = kirjad[vast[g[0]]]
        R, _ = puhas_tekst(k)
        R = kapiitel(R.replace("ſ", "s"))
        R = re.sub(r"\s*\[lies:?[^\]]*\]", "", R)              # Riegeri parandusettepanek
        lehed = [(nr, toores[nr].strip().split("\n")) for nr in g]
        tood.append(((k["nr"], k["datum"] or "", f"Rieger {k['nr']}"), lehed, R))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(8) as ex:
        tul = list(ex.map(klapi.kiri, tood))
    seg, rid, kr = {}, [], []
    for (knr, datum, viide), per, ked in tul:
        sc = sn = 0
        for nr, rr in sorted(per.items()):
            mud = "\n".join(r for r, _, _ in rr); s = " ".join(x for _, x, _ in rr)
            n = max(len(re.sub(r"\s+", " ", s).strip()), 1)
            cf = klapi.lev(re.sub(r"[-¬⸗]\n", "", mud), s) / n
            rid.append((nr, knr, viide, len(mud), n, cf, 0.0, len(rr), sum(1 for *_, c in rr if c > 0.6), sum(1 for _, x, _ in rr if not x)))
            seg[nr] = dict(osa=knr, aa=viide, read=rr)
            sc += cf * n; sn += n
        kr.append((knr, viide, datum[:50], len(per), sc / max(sn, 1), ked))
    with open(SIIN / "tabel.tsv", "w") as f:
        f.write("leht\tosa\taa\tmudel_m\taa_m\tcer_vrd\tcer_range\tread\tlipuread\ttühjad\n")
        for r in sorted(rid):
            f.write("\t".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in r) + "\n")
    with open(SIIN / "kirjad.tsv", "w") as f:
        f.write("kiri\tviide\tdatum\tlehti\tcer_vrd\tkirja_ed_suhe\n")
        for r in sorted(kr, key=lambda x: -x[4]):
            f.write("\t".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in r) + "\n")
    (SIIN / "segmendid.json").write_text(json.dumps(seg, ensure_ascii=False, indent=0))
    katmata = sorted(n for n in toores if n not in vast and not toores[n].startswith("[tühi") and len(vastavus.norm(toores[n])) >= 60)
    print(f"tekstilehti {sum(1 for n in toores if not toores[n].startswith('[tühi'))}, kirjaga {len(vast)}, "
          f"rühmi {len(ryhmad)}, kirju {len({vast[n] for n in vast})}; vasteta tekstilehed: {katmata}")


if __name__ == "__main__":
    main()
