"""mkn-kurrent-gt (Herrnhuti Gemein-Nachrichten): PAGE + SLUB originaalpilt METS-ist → pistekontroll 8081."""
import glob, re, sys, urllib.request
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "data/aa_kant")
import page_gt, klapi
from gt_read import gt_read
O = Path("data/piste_mkn"); (O / "ocr").mkdir(parents=True, exist_ok=True)
xs = sorted(glob.glob("data/raw_xml/mkn-kurrent-gt/data/*/GT-PAGE/*.xml"))
for x in xs[:: len(xs) // 7][:7]:
    d = Path(x).parent.parent; nr = Path(x).stem
    mets = (d / "mets.xml").read_text(encoding="utf-8")
    url = next(u for u in re.findall(r'xlink:href="(https://digital\.slub[^"]*)"', mets) if f"/{nr}.tif.original.jpg" in u)
    p = O / f"{d.name}_{nr}.jpg"
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(url, timeout=120).read())
    s = open(x, encoding="utf-8").read()
    G = gt_read(s)
    M = [l for l in page_gt.ocr(p, O / "ocr").split("\n") if l.strip()]
    g, m = " ".join(G).replace("ſ", "s"), re.sub(r"</?(?:m|add|fw)>", "", " ".join(M))
    print(f"{p.stem[-26:]:26s} GT {len(G):3d} rida, mudel {len(M):3d}, CER {klapi.lev(m, g) / max(len(g), 1):.3f}, suhe {len(m) / max(len(g), 1):.2f}")
