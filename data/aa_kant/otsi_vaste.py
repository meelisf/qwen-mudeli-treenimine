"""Valede AA viidetega osadele parim AA kiri: osa toortekst (algus 600 märki) HW-joondusena kõigi AA kirjade vastu."""
import csv, json, re, sys
from concurrent.futures import ProcessPoolExecutor
import edlib
import klapi

K = klapi.aa_kirjad()
AA = {k: "".join(klapi.vrd(c) for c in klapi.aa_tekst(v)) for k, v in K.items()}
PEA = {k: (v[0] if v else "") + " | " + (v[1] if len(v) > 1 else "") for k, v in K.items()}

def parim(arg):
    oid, q = arg
    q = "".join(klapi.vrd(c) for c in q)
    tul = sorted((edlib.align(q, t, mode="HW", k=int(len(q) * 0.5))["editDistance"], k) for k, t in AA.items() if len(t) > 50)
    tul = [(d, k) for d, k in tul if d >= 0][:3]
    return oid, len(q), tul

if __name__ == "__main__":
    t = open("parts_65fgpj.txt").read(); osad = {o["id"]: o for o in json.loads(t[t.index("{"):])["parts"]}
    kr = list(csv.DictReader(open("kirjad.tsv"), delimiter="\t"))
    valed = sorted({x["osa"] for x in kr if float(x["cer_vrd"]) > 0.4} | set(sys.argv[1:]))
    toores = {}
    import glob
    for f in glob.glob("65fgpj/*.txt"):
        toores[int(re.search(r"-(\d{3})\.txt$", f).group(1))] = open(f).read()
    tood = []
    for oid in valed:
        tx = " ".join(toores.get(n, "") for n in osad[oid]["pages"] if not toores.get(n, "").startswith("[tühi"))
        tx = re.sub(r"\s+", " ", tx)
        # päisest mööda: võta keskelt 600 märki (kuupäev/pöördumine on AA-s toimetatud)
        s = max(0, min(200, len(tx) - 600)); tood.append((oid, tx[s:s + 600]))
    with ProcessPoolExecutor(12) as ex:
        for oid, n, tul in ex.map(parim, tood):
            o = osad[oid]
            m = re.search(r"AA\s+(XII|XI|X)\s*,?\s*nr\.?\s*(\d+[a-z]?)", o.get("notes") or "")
            print(f"{oid}  lk {o['pages']}  märkuses: {m.group(0) if m else '-'}")
            print(f"   {o['title'][:90]}")
            for d, k in tul:
                print(f"   → AA {k[0]} nr {k[1]}  ed {d}/{n} ({d/n:.0%})  {PEA[k][:90]}")
