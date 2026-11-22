"""jbc88t: millised „et"-d on käsikirjas „&" (Gemini 3.8 Flash, Google API otse).

Mudel saab lehe pildi + nummerdatud read ja tagastab iga rea kohta „et"-de indeksid (0-põhine,
ainult eraldiseisvad „et"-sõnad), mis on pildil &-märk. Tekstisisu mudel ei muuda.
    python ampersand.py lid [lid ...]  → amp/<lid>.json
"""
import base64, io, json, re, sys, urllib.request
from pathlib import Path
from PIL import Image

ALL = Path(__file__).resolve().parent
TUVI = "1632-tartu-ulikooli-academia-gustaviana-pohikiri-17-saj-2-pool-umber-kirjutanud-jbc88t-"
MUDEL = sys.argv[sys.argv.index("--mudel") + 1] if "--mudel" in sys.argv else "gemini-3.8-flash"
KEY = next(l.split("=", 1)[1].strip().strip('"\'') for l in open(Path.home() / ".config/vutt-bench/gemini.env")
           if l.startswith("GEMINI_API_KEY="))
ET = re.compile(r"(?<![\w&])etc?(?!\w)")

JUHIS = """This is a page of a 17th-century Latin manuscript (Academia Gustaviana constitutions, Dorpat 1632).
Below is a verified transcription, one numbered line per manuscript line. In the transcription every
conjunction "et" (and the abbreviation "etc") is marked with an index in square brackets, e.g. "pace et[0] consensu", "Livio etc[1].".
The scribe sometimes writes the word out as "et" and sometimes uses the ampersand sign "&" (often a
small looped sign resembling "&", "Ꝛ" or "8"). For EACH marked "et", look at the image and decide whether
the manuscript has the sign "&" (for etc: "&c") or the letters "et" ("etc").
Answer only with JSON: {"lines": {"<line number>": {"<index>": "&" | "et" | "?"}}} covering every marked
index. Use "?" only if you genuinely cannot tell."""


def pilt(f):
    im = Image.open(f).convert("RGB")
    im.thumbnail((2400, 2400))
    b = io.BytesIO(); im.save(b, "JPEG", quality=90)
    return base64.b64encode(b.getvalue()).decode()


def paring(lid):
    read = (ALL / "praegu" / f"{TUVI}{lid}.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")
    margitud = []
    for i, r in enumerate(read, 1):
        n = iter(range(99))
        margitud.append(f"{i}: " + ET.sub(lambda m: f"{m.group(0)}[{next(n)}]", r))
    keha = {"contents": [{"role": "user", "parts": [
                {"text": JUHIS + "\n\n" + "\n".join(margitud)},
                {"inline_data": {"mime_type": "image/jpeg",
                                 "data": pilt(ALL / "../jbc88t" / f"{TUVI}{lid}.jpg")}}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MUDEL}:generateContent",
        data=json.dumps(keha).encode(), headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    v = json.load(urllib.request.urlopen(req, timeout=300))
    sisu = "".join(x.get("text", "") for x in v["candidates"][0]["content"]["parts"] if not x.get("thought"))
    otsus = json.loads(sisu[sisu.index("{"):sisu.rindex("}") + 1])["lines"]
    tulem = []
    for i, r in enumerate(read, 1):
        k = len(ET.findall(r))
        o = otsus.get(str(i), {})
        tulem.append({"rida": i, "tekst": r, "otsus": [o.get(str(j), "puudu") for j in range(k)]})
    return tulem, v.get("usageMetadata", {})


(ALL / "amp").mkdir(exist_ok=True)
for lid in [a for a in sys.argv[1:] if not a.startswith("--") and a != MUDEL]:
    t, u = paring(lid)
    (ALL / "amp" / f"{lid}.json").write_text(json.dumps(t, ensure_ascii=False, indent=1))
    from collections import Counter
    c = Counter(x for r in t for x in r["otsus"])
    print(lid, dict(c), "tokenid", u.get("promptTokenCount"), u.get("candidatesTokenCount"))
