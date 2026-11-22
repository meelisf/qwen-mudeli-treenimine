"""jbc88t järelkontroll: praegune VUTT-i tekst (Vasari klapitus + 03.11 ülevaatus) vs v5 mudeli OCR,
rida-realt. Tulemus: lehe kaupa lahknevad read → kindlad lehed vs inimesele."""
import json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path.home() / "Dokumendid/LLM/qwen3.5/data/aa_kant"))
import klapi

ALL = Path(__file__).resolve().parent
TUVI = "1632-tartu-ulikooli-academia-gustaviana-pohikiri-17-saj-2-pool-umber-kirjutanud-jbc88t-"


def fold(s):
    s = unicodedata.normalize("NFC", s)
    s = re.sub(r"<[^>]+>", "", s).replace("¬", "")
    s = s.replace("æ", "ae").replace("Æ", "Ae").replace("œ", "oe").replace("Œ", "Oe").replace("&", "et")
    s = s.lower().replace("qv", "qu").replace("v", "u").replace("w", "uu")
    s = re.sub(r"[^\w ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


tulem = {}
for f in sorted((ALL / "praegu").glob("*.txt")):
    lid = f.name.removeprefix(TUVI)[:-4]
    G = f.read_text(encoding="utf-8").rstrip("\n").split("\n")
    M = (ALL / "ocr_v5" / f.name).read_text(encoding="utf-8")
    g = [fold(x) for x in G]
    P = "\n".join(g); R = fold(M.replace("\n", " "))
    k, _ = klapi.kaart(P, R)
    read, pos = [], 0
    for i, (orig, x) in enumerate(zip(G, g), 1):
        a, b = k[pos], k[pos + len(x)]
        m = R[a:b].strip()
        c = klapi.lev(x, m) / max(len(x), 1) if x else 0.0
        read.append({"rida": i, "cer": round(c, 3), "tekst": orig, "mudel": m})
        pos += len(x) + 1
    tulem[lid] = read
json.dump(tulem, open(ALL / "kontroll.json", "w"), ensure_ascii=False, indent=1)
for lid, read in tulem.items():
    cs = sorted(r["cer"] for r in read)
    halvad = [r for r in read if r["cer"] > 0.25 and len(fold(r["tekst"])) >= 4]
    kesk = sum(cs) / len(cs)
    print(f"{lid:7} read {len(read):2} kesk {kesk:.3f} max {cs[-1]:.2f} >0.25: {len(halvad)}")
