#!/usr/bin/env python3
# LOOBUTUD 22.11.2026 — EI KASUTATA. Gemini 3.8 Flash pildikohtunik mudeli↔editsiooni sõnaerinevustele.
# Põhjus: pistekontrollis eksis lugemises (szbnsm-043 r4 valis mudeli „nicht", käsikirjas „jetzt"); kasutaja:
# Gemini lugemiskvaliteet on kehvem kui meie mudelil, selle peale ei saa loota. Reapiiride nihked (Gemini
# algne mõte) püüab nüüd ehitajate lopp_kontroll + scripts/piirivead.py. Tulemused: data/kohtunik/ (LOEMIND).
# Teed (DATA = data/) eeldavad algset asukohta data/ all — siit käivitamiseks paranda DATA.
"""Kohtuniku 2. ring (22.11): ainult kohad, kus 1. ring EI valinud editsiooni (toores/muu/?).
Sama küsimus vastupidise A/B järjekorraga eraldi päringus. Tulemus lisatakse 1. ringi faili väljale
„otsus2"; kohtunik_rakendus võtab mudeli lugemi ainult siis, kui otsus == otsus2 == „toores".
(Pistekontroll: szbnsm-043 r4 „nicht" vs Rieger „jetzt" — 1. ring eksis.)

  ~/.venvs/vutt-bench/bin/python kohtunik2.py <allikas>
"""
import json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import kohtunik as K


def teine(allikas, f):
    d = json.loads(f.read_text())
    vaja = [i for i, x in enumerate(d["kohad"]) if x["otsus"] != "editsioon" and "otsus2" not in x]
    if not vaja:
        return f.stem, 0
    gt = None
    for r in K.csv.DictReader(open(K.DATA / allikas / "gt" / "metadata.csv", encoding="utf-8")):
        if r["failinimi"].split("/")[-1][len(K.ALLIKAD[allikas]):-4] == d["leht"]:
            gt = r["transkriptsioon"].split("\n")
    spots, kaart = [], {}
    for n, i in enumerate(vaja):
        x = d["kohad"][i]
        # 1. ringi järjekord oli juhuslik (seeme leht); siin vastupidi: määra uuesti ja pööra
        rnd = K.random.Random(f"{allikas}-{d['leht']}-2-{i}")
        vah = rnd.random() < 0.5
        A, B = (x["editsioon"], x["toores"]) if vah else (x["toores"], x["editsioon"])
        kaart[str(n)] = {"A": "editsioon" if vah else "toores", "B": "toores" if vah else "editsioon"}
        spots.append(f'{n}: line {x["rida"]}: A = "{A}" | B = "{B}"')
    tekst = K.JUHIS + "\n\nTranscription:\n" + "\n".join(f"{j}: {g}" for j, g in enumerate(gt, 1)) + \
        "\n\nDisputed spots:\n" + "\n".join(spots)
    keha = {"contents": [{"role": "user", "parts": [{"text": tekst},
            {"inline_data": {"mime_type": "image/jpeg", "data": K.pilt(K.DATA / allikas / "gt" / "images" / f"{K.ALLIKAD[allikas]}{d['leht']}.jpg")}}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{K.MUDEL}:generateContent",
                                 data=json.dumps(keha).encode(), headers={"x-goog-api-key": K.KEY, "Content-Type": "application/json"})
    v = json.load(urllib.request.urlopen(req, timeout=300))
    sisu = "".join(p.get("text", "") for p in v["candidates"][0]["content"]["parts"] if not p.get("thought"))
    o = json.loads(sisu[sisu.index("{"):sisu.rindex("}") + 1]).get("spots", {})
    for n, i in enumerate(vaja):
        vv = o.get(str(n), {}).get("v", "?")
        d["kohad"][i]["otsus2"] = kaart[str(n)].get(vv, "muu" if vv == "C" else "?")
        d["kohad"][i]["loe2"] = o.get(str(n), {}).get("read", "")
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    return f.stem, len(vaja)


if __name__ == "__main__":
    a = sys.argv[1]
    fs = sorted((K.DATA / "kohtunik" / a).glob("*.json"))
    with ThreadPoolExecutor(4) as ex:
        for leht, n in ex.map(lambda f: teine(a, f), fs):
            if n:
                print(leht, n, flush=True)
