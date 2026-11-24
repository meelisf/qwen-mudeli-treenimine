"""SBB (Berliini Riigiraamatukogu) eScriptoriumi PAGE + IIIF pildid: pistekontroll 8081 mudeliga.
  python3 scripts/sbb_piste.py <PAGE-failide glob> <väljund> [N]
Pilt: https://content.staatsbibliothek-berlin.de/dc/PPN<ppn>-<lk 8 kohta>/full/full/0/default.jpg
(PPN = kausta nimi; lk = XML-faili nimi). ſ → s; toimetaja nurksulud loetakse eraldi."""
import glob, re, sys, urllib.request, unicodedata
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "data/aa_kant")
import page_gt, klapi
xs = sorted(glob.glob(sys.argv[1], recursive=True)); O = Path(sys.argv[2]); (O / "ocr").mkdir(parents=True, exist_ok=True)
N = int(sys.argv[3]) if len(sys.argv) > 3 else 5
xs = [x for x in xs if re.fullmatch(r"\d{8}\.xml", Path(x).name)]
valik = [x for x in xs[:: max(1, len(xs) // (N * 2))]]
tehtud = 0
for x in valik:
    s = open(x, encoding="utf-8").read()
    G = [re.findall(r"<Unicode>(.*?)</Unicode>", l, re.S)[-1].strip() for l in re.findall(r"<TextLine\b.*?</TextLine>", s, re.S)
         if re.findall(r"<Unicode>(.*?)</Unicode>", l, re.S)]
    G = [g for g in G if g]
    if len(G) < 5:
        continue
    ppn = next(p for p in Path(x).parts if re.fullmatch(r"\d{8,10}X?", p))
    img = O / f"{ppn}_{Path(x).stem}.jpg"
    if not img.exists():
        img.write_bytes(urllib.request.urlopen(f"https://content.staatsbibliothek-berlin.de/dc/PPN{ppn}-{Path(x).stem}/full/full/0/default.jpg", timeout=60).read())
    M = [l for l in page_gt.ocr(img, O / "ocr").split("\n") if l.strip()]
    norm = lambda t: unicodedata.normalize("NFC", t.replace("ſ", "s"))
    g, m = norm(" ".join(G)), norm(re.sub(r"</?(?:m|add|fw)>", "", " ".join(M)))
    print(f"{img.name:28s} GT {len(G):3d} rida, mudel {len(M):3d}, CER {klapi.lev(m, g) / max(len(g), 1):.3f}, suhe {len(m) / max(len(g), 1):.2f}")
    tehtud += 1
    if tehtud >= N:
        break
