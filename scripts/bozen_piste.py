"""Bozen (READ ICFHR2016) pistekontroll 8081 mudeliga: 6 lehte, GT read PAGE XML-ist, ū → u (u-kaar)."""
import glob, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "data/aa_kant")
import page_gt, klapi
B = Path("data/raw_xml/read_bozen/Train-And-Val-ICFHR-2016/PublicData")
O = Path("data/piste_bozen"); (O / "ocr").mkdir(parents=True, exist_ok=True)
xmls = sorted(glob.glob(str(B / "*/page/*.xml")))
xmls = [x for x in xmls if (Path(x).parent.parent / "Images" / (Path(x).stem + ".JPG")).exists()]
norm = lambda t: unicodedata.normalize("NFC", unicodedata.normalize("NFD", t).replace("ū", "u"))
for x in xmls[:: max(1, len(xmls) // 6)][:6]:
    s = open(x, encoding="utf-8").read()
    G = [norm(re.findall(r"<Unicode>(.*?)</Unicode>", l, re.S)[-1]).strip()
         for l in re.findall(r"<TextLine\b.*?</TextLine>", s, re.S) if re.findall(r"<Unicode>(.*?)</Unicode>", l, re.S)]
    G = [g for g in G if g]
    img = Path(x).parent.parent / "Images" / (Path(x).stem + ".JPG")
    M = [l for l in page_gt.ocr(img, O / "ocr").split("\n") if l.strip()]
    g, m = " ".join(G), norm(re.sub(r"</?(?:m|add|fw)>", "", " ".join(M)))
    print(f"{img.name:16s} GT {len(G):3d} rida, mudel {len(M):3d}, CER {klapi.lev(m, g) / max(len(g), 1):.3f}, suhe {len(m) / max(len(g), 1):.2f}")
