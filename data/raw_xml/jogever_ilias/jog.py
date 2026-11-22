"""Jõgeveri Ilias (Transkribus eksport 906943): PAGE → read, pildid EXIF järgi püsti, mudeli lugem, võrdlus."""
import base64, glob, io, json, re, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageOps
ALL = Path(__file__).resolve().parent
Q = ALL.parents[2]
sys.path.insert(0, str(Q / "scripts")); sys.path.insert(0, str(Q / "data" / "aa_kant"))
from imaging import fit_to_grid
from prompt import KURRENT_INSTRUCTION_V5
import klapi
SRCS = sorted(d for d in ALL.glob("9*/*") if (d / "page").is_dir())   # kõik laulud (906943 = 1. laul …)
SRC = SRCS[0]
(ALL / "lehed").mkdir(exist_ok=True); (ALL / "ocr").mkdir(exist_ok=True)


def read(xmlf):
    s = open(xmlf, encoding="utf-8").read(); ns = {"p": re.search(r'xmlns="([^"]+)"', s).group(1)}
    r = ET.fromstring(s); out = []
    ro = [x.get("regionRef") for x in r.findall(".//p:ReadingOrder//p:RegionRefIndexed", ns)]
    regs = {g.get("id"): g for g in r.findall(".//p:TextRegion", ns)}
    jarj = [x for x in ro if x in regs] + [x for x in regs if x not in ro]   # RO-väline regioon ka (lk 6 „20. Lubage…")
    for rid in jarj:
        g = regs.get(rid)
        if g is None: continue
        for tl in g.findall("p:TextLine", ns):
            u = tl.find("p:TextEquiv/p:Unicode", ns)
            if u is not None and (u.text or "").strip():
                out.append(u.text.rstrip())
    return out


def ocr(p):
    o = ALL / "ocr" / (p.stem + ".txt")
    if o.exists(): return o.read_text()
    buf = io.BytesIO(); fit_to_grid(Image.open(p).convert("RGB")).save(buf, "PNG")
    keha = json.dumps({"model": "vutt", "messages": [{"role": "user", "content": [
        {"type": "text", "text": KURRENT_INSTRUCTION_V5},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}}]}],
        "max_tokens": 4096, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    v = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8081/v1/chat/completions", data=keha,
                 headers={"Content-Type": "application/json"}), timeout=900))
    t = re.sub(r"<think>.*?</think>", "", v["choices"][0]["message"]["content"], flags=re.S).strip()
    o.write_text(t + "\n"); return t


tul = []
for x in sorted(x for SRC in SRCS for x in (SRC / "page").glob("*.xml")):
    SRC = x.parent.parent
    G = read(x)
    if not G: continue
    jpg = SRC / (x.stem + ".jpg"); p = ALL / "lehed" / (x.stem + ".jpg")
    if not p.exists():
        ImageOps.exif_transpose(Image.open(jpg)).convert("RGB").save(p, quality=92)
    M = [l for l in ocr(p).split("\n") if l.strip()]
    g = " ".join(G); m = " ".join(M)
    c = klapi.lev(m, g) / max(len(g), 1)
    tul.append((x.stem, len(G), len(M), round(c, 3)))
    print(x.stem, len(G), len(M), f"{c:.3f}", flush=True)
cs = sorted(t[3] for t in tul)
print("mediaan CER (mudel vs GT)", cs[len(cs) // 2], "lehti", len(cs))
