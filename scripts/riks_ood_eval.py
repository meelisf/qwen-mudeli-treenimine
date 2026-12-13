#!/usr/bin/env python3
"""
Riksarkiveti out-of-domain reakomplekt (HF `Riksarkivet/eval_htr_out_of_domain_lines`) meie kurrendimudelil.

Eesmärk: võrrelda meie lehemudelit Riksarkiveti avaldatud CER-iga (mudel `trocr-base-handwritten-hist-swe-2`
ehk Swedish Lion Libre, kaardi tabel „Out-of-Domain Test Data"). Arhiivid ei ole kummagi treeningus
(meie v8 kontrollitud köite tunnuste järgi 13.12.2026).

Tingimused, et võrdlus oleks aus ja korratav:
- juhis = tootmise `KURRENT_INSTRUCTION_V7` MUUTMATA (mudel „karbist", nagu nende tabel);
- pilt = sama ettevalmistus mis `eval_kurrent.py`-s (fit_to_grid, LANCZOS, PNG), temperature 0;
- väljund: `<m>/<add>/<fw>` märgendid maha (sisu alles), reavahetused → tühik (GT on üks rida);
- CER = Levenshtein / GT pikkus, arhiivi kohta KORPUSE tasemel (Σ vigu / Σ märke), nagu
  `evaluate`/jiwer arvutab. Lisaks rea mediaan ja normaliseeritud variant (`textmetrics.normaliseeri`:
  kirjavahemärgid, tühikud ja suurtähed maha) — see EI ole nende numbriga võrreldav, ainult vihje.

Kasutus (LOSS, repo juurest; tootmisserver llama-server-hand :8081 jagab koormust teenusega):
    venv/bin/python scripts/riks_ood_eval.py --endpoint http://127.0.0.1:8081 [--parallel 3] [--limit N]
    venv/bin/python scripts/riks_ood_eval.py --kokkuvote     # ainult tabel olemasolevast jsonl-ist

Väljund: data/riks_ood/<silt>/valjund.jsonl (jätkatav: tehtud read jäetakse vahele) + kokkuvote.md
"""
import argparse
import base64
import glob
import io
import json
import os
import re
import statistics
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import editdistance
import pyarrow.parquet as pq
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from imaging import MAX_PIXELS, fit_to_grid  # noqa: E402
from prompt import KURRENT_INSTRUCTION_V7  # noqa: E402
from textmetrics import normaliseeri, strip_output  # noqa: E402

RAW = Path("data/riks_ood/raw")
MARGENDID = re.compile(r"</?(?:m|add|fw)>")

# Riksarkiveti avaldatud CER (mudelikaart, „Out-of-Domain Test Data", vaadatud 13.12.2026)
RIKS_CER = {
    "1792_R0002231": 0.0250, "1794-1795_A0068546": 0.0303, "1775-1786_A0068551": 0.0543,
    "1841_Z0000017": 0.0555, "1690_A0066756": 0.0611, "1716_A0017151": 0.0650,
    "1824_H0000743": 0.0674, "1699-1700_C0113233": 0.0691, "1845-1857_B0000011": 0.0706,
    "1812_A0069332": 0.0793, "1659-1674_R0000568": 0.0886, "1755-1756_C0112394": 0.0918,
    "1723_H0000374": 0.1140, "1887-1892_A0002409": 0.1297, "1679_R0002397": 0.1422,
    "1800_C0101725": 0.1767, "1871_K0017448": 0.1945, "1654_R0001308": 0.2179,
}


def ridu():
    """(võti, arhiiv, pildibaidid, GT) kõigist parquet-failidest, stabiilses järjekorras."""
    for f in sorted(glob.glob(str(RAW / "*.parquet"))):
        arhiiv = Path(f).name.replace("_eval_lines_1.parquet", "")
        t = pq.read_table(f)
        for i, r in enumerate(t.to_pylist()):
            yield f"{arhiiv}#{i:04d}", arhiiv, r["image"]["bytes"], r["transcription"]


def data_uri(baidid: bytes) -> str:
    with Image.open(io.BytesIO(baidid)) as im:
        pilt = fit_to_grid(im.convert("RGB"), budget=MAX_PIXELS, resample=Image.LANCZOS)
        buf = io.BytesIO()
        pilt.save(buf, "PNG", optimize=False)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


KEELEVIHJE = "\n\nThe text in this image is Swedish (early modern Swedish orthography). Do not read it as German."
PROMPT = KURRENT_INSTRUCTION_V7


def paring(endpoint: str, baidid: bytes) -> str:
    keha = json.dumps({
        "model": "kurrent",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": data_uri(baidid)}},
        ]}],
        "max_tokens": 512,          # üks rida; pikem väljund = hallutsinatsioon, lõigatakse
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode("utf-8")
    req = urllib.request.Request(f"{endpoint}/v1/chat/completions", data=keha,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        v = json.loads(r.read())
    return strip_output(v["choices"][0]["message"]["content"])


def uhele_reale(valjund: str) -> str:
    return re.sub(r"\s+", " ", MARGENDID.sub("", valjund)).strip()


def kokkuvote(jsonl: Path) -> str:
    rows = [json.loads(x) for x in jsonl.read_text(encoding="utf-8").splitlines() if x.strip()]
    arh = {}
    for r in rows:
        arh.setdefault(r["arhiiv"], []).append(r)
    out = ["| Arhiiv | Ridu | Riksarkivet CER | Meie CER | Meie rea mediaan | Meie norm. CER | Mitmerealisi |",
           "|---|---|---|---|---|---|---|"]
    kokku_v = kokku_n = 0
    for a in sorted(arh, key=lambda a: RIKS_CER.get(a, 9)):
        xs = arh[a]
        n = sum(len(x["gt"]) for x in xs)
        v = sum(editdistance.eval(x["gt"], x["hyp"]) for x in xs)
        nn = sum(len(normaliseeri(x["gt"])) for x in xs) or 1
        nv = sum(editdistance.eval(normaliseeri(x["gt"]), normaliseeri(x["hyp"])) for x in xs)
        med = statistics.median(editdistance.eval(x["gt"], x["hyp"]) / max(len(x["gt"]), 1) for x in xs)
        mitu = sum(x["ridu_valjundis"] > 1 for x in xs)
        rk = f"{RIKS_CER[a]*100:.2f} %" if a in RIKS_CER else "— (tabelis pole)"
        out.append(f"| {a} | {len(xs)} | {rk} | {v/n*100:.2f} % | {med*100:.2f} % | {nv/nn*100:.2f} % | {mitu} |")
        if a in RIKS_CER:
            kokku_v += v; kokku_n += n
    if kokku_n:
        out.append(f"\nMeie CER kokku (18 tabeli arhiivi, korpuse tasemel): {kokku_v/kokku_n*100:.2f} %; "
                   f"Riksarkiveti 18 arhiivi lihtkeskmine {statistics.mean(RIKS_CER.values())*100:.2f} %, "
                   f"meie lihtkeskmine "
                   f"{statistics.mean(sum(editdistance.eval(x['gt'], x['hyp']) for x in arh[a]) / sum(len(x['gt']) for x in arh[a]) for a in RIKS_CER if a in arh)*100:.2f} %")
    out.append(f"\nRidu kokku: {len(rows)}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", default="http://127.0.0.1:8081")
    ap.add_argument("--silt", default="kurrent-20261207-Q8_0")
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--kokkuvote", action="store_true")
    ap.add_argument("--keelevihje", action="store_true", help="lisa juhise lõppu KEELEVIHJE (katse 13.12)")
    ap.add_argument("--arhiivid", help="komaga eraldatud arhiivid (nt 1824_H0000743); vaikimisi kõik")
    a = ap.parse_args()
    global PROMPT
    if a.keelevihje:
        PROMPT = KURRENT_INSTRUCTION_V7 + KEELEVIHJE
    valik = set(a.arhiivid.split(",")) if a.arhiivid else None

    valja = Path("data/riks_ood") / a.silt
    valja.mkdir(parents=True, exist_ok=True)
    jsonl = valja / "valjund.jsonl"
    if not a.kokkuvote:
        tehtud = set()
        if jsonl.exists():
            tehtud = {json.loads(x)["voti"] for x in jsonl.read_text(encoding="utf-8").splitlines() if x.strip()}
        too = [r for r in ridu() if r[0] not in tehtud and (valik is None or r[1] in valik)]
        if a.limit:
            too = too[:a.limit]
        print(f"tehtud {len(tehtud)}, ees {len(too)}", flush=True)
        lukk = threading.Lock()
        algus = time.time()
        loendur = [0]

        def tee(r):
            voti, arhiiv, baidid, gt = r
            for katse in range(3):
                try:
                    toores = paring(a.endpoint, baidid)
                    break
                except Exception as e:  # noqa: BLE001
                    if katse == 2:
                        print(f"VIGA {voti}: {e}", flush=True)
                        return
                    time.sleep(5)
            kirje = {"voti": voti, "arhiiv": arhiiv, "gt": gt.strip(), "hyp": uhele_reale(toores),
                     "toores": toores, "ridu_valjundis": len([x for x in toores.splitlines() if x.strip()])}
            with lukk:
                with open(jsonl, "a", encoding="utf-8") as f:
                    f.write(json.dumps(kirje, ensure_ascii=False) + "\n")
                loendur[0] += 1
                if loendur[0] % 200 == 0:
                    k = (time.time() - algus) / loendur[0]
                    print(f"{loendur[0]}/{len(too)}  {k:.2f} s/rida, jäänud ~{k*(len(too)-loendur[0])/60:.0f} min",
                          flush=True)

        with ThreadPoolExecutor(a.parallel) as ex:
            list(ex.map(tee, too))
    tabel = kokkuvote(jsonl)
    (valja / "kokkuvote.md").write_text(tabel + "\n", encoding="utf-8")
    print(tabel)


if __name__ == "__main__":
    main()
