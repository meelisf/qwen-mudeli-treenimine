#!/usr/bin/env python3
"""Sama käe näite katse (14.12.2026; välisülevaatuse „in-context learning" hüpotees, kasutaja: „teeme katsed ära").

Küsimus: kas v8 loeb lehte paremini, kui talle näidata enne SAMA kirjutaja teist lehte koos õige tekstiga?
Treeningut ei ole — v8 pole kahe lehega päringut kunagi näinud, seega negatiivne tulemus ei välista
näitega treeningut (v10 kandidaat), positiivne oleks kohe VUTT-is kasutatav.

Valim: fin_kohtud holdout (89 lk, 3 dokumenti = 3 kirjutajat; mudel pole näinud), ehitaja kärped (nagu eval).
Tingimused (sama juhis KURRENT_INSTRUCTION_V7, temperature 0):
  A          üks leht (baas, samas jooksus)
  ICL_sama   kasutaja: juhis + eelmine leht samast dokumendist → assistent: selle GT → kasutaja: juhis + leht
             (dokumendi esimesel lehel näiteks järgmine leht)
  ICL_muu    sama kuju, näide TEISEST dokumendist (teine kirjutaja) — eristab „sama käsi" ja „kahe lehe vorming"
Hinnang: põhitekst (nagu konteksti_katse: <m>/<fw> välja, poolitus liidetud) JA täistekst (märgendid maha,
veerise sisu alles — näitab, kas veeris jääb lugemata).

  venv/bin/python -I scripts/konteksti_icl.py jooksuta [--endpoint URL] [--paralleel 3]   # jätkatav
  ~/.venvs/vutt-bench/bin/python scripts/konteksti_icl.py hinda   # → data/konteksti_icl/kokkuvote.md
"""
import csv, json, re, statistics, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, "scripts")
O = Path("data/konteksti_icl")
FK = Path("data/fin_kohtud")
TING = ["A", "ICL_sama", "ICL_muu"]


def valim():
    csv.field_size_limit(10**9)
    hold = [Path(l.strip()).name for l in open(FK / "holdout.txt") if l.strip()]
    gt = {Path(r["failinimi"]).name: r["transkriptsioon"]
          for r in csv.DictReader(open("data/kurrent_v9/metadata.csv", encoding="utf-8")) if r["allikas"] == "fin_kohtud"}
    def voti(p):
        m = re.match(r"fin_kohtud_(.+)_(\d+)_([ab])\.jpg$", p)
        return m.group(1), int(m.group(2)), m.group(3)
    dok = {}
    for p in sorted(hold, key=voti):
        dok.setdefault(voti(p)[0], []).append(p)
    dokid = sorted(dok)
    lehed = []
    for di, d in enumerate(dokid):
        teine = dok[dokid[(di + 1) % len(dokid)]]
        for i, p in enumerate(dok[d]):
            sama = dok[d][i - 1] if i > 0 else dok[d][1]
            muu = teine[i % len(teine)]
            lehed.append({"pilt": p, "dok": d, "gt": gt[p], "naide": {"ICL_sama": sama, "ICL_muu": muu}})
    return lehed, gt


def jooksuta(endpoint, paralleel):
    from prompt import KURRENT_INSTRUCTION_V7 as J
    from konteksti_katse import uri
    lehed, gt = valim()
    O.mkdir(parents=True, exist_ok=True)
    out = O / "valjund.jsonl"
    tehtud = {json.loads(l)["voti"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    tood = [(l, t) for l in lehed for t in TING if f"{l['pilt']}|{t}" not in tehtud]
    print(f"päringuid {len(tood)} (tehtud {len(tehtud)})", flush=True)

    def kasutaja(p):
        return {"role": "user", "content": [{"type": "text", "text": J},
                                            {"type": "image_url", "image_url": {"url": uri(FK / "images" / p)}}]}

    def yks(too):
        l, t = too
        msg = [kasutaja(l["pilt"])]
        if t != "A":
            n = l["naide"][t]
            msg = [kasutaja(n), {"role": "assistant", "content": gt[n]}] + msg
        keha = json.dumps({"model": "kurrent", "temperature": 0, "max_tokens": 4096,
                           "chat_template_kwargs": {"enable_thinking": False}, "messages": msg}).encode()
        req = urllib.request.Request(f"{endpoint}/v1/chat/completions", data=keha, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                v = json.loads(r.read())
        except urllib.error.HTTPError as e:
            return {"voti": f"{l['pilt']}|{t}", "viga": e.read().decode()[:500]}
        u = v.get("usage", {})
        return {"voti": f"{l['pilt']}|{t}", "tekst": v["choices"][0]["message"]["content"],
                "prompt_tokens": u.get("prompt_tokens"), "tokens": u.get("completion_tokens")}

    with open(out, "a", encoding="utf-8") as f, ThreadPoolExecutor(paralleel) as pool:
        for i, rez in enumerate(pool.map(yks, tood), 1):
            if "viga" in rez:
                print("VIGA", rez, flush=True); continue
            f.write(json.dumps(rez, ensure_ascii=False) + "\n"); f.flush()
            if i % 20 == 0:
                print(f"  {i}/{len(tood)}", flush=True)


def tais(t):
    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S)
    t = re.sub(r"</?[a-z]+>", "", t).replace("ſ", "s")
    t = re.sub(r"[¬\-=⸗]\s*\n\s*", "", t)
    return re.sub(r"\s+", " ", t).strip()


def hinda():
    from konteksti_katse import norm, lev
    lehed, _ = valim()
    v = {}
    for l in open(O / "valjund.jsonl", encoding="utf-8"):
        x = json.loads(l); v[x["voti"]] = x
    rid = ["| tingimus | lehti | põhitekst CER | täistekst CER | lehe mediaan (põhi) | parem/halvem kui A (põhi) | <m> ridu väljundis |",
           "|---|---|---|---|---|---|---|"]
    tul, doktul = {}, {}
    for t in TING:
        e1 = m1 = e2 = m2 = 0; lehe = []; mrid = 0
        for l in lehed:
            x = v.get(f"{l['pilt']}|{t}")
            if not x:
                continue
            g1, h1 = norm(l["gt"]), norm(x["tekst"]); g2, h2 = tais(l["gt"]), tais(x["tekst"])
            a, b = lev(g1, h1), lev(g2, h2)
            e1 += a; m1 += len(g1); e2 += b; m2 += len(g2); lehe.append(a / len(g1))
            mrid += x["tekst"].count("<m>")
            tul.setdefault(l["pilt"], {})[t] = a / len(g1)
            d = doktul.setdefault(l["dok"], {}).setdefault(t, [0, 0]); d[0] += a; d[1] += len(g1)
        pa = sum(1 for p in tul.values() if t in p and "A" in p and p[t] < p["A"] - 0.002)
        ha = sum(1 for p in tul.values() if t in p and "A" in p and p[t] > p["A"] + 0.002)
        rid.append(f"| {t} | {len(lehe)} | {e1 / m1:.2%} | {e2 / m2:.2%} | {statistics.median(lehe):.2%} | {pa} / {ha} | {mrid} |")
    gtm = sum(l["gt"].count("<m>") for l in lehed)
    dk = ["| dokument | " + " | ".join(TING) + " |", "|---|" + "---|" * len(TING)]
    for d, x in sorted(doktul.items()):
        dk.append(f"| {d} | " + " | ".join(f"{x[t][0] / x[t][1]:.2%}" if t in x else "–" for t in TING) + " |")
    md = ("# Sama käe näite katse — v8 (kurrent-20261207-Q8_0), fin_kohtud holdout\n\n"
          f"GT-s <m> ridu kokku {gtm}.\n\n" + "\n".join(rid) + "\n\n## Dokumendid (põhitekst)\n\n" + "\n".join(dk)
          + "\n\n## Lehed (põhitekst)\n\n| leht | " + " | ".join(TING) + " |\n|---|" + "---|" * len(TING) + "\n"
          + "\n".join(f"| {k} | " + " | ".join(f"{p.get(t, float('nan')):.1%}" for t in TING) + " |" for k, p in sorted(tul.items())))
    (O / "kokkuvote.md").write_text(md, encoding="utf-8")
    print("\n".join(rid)); print("\n".join(dk))


if __name__ == "__main__":
    k = sys.argv[1] if len(sys.argv) > 1 else ""
    a = sys.argv[2:]
    if k == "jooksuta":
        ep = a[a.index("--endpoint") + 1] if "--endpoint" in a else "http://127.0.0.1:8081"
        jooksuta(ep, int(a[a.index("--paralleel") + 1]) if "--paralleel" in a else 3)
    elif k == "hinda":
        hinda()
    else:
        sys.exit(__doc__)
