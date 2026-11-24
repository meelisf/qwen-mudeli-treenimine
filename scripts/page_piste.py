"""Üldine PAGE XML + pildid pistekontroll 8081 mudeliga: N lehte ühtlaselt, GT read lugemisjärjekorras.
  python3 scripts/page_piste.py <xml glob> <piltide juurkaust> <väljund> [N]
Pilt leitakse XML-i tüve järgi (sama nimi .jpg/.JPG/.png) juurkausta alt."""
import glob, os, re, sys
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "data/aa_kant")
import page_gt, klapi
from gt_read import gt_read
xs = sorted(glob.glob(sys.argv[1], recursive=True)); juur = Path(sys.argv[2]); O = Path(sys.argv[3])
N = int(sys.argv[4]) if len(sys.argv) > 4 else 6
(O / "ocr").mkdir(parents=True, exist_ok=True)
pildid = {p.stem: p for p in juur.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif")}
xs = [x for x in xs if Path(x).stem in pildid]
print(f"XML-e piltidega: {len(xs)}")
for x in xs[:: max(1, len(xs) // N)][:N]:
    s = open(x, encoding="utf-8").read()
    G = gt_read(s)
    M = [l for l in page_gt.ocr(pildid[Path(x).stem], O / "ocr").split("\n") if l.strip()]
    g, m = " ".join(G).replace("ſ", "s"), re.sub(r"</?(?:m|add|fw)>", "", " ".join(M)).replace("ſ", "s")
    print(f"{Path(x).stem[-28:]:28s} GT {len(G):3d} rida, mudel {len(M):3d}, CER {klapi.lev(m, g) / max(len(g), 1):.3f}, suhe {len(m) / max(len(g), 1):.2f}")
