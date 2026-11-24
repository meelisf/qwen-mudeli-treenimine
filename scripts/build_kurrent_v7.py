#!/usr/bin/env python3
"""Kurrendi andmestik v7 (koostatud 22.11.2026, SEIS §3.4i/§3.4k).

v7 = v6 (17 812 lk: xix_read topelt + 389 gt_puudu eemaldatud) − v6 `klinger_vutt` (92, asendub)
     + ALLIKAD (VUTT-ist / Transkribusest ehitatud GT kaustad) + --lisa <kaust> (nt Rahvusarhiivi GT).
Iga allika kaust: metadata.csv (failinimi, transkriptsioon, allikas), holdout.txt (failinimed), images/.
Pildid hardlink-itakse; sisendkaustu ei muudeta. Holdout = v6 holdout (v.a klinger_vutt) + allikate holdout.
Lehenumber → <fw> (24.11, kasutaja otsus A; VUTT ADR 0070): kõigis allikates teisendab fw_kuju lehe alguse
numbrirea (tavarida või <m>) <fw>-iks, vt fw_kuju. Allikas, kus <fw> juba on (ra_et geomeetriast), jääb puutumata.
Kontrollid: pilt olemas, nimekonflikt, keelatud märgendid (<catch>, <cs> …), tühi tekst; lõpus
scripts/kontrolli_topelt.py peab andma 0/0 (muidu VIGA, ehitust ei kasuta).

  python3 scripts/build_kurrent_v7.py --kuiv                       # ainult statistika + kontrollid
  python3 scripts/build_kurrent_v7.py                              # → data/kurrent_v7
  python3 scripts/build_kurrent_v7.py --lisa data/ra_vallakohus     # + uus allikas (korduv lipp lubatud)
"""
import csv, os, re, subprocess, sys
from collections import Counter
from pathlib import Path
csv.field_size_limit(10**9)

BASE = Path("data/kurrent_v6")
NEW = Path("data/kurrent_v7")
ASENDUB = {"klinger_vutt"}                 # v6-st välja, uus versioon tuleb ALLIKATEST
ALLIKAD = [Path("data/rieger/klapitus/klinger_gt_vutt"),   # klinger_vutt 155 (Morgenstern + szbnsm)
           Path("data/aa_kant/gt_vutt"),                   # kantiana_vutt 388
           Path("data/vasar/gt"),                          # vasar_jbc88t 32 (ladina, statuudid)
           Path("data/jogever_ilias")]                     # jogever_ilias 232 (eesti keel)
KEELATUD = re.compile(r"</?(catch|cs|i|b|f|hi|ann\d*)\b")
# Allikad, kus <fw> otsustati ehitaja geomeetriast (ka „pole lehenumbrit"); tekstireegel neid ei puutu —
# kärped on üksiklehed, spreadi-haru teeks protokolli numbritest (6. … 7.) <fw>-i (ra_et, 24.11)
FW_GEOMEETRIA = {"ra_et"}
FW_NR = re.compile(r"[-–—\s]*(\d{1,4})[.,]?[-–—\s]*")


def _nr(rida):
    """Ainult numbrist koosneva rea (ka <m>-is) number; aastaarv 1600–1999 ei ole lehenumber."""
    m = FW_NR.fullmatch(re.sub(r"</?m>", "", rida.strip()))
    if not m or (len(m.group(1)) == 4 and 1600 <= int(m.group(1)) <= 1999):
        return None
    return int(m.group(1))


def fw_kuju(t):
    """Lehenumber → <fw>…</fw> (tekstipõhine, geomeetriat v6-s enam ei ole). → (uus tekst, teisendatud ridu).

    Lehe esimene numbririda (esimesel real või teisel, kui esimene on <m>) on lehenumber, v.a kui hiljem on
    ka N+1 JA N+2 eraldi real — siis on see lõigu-/tunnistajanumber (aaeb, hanse: „33 / 34 / 35"; v6-s 32 lk).
    Spread (kaks lehekülge pildil, bergskollegium 430 … 431): parema lehe N+1 täpselt üks kord → samuti <fw>.
    Mõõdetud 24.11 (v6 + VUTT-allikad): fw 1 750, + spreadi parem 1 233, nummerdus 32. Pildivalim 16 lehest
    14 õiged; teadaolev viga: üksik tunnistaja-/lõigunumber lehe alguses (aaeb „10"), kui järgmisi samal lehel pole."""
    if "<fw>" in t:
        return t, 0
    L = t.split("\n")
    k = None
    for i, l in enumerate(L[:2]):
        if _nr(l) is not None:
            k = i; break
        if not l.strip().startswith("<m>"):
            break
    if k is None:
        return t, 0
    n = _nr(L[k]); rest = [_nr(l) for l in L[k + 1:]]
    if n + 1 in rest and n + 2 in rest:
        return t, 0
    sihid = [k] + ([k + 1 + rest.index(n + 1)] if rest.count(n + 1) == 1 else [])
    for i in sihid:
        L[i] = f"<fw>{re.sub(r'</?m>', '', L[i]).strip()}</fw>"
    if k:                                    # juhise järgi lehe esimeseks reaks (eespool olnud <m> järele)
        L.insert(0, L.pop(k))
    return "\n".join(L), len(sihid)
KUIV = "--kuiv" in sys.argv
for i, a in enumerate(sys.argv):
    if a == "--lisa":
        ALLIKAD.append(Path(sys.argv[i + 1]))


def holdout_nimed(kaust):
    f = kaust / "holdout.txt"
    if not f.exists():
        return set()
    return {os.path.basename(l.strip().split("\t")[-1]) for l in open(f, encoding="utf-8")
            if l.strip() and not l.startswith("#")}


def main():
    vead = []
    rows, ho, nimed = [], [], {}
    base = list(csv.DictReader(open(BASE / "metadata.csv", encoding="utf-8")))
    cols = ["failinimi", "transkriptsioon", "allikas"]
    fw_stat = Counter()
    for r in base:
        if r["allikas"] in ASENDUB:
            continue
        r["transkriptsioon"], nfw = fw_kuju(r["transkriptsioon"]); fw_stat[r["allikas"]] += nfw
        rows.append((BASE, r)); nimed[os.path.basename(r["failinimi"])] = "v6"
    v6ho = [l for l in open(BASE / "holdout.txt", encoding="utf-8")]
    alles = {os.path.basename(r["failinimi"]) for _, r in rows}
    ho += [l for l in v6ho if l.startswith("#") or os.path.basename(l.strip().split("\t")[-1]) in alles]
    stat = Counter(r["allikas"] for _, r in rows)
    for k in ALLIKAD:
        if not (k / "metadata.csv").exists():
            vead.append(f"allikas puudub: {k}"); continue
        hn = holdout_nimed(k)
        for r in csv.DictReader(open(k / "metadata.csv", encoding="utf-8")):
            n = os.path.basename(r["failinimi"])
            if n in nimed:
                vead.append(f"nimekonflikt {n}: {nimed[n]} ja {k}")
            nimed[n] = str(k)
            if not (k / r["failinimi"]).exists():
                vead.append(f"pilt puudub {k / r['failinimi']}")
            if not r["transkriptsioon"].strip():
                vead.append(f"tühi tekst {k}/{n}")
            if KEELATUD.search(r["transkriptsioon"]):
                vead.append(f"keelatud märgend {k}/{n}: {KEELATUD.search(r['transkriptsioon']).group(0)}")
            if r["allikas"] not in FW_GEOMEETRIA:
                r["transkriptsioon"], nfw = fw_kuju(r["transkriptsioon"]); fw_stat[r["allikas"]] += nfw
            rows.append((k, r)); stat[r["allikas"]] += 1
            if n in hn:
                ho.append(f"{r['allikas']}\timages/{n}\n")
    print(f"lehti {len(rows)} (v6 alles {sum(1 for b, _ in rows if b == BASE)}), holdout "
          f"{sum(1 for l in ho if not l.startswith('#'))}")
    for a, n in sorted(stat.items(), key=lambda x: -x[1]):
        print(f"  {a:28} {n}")
    print(f"<fw> teisendatud (fw_kuju) {sum(fw_stat.values())}: "
          + ", ".join(f"{a} {n}" for a, n in fw_stat.most_common(12) if n))
    for v in vead[:20]:
        print("VIGA", v)
    if vead:
        sys.exit(f"{len(vead)} viga — ehitust ei tehta")
    if KUIV:
        return
    if NEW.exists():
        sys.exit(f"{NEW} on olemas — nimeta ümber või kustuta enne käsitsi")
    (NEW / "images").mkdir(parents=True)
    with open(NEW / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for k, r in rows:
            os.link(k / r["failinimi"], NEW / "images" / os.path.basename(r["failinimi"]))
            w.writerow({"failinimi": "images/" + os.path.basename(r["failinimi"]),
                        "transkriptsioon": r["transkriptsioon"], "allikas": r["allikas"]})
    with open(NEW / "holdout.txt", "w", encoding="utf-8") as f:
        f.write("# v7 (build_kurrent_v7.py): v6 holdout (v.a klinger_vutt) + allikate holdout\n")
        f.writelines(ho)
    proj = {r["failinimi"]: r["projekt"] for r in csv.DictReader(open(BASE / "projektid.csv", encoding="utf-8"))} \
        if (BASE / "projektid.csv").exists() else {}
    with open(NEW / "projektid.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "projekt"])
        for k, r in rows:
            fn = "images/" + os.path.basename(r["failinimi"])
            w.writerow([fn, proj.get(fn, "" if k == BASE else r["allikas"])])
    (NEW / "SOURCE.txt").write_text("v7 = v6 − " + ", ".join(sorted(ASENDUB)) + " + " +
                                    ", ".join(str(k) for k in ALLIKAD) + f"\nlehti {len(rows)}\n" +
                                    "".join(f"{a}\t{n}\n" for a, n in sorted(stat.items())))
    t = subprocess.run([sys.executable, "scripts/kontrolli_topelt.py", str(NEW / "metadata.csv")],
                       capture_output=True, text=True).stdout
    print(t[t.index("Sama leht"):] if "Sama leht" in t else t)
    if "mitu korda (võti): 0" not in t or "Sama tekst mitu korda: 0" not in t:
        print("VIGA: topeltkontroll ei ole 0/0 — vaata üle enne treeningut")
    print(f"valmis: {NEW}")


if __name__ == "__main__":
    main()
