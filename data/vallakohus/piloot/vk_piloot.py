"""Vallakohtute piloot (22.11): kas meie kurrendimudel loeb eestikeelset 19. saj protokolli ja kas
ühistranskribeerimise tekst (ra.ee/vallakohtud, reavahetusteta) joondub segu-GT-ks.
  ../../venv/bin/python vk_piloot.py  (kaustas data/vallakohus/piloot)
"""
import base64, io, json, re, sys, urllib.request
from pathlib import Path
from PIL import Image
ALL = Path(__file__).resolve().parent
sys.path.insert(0, str(ALL.parents[2] / "scripts")); sys.path.insert(0, str(ALL.parents[1] / "aa_kant"))
from imaging import fit_to_grid
from prompt import KURRENT_INSTRUCTION_V5
import klapi

(ALL / "lehed").mkdir(exist_ok=True); (ALL / "ocr").mkdir(exist_ok=True)
lehed = []
for f in sorted((ALL / "kaadrid").glob("*.jpg")):
    im = Image.open(f).convert("RGB"); W, H = im.size
    k = int(f.stem[-2:])
    for pool, box in (("a", (0, 0, W // 2, H)), ("b", (W // 2, 0, W, H))):
        p = ALL / "lehed" / f"k{k:02d}{pool}.png"
        if not p.exists():
            im.crop(box).save(p)
        lehed.append(p)


def ocr(p):
    o = ALL / "ocr" / (p.stem + ".txt")
    if o.exists():
        return o.read_text()
    buf = io.BytesIO(); fit_to_grid(Image.open(p).convert("RGB")).save(buf, "PNG")
    keha = json.dumps({"model": "vutt", "messages": [{"role": "user", "content": [
        {"type": "text", "text": KURRENT_INSTRUCTION_V5},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}}]}],
        "max_tokens": 4096, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    v = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8081/v1/chat/completions", data=keha,
                 headers={"Content-Type": "application/json"}), timeout=900))
    t = re.sub(r"<think>.*?</think>", "", v["choices"][0]["message"]["content"], flags=re.S).strip()
    o.write_text(t + "\n"); return t


toores = {p.stem: ocr(p) for p in lehed}
# transkriptsioon: kirjed kaadri järjekorras; HTML-is tekst kahekordne → esimene pool
kirjed = json.load(open(ALL / "eaa2779_1_4.json"))
def puhas(raw):
    t = re.sub(r"\s*\|\s*", " ", raw).strip()
    h = len(t) // 2
    if t[:h].strip() == t[h:].strip(): t = t[:h]
    return re.sub(r"\s+", " ", t).strip()
R = " ".join(puhas(k["raw"]) for k in sorted(kirjed, key=lambda x: x["id"]))
(ALL / "transkriptsioon.txt").write_text(R + "\n")
# iga lehe toorread → HW joondus kogu raamatu transkriptsiooniga, lehe CER (vrd-vorm)
print(f"transkriptsioon {len(R)} märki")
for p in lehed:
    t = toores[p.stem]; P = re.sub(r"[-¬⸗]\n", "", t).replace("\n", " ")
    P = re.sub(r"<[^>]+>", "", P)
    if len(P) < 40:
        print(p.stem, "lühike/tühi:", t[:60].replace("\n", " | ")); continue
    k, ed = klapi.kaart(P, R)
    seg = R[k[0]:k[len(P)]]
    cer = klapi.lev(P, seg) / max(len(P), 1)
    print(f"{p.stem}: ridu {t.count(chr(10)) + 1:3}, märke {len(P):5}, CER vs transkr {cer:.3f}")
