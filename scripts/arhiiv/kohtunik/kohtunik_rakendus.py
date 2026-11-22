# LOOBUTUD 22.11.2026 — EI KASUTATA. Gemini 3.8 Flash pildikohtunik mudeli↔editsiooni sõnaerinevustele.
# Põhjus: pistekontrollis eksis lugemises (szbnsm-043 r4 valis mudeli „nicht", käsikirjas „jetzt"); kasutaja:
# Gemini lugemiskvaliteet on kehvem kui meie mudelil, selle peale ei saa loota. Reapiiride nihked (Gemini
# algne mõte) püüab nüüd ehitajate lopp_kontroll + scripts/piirivead.py. Tulemused: data/kohtunik/ (LOEMIND).
# Teed (DATA = data/) eeldavad algset asukohta data/ all — siit käivitamiseks paranda DATA.
"""Kohtuniku (kohtunik.py, Gemini 3.8 Flash pildi järgi) otsuste rakendamine segu-GT-le (22.11).

Iga erinevuskoht mudeli (toores) ja editsiooni vahel:
  „toores"   → GT võtab mudeli lugemi (mudel + kohtunik nõus, editsioon normaliseeris);
  „editsioon" → jääb editsiooni lugem;
  „muu"/„?"  → rida lipuga ülevaatusse;
  otsus puudub (ehitaja muutus pärast kohtumist) → rida lipuga ülevaatusse.
"""
import difflib, json, re
from pathlib import Path

import unicodedata


def fold(w):
    """Sama mis kohtunik.py — konventsioonid (makron, ſ, ÿ/y/j, suurtäht, kirjavahemärk) võrdsed."""
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", w).replace("ſ", "s").translate(str.maketrans("ÿyj", "iii"))


KAUST = Path(__file__).resolve().parent / "kohtunik"
_vahemalu = {}


def _otsused(allikas, leht):
    k = (allikas, leht)
    if k not in _vahemalu:
        f = KAUST / allikas / f"{leht}.json"
        _vahemalu[k] = ({(x["rida"], x["toores"], x["editsioon"]): x for x in json.loads(f.read_text())["kohad"]}
                        if f.exists() else None)
    return _vahemalu[k]


def rakenda(allikas, leht, read, res):
    """read: [(toores, seg, c)], res: [[gt, lipp, pehme]] — muudab res-i kohapeal. Tagastab (asendusi, lippe)."""
    ot = _otsused(allikas, leht)
    if ot is None:
        return None
    asendusi = lippe = 0
    for i, ((raw, _, _), x) in enumerate(zip(read, res)):
        if x[1]:
            continue
        tw = re.sub(r"<[^>]+>", " ", raw).split(); gw = x[0].split()
        if "<" in x[0]:                       # märgendiga rida (<add>, <m>) — sõnaasendust ei tee
            continue
        a = [fold(w) for w in tw]; b = [fold(w) for w in gw]
        uus, lipp = [], None
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            m, e = " ".join(tw[i1:i2]), " ".join(gw[j1:j2])
            if op == "equal" or fold(m) == fold(e):
                uus += gw[j1:j2]; continue
            o = ot.get((i + 1, m or "∅", e or "∅"))
            if o is None:
                lipp = "kohtunik: otsus puudub"; uus += gw[j1:j2]
            elif o["otsus"] == "toores" and o.get("otsus2") == "toores":
                uus += tw[i1:i2]; asendusi += 1          # kaks sõltumatut ringi nõus
            elif o["otsus"] == "toores":
                lipp = f"kohtunik: ringid lahku ({m} | {e})"; uus += gw[j1:j2]
            elif o["otsus"] == "editsioon":
                uus += gw[j1:j2]
            else:
                lipp = f"kohtunik: {o['otsus']} ({m} | {e}{' → ' + o['loe'] if o.get('loe') else ''})"; uus += gw[j1:j2]
        if lipp:
            res[i] = [raw.rstrip("\n"), lipp, False]; lippe += 1
        else:
            res[i][0] = " ".join(uus)
    return asendusi, lippe
