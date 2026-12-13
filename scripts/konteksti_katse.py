#!/usr/bin/env python3
"""Konteksti suuruse katse (13.12.2026; välisülevaatuse ettepanek, kasutaja: „maksab katsetada").

Sama v8 mudel, sama juhis (KURRENT_INSTRUCTION_V7), sama käsikiri ja GT — ainult pildi ulatus muutub.
Valim: fin_kohtud holdout (89 kärbet, 4 dokumenti, mudel pole näinud), ainult lihtsad lehed: üks põhiregioon,
<add>-ita, ≥ 10 põhirida. Hinnatakse AINULT põhiteksti (veeris/<fw> välja nii GT-st kui väljundist).

Tingimused:
  A        ehitaja kärbe (nagu treeningus/evalis: põhitekst + veeris + lehenumber)
  A_mask   kõik põhiread ilma veerise/lehenumbrita (--riba: põhiteksti ristkülik; muidu polügoonivarjestus)
  B        pool lehte (põhiread kahes osas), varjestatud
  C10      10 järjestikust rida, varjestatud
  D5       5 rida, varjestatud
  E1       üks rida, varjestatud
  E1_natiiv  üks rida ilma allaskaleerimiseta (lahutusvõime mõju)
Kõik peale E1_natiiv skaleeritakse SAMA teguriga, mille fit_to_grid annab tingimusele A (muidu saaks väike
kärbe suurema lahutusvõime ja katse mõõdaks kaht asja korraga). Varjestus: ridade polügoonid laiendatud
~15 % rea kõrgusest — naaberridade tähed ei ulatu sisse.

  venv/bin/python -I scripts/konteksti_katse.py ehita [--riba]  # → data/konteksti_katse[_riba]/{plaan.json, pildid/}
  venv/bin/python -I scripts/konteksti_katse.py jooksuta [--endpoint URL] [--paralleel 4]  # jätkatav
  ~/.venvs/vutt-bench/bin/python scripts/konteksti_katse.py hinda   # → kokkuvote.md (edlib)
"""
import base64, collections, csv, glob, io, json, re, statistics, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, "scripts")
# Rasked impordid funktsioonides: `hinda` jookseb ~/.venvs/vutt-bench all (edlib; pyarrow-t ega PIL-i seal pole).
RIBA = "--riba" in sys.argv
# --riba: ristkülikriba baasjoonte järgi (ülal 0,8 reavahet, all 0,35), varjestuseta. Esimene versioon (polügooni-
# varjestus, data/konteksti_katse) lõikas alapikendused ära (Transkribuse polügoonid on x-kõrguse peal: lag → laa,
# by → 64) ja A_mask oli 16,7 % vs A 4,2 % — mõõtis varjestust, mitte konteksti (14.12).
O = Path("data/konteksti_katse_riba" if RIBA else "data/konteksti_katse")
FK = Path("data/fin_kohtud")
TING = ["A", "A_mask", "B", "C10", "D5", "E1", "E1_natiiv"]
MAX_TOK = {"A": 4096, "A_mask": 4096, "B": 4096, "C10": 1024, "D5": 512, "E1": 256, "E1_natiiv": 256}


def tykid(n, k):
    return [list(range(i, min(i + k, n))) for i in range(0, n, k)]


def ehita():
    import pyarrow.parquet as pq
    from PIL import Image, ImageDraw
    import fin_kohtud_gt as F
    from imaging import fit_to_grid
    Image.MAX_IMAGE_PIXELS = None
    hold = {Path(l.strip()).name for l in open(FK / "holdout.txt") if l.strip()}
    karbe = {r["pilt"]: r for r in csv.DictReader(open(FK / "karped.tsv", encoding="utf-8"), delimiter="\t")}
    (O / "pildid").mkdir(parents=True, exist_ok=True)
    plaan, valja = [], collections.Counter()
    for f in sorted(glob.glob("data/raw_xml/finnish_court/data/*.parquet")):
        for r in pq.read_table(f).to_pylist():
            olek, W, H, regs = F.loe(r["alto"])
            im = None
            for nimi, lregs, _ in F.lehed(regs):
                pilt = f"fin_kohtud_{r['filename']}_{nimi}.jpg"
                if pilt not in hold:
                    continue
                k = karbe[pilt]
                if int(k["add"]):
                    valja["add"] += 1; continue
                pohi = [x for x in lregs if x["tyyp"] in ("paragraph", "paragraph_2")]
                if len(pohi) != 1:
                    valja["mitu põhiregiooni"] += 1; continue
                read = pohi[0]["read"]
                if len(read) < 10:
                    valja["< 10 rida"] += 1; continue
                if im is None:
                    im = Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB")
                    if (im.width > im.height) != (W > H):
                        W, H = H, W
                    s = im.width / W
                a = Image.open(FK / "images" / pilt)
                tegur = fit_to_grid(a).width / a.width             # A skaala
                polyd = [[(x * s, y * s) for x, y in p] for _, p in read]
                korgus = statistics.median(max(y for _, y in p) - min(y for _, y in p) for p in polyd)
                pad = max(2, int(0.15 * korgus))
                x0, y0, x1, y1 = (int(k[c]) for c in ("x0", "y0", "x1", "y1"))
                paber = tuple(int(statistics.median(c)) for c in zip(*im.crop((x0, y0, x1, y1)).resize((64, 64)).getdata()))
                leht = {"pilt": pilt, "gt": [t for t, _ in read], "tegur": tegur, "tykid": {}}
                leht["tykid"]["A"] = [{"fail": str(FK / "images" / pilt), "read": list(range(len(read)))}]
                jaotus = {"A_mask": [list(range(len(read)))], "B": tykid(len(read), (len(read) + 1) // 2),
                          "C10": tykid(len(read), 10), "D5": tykid(len(read), 5), "E1": tykid(len(read), 1),
                          "E1_natiiv": tykid(len(read), 1)}
                alus = [y * s for y in pohi[0]["alus"]]
                vahe = statistics.median([b - a for a, b in zip(alus, alus[1:]) if b > a] or [korgus * 2])
                for ting, grupid in jaotus.items():
                    leht["tykid"][ting] = []
                    for gi, g in enumerate(grupid):
                        if RIBA:
                            pts = [p for i in g for p in polyd[i]]
                            bx0 = max(0, int(min(x for x, _ in pts)) - pad); bx1 = min(im.width, int(max(x for x, _ in pts)) + pad)
                            by0 = max(0, int(min(alus[i] for i in g) - 0.8 * vahe))
                            by1 = min(im.height, int(max(alus[i] for i in g) + 0.35 * vahe))
                            tk = im.crop((bx0, by0, bx1, by1))
                            if ting != "E1_natiiv":
                                tk = tk.resize((max(1, round(tk.width * tegur)), max(1, round(tk.height * tegur))), Image.LANCZOS)
                            fn = O / "pildid" / f"{Path(pilt).stem}__{ting}_{gi:03d}.png"
                            tk.save(fn)
                            leht["tykid"][ting].append({"fail": str(fn), "read": g})
                            continue
                        pts = [p for i in g for p in polyd[i]]
                        bx0 = max(0, int(min(x for x, _ in pts)) - pad); by0 = max(0, int(min(y for _, y in pts)) - pad)
                        bx1 = min(im.width, int(max(x for x, _ in pts)) + pad); by1 = min(im.height, int(max(y for _, y in pts)) + pad)
                        mask = Image.new("L", im.size, 0); d = ImageDraw.Draw(mask)
                        for i in g:
                            d.polygon(polyd[i], fill=255, outline=255, width=2 * pad)
                        tk = Image.composite(im, Image.new("RGB", im.size, paber), mask).crop((bx0, by0, bx1, by1))
                        if ting != "E1_natiiv":
                            tk = tk.resize((max(1, round(tk.width * tegur)), max(1, round(tk.height * tegur))), Image.LANCZOS)
                        fn = O / "pildid" / f"{Path(pilt).stem}__{ting}_{gi:03d}.png"
                        tk.save(fn)
                        leht["tykid"][ting].append({"fail": str(fn), "read": g})
                plaan.append(leht)
    (O / "plaan.json").write_text(json.dumps(plaan, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"lehti {len(plaan)}, välja {dict(valja)}")
    print("päringuid:", {t: sum(len(l["tykid"][t]) for l in plaan) for t in TING})


def uri(fail):
    from PIL import Image
    from imaging import fit_to_grid
    with Image.open(fail) as im:
        p = fit_to_grid(im.convert("RGB"), resample=Image.LANCZOS)
        b = io.BytesIO(); p.save(b, "PNG", optimize=False)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def jooksuta(endpoint, paralleel):
    from prompt import KURRENT_INSTRUCTION_V7
    plaan = json.loads((O / "plaan.json").read_text(encoding="utf-8"))
    out = O / "valjund.jsonl"
    tehtud = {json.loads(l)["fail"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    tood = [(t, tk["fail"]) for l in plaan for t in TING for tk in l["tykid"][t] if tk["fail"] + "|" + t not in tehtud]
    print(f"päringuid {len(tood)} (tehtud {len(tehtud)})", flush=True)

    def yks(too):
        t, fail = too
        keha = json.dumps({"model": "kurrent", "temperature": 0, "max_tokens": MAX_TOK[t],
                           "chat_template_kwargs": {"enable_thinking": False},
                           "messages": [{"role": "user", "content": [{"type": "text", "text": KURRENT_INSTRUCTION_V7},
                                                                     {"type": "image_url", "image_url": {"url": uri(fail)}}]}]}).encode()
        req = urllib.request.Request(f"{endpoint}/v1/chat/completions", data=keha, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=900) as r:
            v = json.loads(r.read())
        return {"fail": fail + "|" + t, "tekst": v["choices"][0]["message"]["content"],
                "tokens": v.get("usage", {}).get("completion_tokens")}

    with open(out, "a", encoding="utf-8") as f, ThreadPoolExecutor(paralleel) as pool:
        for i, rez in enumerate(pool.map(yks, tood), 1):
            f.write(json.dumps(rez, ensure_ascii=False) + "\n"); f.flush()
            if i % 100 == 0:
                print(f"  {i}/{len(tood)}", flush=True)


def norm(t):
    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S)
    t = re.sub(r"<m>.*?</m>|<fw>.*?</fw>", "", t, flags=re.S)
    t = re.sub(r"</?[a-z]+>", "", t).replace("ſ", "s")
    t = re.sub(r"[¬\-=⸗]\s*\n\s*", "", t)          # poolitus liidetakse (kõigis tingimustes ühtmoodi)
    return re.sub(r"\s+", " ", t).strip()


def lev(a, b):
    import edlib                     # ~/.venvs/vutt-bench (põhi-venv-is pole)
    return edlib.align(a, b)["editDistance"] if a or b else 0


def hinda():
    plaan = json.loads((O / "plaan.json").read_text(encoding="utf-8"))
    v = {}
    for l in open(O / "valjund.jsonl", encoding="utf-8"):
        x = json.loads(l); v[x["fail"]] = x["tekst"]
    rid = ["| tingimus | lehti | päringuid | korpuse CER | lehe mediaan | parem kui A / halvem |", "|---|---|---|---|---|---|"]
    tulem = {}
    for t in TING:
        vigu = marke = 0; lehe = []; n = 0
        for l in plaan:
            tk = l["tykid"][t]
            if not all(x["fail"] + "|" + t in v for x in tk):
                continue
            hyp = norm("\n".join(v[x["fail"] + "|" + t] for x in tk))
            gt = norm("\n".join(l["gt"]))
            e = lev(gt, hyp); vigu += e; marke += len(gt); lehe.append(e / len(gt)); n += len(tk)
            tulem.setdefault(l["pilt"], {})[t] = e / len(gt)
        if lehe:
            pa = sum(1 for p in tulem.values() if t in p and "A" in p and p[t] < p["A"] - 0.002)
            ha = sum(1 for p in tulem.values() if t in p and "A" in p and p[t] > p["A"] + 0.002)
            rid.append(f"| {t} | {len(lehe)} | {n} | {vigu / marke:.2%} | {statistics.median(lehe):.2%} | {pa} / {ha} |")
    md = ("# Konteksti suuruse katse — v8 (kurrent-20261207-Q8_0), fin_kohtud holdout\n\n"
          "Sama mudel, juhis, käsikiri, GT; ainult põhitekst (veeris/<fw> välja, poolitus liidetud). "
          "Skaala kõigil peale E1_natiiv = A skaala. Režiim: " + ("riba (baasjoonte järgi, varjestuseta)" if RIBA else "polügoonivarjestus") + ".\n\n" + "\n".join(rid) + "\n\n## Lehed\n\n| leht | "
          + " | ".join(TING) + " |\n|---|" + "---|" * len(TING) + "\n"
          + "\n".join(f"| {k} | " + " | ".join(f"{p.get(t, float('nan')):.1%}" for t in TING) + " |" for k, p in sorted(tulem.items())))
    (O / "kokkuvote.md").write_text(md, encoding="utf-8")
    print("\n".join(rid))


if __name__ == "__main__":
    k = sys.argv[1] if len(sys.argv) > 1 else ""
    a = sys.argv[2:]
    if k == "ehita":
        ehita()
    elif k == "jooksuta":
        ep = a[a.index("--endpoint") + 1] if "--endpoint" in a else "http://127.0.0.1:8081"
        pa = int(a[a.index("--paralleel") + 1]) if "--paralleel" in a else 4
        jooksuta(ep, pa)
    elif k == "hinda":
        hinda()
    else:
        sys.exit(__doc__)
