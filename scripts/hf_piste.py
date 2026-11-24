"""HF andmestiku pistekontroll tootmismudeliga (8081): N lehte eri kohtadest → CER, ridade arv, pikkuse suhe."""
import json, re, sys, urllib.request
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "data/aa_kant")
import page_gt, klapi
ds, valja = sys.argv[1], Path(sys.argv[2]); valja.mkdir(parents=True, exist_ok=True); (valja / "ocr").mkdir(exist_ok=True)
tekstiveerg = sys.argv[3] if len(sys.argv) > 3 else "text"
info = json.load(urllib.request.urlopen(f"https://datasets-server.huggingface.co/size?dataset={ds}"))
n = info["size"]["dataset"]["num_rows"]
for off in [int(n * k / 6) for k in range(6)]:
    d = json.load(urllib.request.urlopen(f"https://datasets-server.huggingface.co/rows?dataset={ds}&config=default&split=train&offset={off}&length=1"))
    r = d["rows"][0]["row"]
    p = valja / f"{off:06d}.jpg"
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(r["image"]["src"]).read())
    G = [l for l in r[tekstiveerg].split("\n") if l.strip()]
    M = [l for l in page_gt.ocr(p, valja / "ocr").split("\n") if l.strip()]
    g, m = " ".join(G), re.sub(r"</?(?:m|add|fw)>", "", " ".join(M))
    print(f"{off:6d} {r.get('doc_id', '')[:30]:30s} GT {len(G):3d} rida, mudel {len(M):3d}, CER {klapi.lev(m, g) / max(len(g), 1):.3f}, suhe {len(m) / max(len(g), 1):.2f}")
