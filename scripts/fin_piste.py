"""SSamDav/finnish-court-records-sub500: ühelehelised pildid (imageWidth < 3500), olek GT → pistekontroll 8081."""
import json, re, sys, urllib.request
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "data/aa_kant")
import page_gt, klapi
O = Path("data/piste_finnish"); (O / "ocr").mkdir(parents=True, exist_ok=True)
DS = "SSamDav/finnish-court-records-sub500"
tehtud = 0
for off in range(0, 500, 23):
    d = json.load(urllib.request.urlopen(f"https://datasets-server.huggingface.co/rows?dataset={DS}&config=default&split=train&offset={off}&length=1", timeout=60))
    r = d["rows"][0]["row"]; x = r["alto"]
    W = int(re.findall(r'imageWidth="(\d+)"', x)[0]); st = re.findall(r'status="(\w+)"', x)
    if W >= 3500 or st[:1] != ["GT"]:
        continue
    G = [re.findall(r"<Unicode>(.*?)</Unicode>", l, re.S)[-1].strip() for l in re.findall(r"<TextLine\b.*?</TextLine>", x, re.S)
         if re.findall(r"<Unicode>(.*?)</Unicode>", l, re.S)]
    G = [g for g in G if g]
    p = O / f"{r['filename']}.jpg"
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(r["image"]["src"], timeout=120).read())
    M = [l for l in page_gt.ocr(p, O / "ocr").split("\n") if l.strip()]
    g, m = " ".join(G), re.sub(r"</?(?:m|add|fw)>", "", " ".join(M))
    print(f"{r['filename'][:30]:30s} GT {len(G):3d} rida, mudel {len(M):3d}, CER {klapi.lev(m, g) / max(len(g), 1):.3f}, suhe {len(m) / max(len(g), 1):.2f}")
    tehtud += 1
    if tehtud >= 6:
        break
