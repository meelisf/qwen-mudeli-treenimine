#!/usr/bin/env python3
"""Transkribuse PAGE XML eksport → kurrendi GT allikas (üldine; 22.11.2026, Jõgeveri Iliase põhjal).

Ootab Rahvusarhiivi vastust (SEIS §6 p 17): nende vallakohtu GT tuleb tõenäoliselt samas vormis.
Teeb: read lugemisjärjekorras (ka RO-välised regioonid), ainult TextEquiv-iga read, \\r maha; pildid EXIF
järgi püsti; ainult olekud FINAL/DONE/GT (NEW/IN_PROGRESS = parandamata masinatuvastus → välja);
väljund <välja>/{metadata.csv, holdout.txt, images/}. Märgendeid PAGE-ist ei tule — kurrendi kuju
(¬, <m>, <add>) vajadusel juurde käsitsi/eraldi.

  python3 scripts/page_gt.py <eksport_kaust> --allikas ra_vallakohus --valja data/ra_vallakohus \\
      [--holdout-dok <dokumendi kaustanime osa>] [--holdout-n 3] [--jata <tüvi,tüvi>] [--kontroll]

--kontroll: loeb lehed tootmismudeliga (8081), annab CER-i lehe kaupa ja struktuurikontrolli (gt_puudu,
topelt — scripts/struktuur_kontroll.py) → <välja>/kontroll.tsv. Kahtlased lehed vaata pildi järgi ja
jäta --jata-ga välja (Jõgever: pooleli FINAL-leht, sama lehe teine foto).
"""
import base64, csv, io, json, random, re, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageOps

Q = Path(__file__).resolve().parents[1]
OK_OLEKUD = {"FINAL", "DONE", "GT"}


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def read(xmlf):
    s = open(xmlf, encoding="utf-8").read(); ns = {"p": re.search(r'xmlns="([^"]+)"', s).group(1)}
    r = ET.fromstring(s)
    ro = [x.get("regionRef") for x in r.findall(".//p:ReadingOrder//p:RegionRefIndexed", ns)]
    regs = {g.get("id"): g for g in r.findall(".//p:TextRegion", ns)}
    out = []
    for rid in [x for x in ro if x in regs] + [x for x in regs if x not in ro]:
        for tl in regs[rid].findall("p:TextLine", ns):
            u = tl.find("p:TextEquiv/p:Unicode", ns)
            t = re.sub(r"\s+", " ", (u.text or "").replace("\r", "")).strip() if u is not None else ""
            if t:
                out.append(t)
    m = re.search(r'TranskribusMetadata[^>]*status="([A-Z_]+)"', s)
    return out, (m.group(1) if m else None)


def ocr(p, kaust):
    o = kaust / (p.stem + ".txt")
    if o.exists():
        return o.read_text()
    sys.path.insert(0, str(Q / "scripts"))
    from imaging import fit_to_grid
    from prompt import KURRENT_INSTRUCTION_V5
    buf = io.BytesIO(); fit_to_grid(Image.open(p).convert("RGB")).save(buf, "PNG")
    keha = json.dumps({"model": "vutt", "messages": [{"role": "user", "content": [
        {"type": "text", "text": KURRENT_INSTRUCTION_V5},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}}]}],
        "max_tokens": 4096, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    v = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8081/v1/chat/completions", data=keha,
                 headers={"Content-Type": "application/json"}), timeout=900))
    t = re.sub(r"<think>.*?</think>", "", v["choices"][0]["message"]["content"], flags=re.S).strip()
    o.write_text(t + "\n"); return t


def main():
    eksport = Path(sys.argv[1]); allikas = arg("--allikas"); valja = Path(arg("--valja"))
    jata = set((arg("--jata", "") or "").split(",")) - {""}
    (valja / "images").mkdir(parents=True, exist_ok=True)
    read_, vahele = [], []
    for x in sorted(eksport.rglob("page/*.xml")):
        dok = x.parent.parent
        G, olek = read(x)
        if x.stem in jata:
            vahele.append((x.stem, "--jata")); continue
        if olek not in OK_OLEKUD:
            vahele.append((x.stem, f"olek {olek}")); continue
        if not G:
            vahele.append((x.stem, "ridu pole")); continue
        jpg = next((dok / (x.stem + e) for e in (".jpg", ".jpeg", ".png", ".tif", ".JPG") if (dok / (x.stem + e)).exists()), None)
        if jpg is None:
            vahele.append((x.stem, "pilt puudub")); continue
        nimi = re.sub(r"[^\w.-]", "_", f"{allikas}_{dok.name}_{x.stem}") + ".jpg"
        d = valja / "images" / nimi
        if not d.exists():
            ImageOps.exif_transpose(Image.open(jpg)).convert("RGB").save(d, quality=92)
        read_.append([f"images/{nimi}", "\n".join(G), allikas, dok.name])
    with open(valja / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"]); w.writerows(r[:3] for r in read_)
    if arg("--holdout-dok"):
        ho = sorted(r[0].split("/")[1] for r in read_ if arg("--holdout-dok") in r[3])
    else:
        ho = sorted(random.Random(3407).sample([r[0].split("/")[1] for r in read_], min(int(arg("--holdout-n", 3)), len(read_))))
    (valja / "holdout.txt").write_text(f"# {allikas} holdout (page_gt.py)\n" + "".join(x + "\n" for x in ho))
    print(f"lehti {len(read_)}, ridu {sum(r[1].count(chr(10)) + 1 for r in read_)}, holdout {len(ho)}, vahele {len(vahele)}")
    for v in vahele[:15]:
        print("  vahele", v)
    if "--kontroll" in sys.argv:
        sys.path.insert(0, str(Q / "scripts")); sys.path.insert(0, str(Q / "data" / "aa_kant"))
        import struktuur_kontroll as K, klapi
        ok = valja / "ocr"; ok.mkdir(exist_ok=True)
        with open(valja / "kontroll.tsv", "w", encoding="utf-8") as f:
            f.write("pilt\tgt_ridu\tmudeli_ridu\tcer\tleiud\n")
            cs = []
            for r in read_:
                M = [l for l in ocr(valja / r[0], ok).split("\n") if l.strip()]
                G = r[1].split("\n")
                c = klapi.lev(" ".join(M), " ".join(G)) / max(len(" ".join(G)), 1); cs.append(c)
                k = K.kontroll("\n".join(re.sub(r"^\d+\.?\s+", "", g) for g in G),
                               "\n".join(l for l in M if not re.fullmatch(r"\s*\d+\.?\s*", l)))
                le = [f"{t}: {d}" for t, d in (k[0] if k else []) if t in ("gt_puudu", "topelt")]
                f.write(f"{r[0]}\t{len(G)}\t{len(M)}\t{c:.3f}\t{' ‖ '.join(le)}\n")
        cs.sort(); print(f"kontroll: CER mediaan {cs[len(cs) // 2]:.3f}, vt {valja / 'kontroll.tsv'} (sorteeri cer ja leiud järgi)")


if __name__ == "__main__":
    main()
