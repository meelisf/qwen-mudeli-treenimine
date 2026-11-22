#!/usr/bin/env python3
# LOOBUTUD 22.11.2026 — EI KASUTATA. Gemini 3.8 Flash pildikohtunik mudeli↔editsiooni sõnaerinevustele.
# Põhjus: pistekontrollis eksis lugemises (szbnsm-043 r4 valis mudeli „nicht", käsikirjas „jetzt"); kasutaja:
# Gemini lugemiskvaliteet on kehvem kui meie mudelil, selle peale ei saa loota. Reapiiride nihked (Gemini
# algne mõte) püüab nüüd ehitajate lopp_kontroll + scripts/piirivead.py. Tulemused: data/kohtunik/ (LOEMIND).
# Teed (DATA = data/) eeldavad algset asukohta data/ all — siit käivitamiseks paranda DATA.
"""Segu-GT kohtunik (22.11): kus GT usaldas editsiooni (AA/Rieger) mudeli asemel, otsustab Gemini
3.8 Flash lehe pildi järgi, kumb lugem käsikirjas on. Lugemite järjekord on juhuslik ja allikat ei
nimetata (kallutatuse vältimiseks).

  ~/.venvs/vutt-bench/bin/python kohtunik.py <allikas: aa_kant|parrot|morgenstern> [--lehed a,b] [--max N]
  → kohtunik/<allikas>/<leht>.json  (olemas = tehtud)

Otsus: "toores" (mudeli lugem on pildil), "editsioon", "muu" (kumbki pole; loe = mida pildil näeb),
"?" (ei saa aru).
"""
import base64, csv, difflib, io, json, random, re, sys, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

DATA = Path(__file__).resolve().parent
MUDEL = "gemini-3.8-flash"
KEY = next(l.split("=", 1)[1].strip().strip('"\'') for l in open(Path.home() / "Dokumendid/LLM/gemini/.env")
           if l.startswith("GEMINI_API_KEY="))
ALLIKAD = {"aa_kant": "kantiana_65fgpj-", "parrot": "parrot_szbnsm-", "morgenstern": "klinger_"}
csv.field_size_limit(10**9)


def fold(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", w).replace("ſ", "s").translate(str.maketrans("ÿyj", "iii"))


def kohad(toores, gt):
    """Sõnatasandi erinevused (konventsioonid välja): [(rida, mudeli tekst, GT tekst)]."""
    out = []
    for i, (t, g) in enumerate(zip(toores, gt), 1):
        tw = re.sub(r"<[^>]+>", " ", t).split(); gw = re.sub(r"<[^>]+>", " ", g).split()
        a = [fold(w) for w in tw]; b = [fold(w) for w in gw]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op == "equal":
                continue
            m, e = " ".join(tw[i1:i2]), " ".join(gw[j1:j2])
            if fold(m) == fold(e):
                continue
            out.append((i, m or "∅", e or "∅"))
    return out


JUHIS = """You are checking a transcription of a handwritten historical letter (German, 18th–19th c.) against
the page image. Below are the transcription lines (numbered as on the page) and a list of disputed spots.
For each spot two candidate readings are given, A and B (one may be "∅" = nothing written there).
Look carefully at that place in the image and decide what the manuscript actually shows:
  "A" or "B" if that reading matches the handwriting (ignore pure spelling conventions like ſ/s, y/ÿ, I/J),
  "C" if neither matches — then give what you read in "read",
  "?" only if the place is illegible or you cannot locate it.
Do not prefer the more grammatical or modern reading; judge only what is written.
Answer only JSON: {"spots": {"<id>": {"v": "A"|"B"|"C"|"?", "read": "<only for C>"}}}"""


def pilt(p):
    im = Image.open(p).convert("RGB"); im.thumbnail((2400, 2400))
    b = io.BytesIO(); im.save(b, "JPEG", quality=90); return base64.b64encode(b.getvalue()).decode()


def kysi(allikas, leht, toores, gt, valja):
    k = kohad(toores, gt)
    if not k:
        valja.write_text(json.dumps({"leht": leht, "kohad": []}, ensure_ascii=False)); return leht, 0
    rnd = random.Random(f"{allikas}-{leht}")
    spots, kaart = [], {}
    for n, (rida, m, e) in enumerate(k):
        vah = rnd.random() < 0.5
        A, B = (e, m) if vah else (m, e)
        kaart[str(n)] = {"A": "editsioon" if vah else "toores", "B": "toores" if vah else "editsioon"}
        spots.append(f'{n}: line {rida}: A = "{A}" | B = "{B}"')
    tekst = JUHIS + "\n\nTranscription:\n" + "\n".join(f"{i}: {g}" for i, g in enumerate(gt, 1)) + \
        "\n\nDisputed spots:\n" + "\n".join(spots)
    keha = {"contents": [{"role": "user", "parts": [{"text": tekst},
            {"inline_data": {"mime_type": "image/jpeg", "data": pilt(DATA / allikas / "gt" / "images" / f"{ALLIKAD[allikas]}{leht}.jpg")}}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MUDEL}:generateContent",
                                 data=json.dumps(keha).encode(), headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    v = json.load(urllib.request.urlopen(req, timeout=300))
    sisu = "".join(x.get("text", "") for x in v["candidates"][0]["content"]["parts"] if not x.get("thought"))
    otsus = json.loads(sisu[sisu.index("{"):sisu.rindex("}") + 1]).get("spots", {})
    tul = []
    for n, (rida, m, e) in enumerate(k):
        o = otsus.get(str(n), {})
        vv = o.get("v", "?")
        tul.append({"rida": rida, "toores": m, "editsioon": e,
                    "otsus": kaart[str(n)].get(vv, "muu" if vv == "C" else "?"), "loe": o.get("read", "")})
    valja.write_text(json.dumps({"leht": leht, "kohad": tul}, ensure_ascii=False, indent=1))
    return leht, len(tul)


def main():
    allikas = sys.argv[1]; pref = ALLIKAD[allikas]
    seg = json.load(open(DATA / allikas / "segmendid.json"))
    out = DATA / "kohtunik" / allikas; out.mkdir(parents=True, exist_ok=True)
    tood = []
    for r in csv.DictReader(open(DATA / allikas / "gt" / "metadata.csv", encoding="utf-8")):
        leht = r["failinimi"].split("/")[-1][len(pref):-4]
        d = seg.get(leht) or seg.get(str(int(leht)) if leht.isdigit() else leht)
        tood.append((leht, [x[0] for x in d["read"]], r["transkriptsioon"].split("\n")))
    if "--lehed" in sys.argv:
        valik = set(sys.argv[sys.argv.index("--lehed") + 1].split(","))
        tood = [t for t in tood if t[0] in valik]
    if "--max" in sys.argv:
        tood = tood[:int(sys.argv[sys.argv.index("--max") + 1])]
    tood = [t for t in tood if not (out / f"{t[0]}.json").exists()]
    with ThreadPoolExecutor(4) as ex:
        for leht, n in ex.map(lambda t: kysi(allikas, t[0], t[1], t[2], out / f"{t[0]}.json"), tood):
            print(leht, n, flush=True)


if __name__ == "__main__":
    main()
