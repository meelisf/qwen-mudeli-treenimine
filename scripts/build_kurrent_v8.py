#!/usr/bin/env python3
"""Kurrendi andmestik v8 — KITSAS (07.12.2026; SEIS §3.4n etapp 4).

v8 = v7 (data/kurrent_v7, 19 987 lk; Kantiana/Klinger/Vasar 07.12 snapshot'ist uuesti ehitatud = identsed v7-ga)
     + UUED allikad (ALLIKAD) + kõigile ühine ühtlustus kurrent_kuju.yhtlusta (rea lõpu täitekriips → —, ſ, olemid).
Iga allika kaust: metadata.csv (failinimi, transkriptsioon, allikas), holdout.txt, images/.
Pistekontrolli otsus (kasutaja): data/<allikas>/jata.txt — üks failinimi rea kohta → leht välja;
allikas, mida pole kasutaja heaks kiitnud, jääb välja (KINNITATUD — täida pärast piste.html ülevaatust).
Lehenumber: fw_kuju uutele allikatele (v7 baasis juba tehtud). Kontrollid: pilt olemas, nimekonflikt, keelatud
märgendid, tühi tekst, KVOOT (≤ KVOOT lk allika kohta, holdout ei loe); lõpus kontrolli_topelt.py peab andma 0/0.

  python3 scripts/build_kurrent_v8.py --kuiv        # kvooditabel + kontrollid, ei kirjuta
  python3 scripts/build_kurrent_v8.py --kuiv --koik # sama, nagu kõik allikad oleks kinnitatud (planeerimiseks)
  python3 scripts/build_kurrent_v8.py               # → data/kurrent_v8 (sümlink /data/datasets alla, vt CLAUDE.md)
"""
import csv, os, random, re, subprocess, sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(10 ** 9)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kurrent_kuju import fw_kuju, yhtlusta   # noqa: E402

BASE = Path("data/kurrent_v7")
NEW = Path("data/kurrent_v8")
ALLIKAD = [Path("data/vutt_kasikiri"), Path("data/vutt_vennaste"), Path("data/truk_kurrendiks"),
           Path("data/read_bozen"), Path("data/mkn_herrnhut"), Path("data/fondue_de18"),
           Path("data/sbb_frauen"), Path("data/sbb_fanny")]
# Pistekontrolli läbinud (kasutaja). VUTT-i Valmis/trükk ei vaja (inimese kinnitatud); välisallikad + vennaste vajavad.
KINNITATUD = {"vutt_kasikiri", "truk_kurrendiks",
              "vutt_vennaste",          # 07.12 kasutaja: piste läbitud, jata.txt
              "fondue_de18",            # 07.12 kasutaja: piste läbitud, jata.txt 4 lk
              "read_bozen",             # 07.12 kasutaja: piste läbitud
              "sbb_fanny",              # 07.12 kasutaja: piste läbitud, jata.txt 1 lk
              "sbb_frauen",             # 07.12 kasutaja: piste läbitud, jata.txt 4 lk
              "mkn_herrnhut"}           # 07.12 kasutaja: piste läbitud, jata.txt (pooleli, HTR-jäägid, A_171)
KVOOT = 1500                 # SEIS §3.4m p 4: ükski sari ei domineeri (uutele allikatele; v7 baasi ei kärbita)
SEED = 3407
KEELATUD = re.compile(r"</?(catch|cs|i|b|f|hi|ann\d*|sig|rh|fn|pb|noodid)\b")
FW_GEOMEETRIA = {"ra_et"}
KUIV = "--kuiv" in sys.argv
if "--koik" in sys.argv:                 # ainult --kuiv-iga: kogu tabel, nagu kõik oleks kinnitatud
    if not KUIV:
        sys.exit("--koik ainult koos --kuiv-iga")
    KINNITATUD = {k.name for k in ALLIKAD}


def nimed_failist(f):
    if not f.exists():
        return set()
    return {os.path.basename(l.strip().split("\t")[-1]) for l in open(f, encoding="utf-8")
            if l.strip() and not l.startswith("#")}


def main():
    vead, rows, ho, nimed = [], [], [], {}
    stat, yht, fw_stat, valja = Counter(), Counter(), Counter(), Counter()
    for r in csv.DictReader(open(BASE / "metadata.csv", encoding="utf-8")):
        t = yhtlusta(r["transkriptsioon"])
        yht[r["allikas"]] += t != r["transkriptsioon"]
        r["transkriptsioon"] = t
        rows.append((BASE, r)); nimed[os.path.basename(r["failinimi"])] = "v7"; stat[r["allikas"]] += 1
    ho += [l for l in open(BASE / "holdout.txt", encoding="utf-8")]
    for k in ALLIKAS_KAUSTAD():
        nimi = k.name
        if not (k / "metadata.csv").exists():
            vead.append(f"allikas puudub: {k}"); continue
        if nimi not in KINNITATUD:
            valja[f"{nimi} (pistekontroll kinnitamata)"] += 1; continue
        hn, jata = nimed_failist(k / "holdout.txt"), nimed_failist(k / "jata.txt")
        read = list(csv.DictReader(open(k / "metadata.csv", encoding="utf-8")))
        treen = [r for r in read if os.path.basename(r["failinimi"]) not in hn | jata]
        if len(treen) > KVOOT:                      # kvoot: juhuslik valim treeningosast, holdout jääb tervikuna
            keep = {id(r) for r in random.Random(SEED).sample(treen, KVOOT)}
            valja[f"{nimi} kvoot"] += len(treen) - KVOOT
            read = [r for r in read if id(r) in keep or os.path.basename(r["failinimi"]) in hn]
        for r in read:
            n = os.path.basename(r["failinimi"])
            if n in jata:
                valja[f"{nimi} jata.txt"] += 1; continue
            if n in nimed and nimed[n] == "v7" and nimi in ("vutt_kasikiri", "vutt_vennaste"):
                valja[f"{nimi}: juba v7-s (vutt_horedad/tyhjad)"] += 1; continue   # VUTT-i hõre/tühi leht, v7 versioon jääb
            if n in nimed:
                vead.append(f"nimekonflikt {n}: {nimed[n]} ja {k}")
            nimed[n] = str(k)
            if not (k / r["failinimi"]).exists():
                vead.append(f"pilt puudub {k / r['failinimi']}")
            if not r["transkriptsioon"].strip():
                vead.append(f"tühi tekst {k}/{n}")
            t = yhtlusta(r["transkriptsioon"])
            if r["allikas"] not in FW_GEOMEETRIA:
                t, nfw = fw_kuju(t); fw_stat[r["allikas"]] += nfw
            if KEELATUD.search(t):
                vead.append(f"keelatud märgend {k}/{n}: {KEELATUD.search(t).group(0)}")
            r["transkriptsioon"] = t
            rows.append((k, r)); stat[r["allikas"]] += 1
            if n in hn:
                ho.append(f"{r['allikas']}\timages/{n}\n")
    hon = {os.path.basename(l.strip().split("\t")[-1]) for l in ho if l.strip() and not l.startswith("#")}
    print(f"v8: lehti {len(rows)} (v7 {sum(1 for b, _ in rows if b == BASE)}), holdout {len(hon)}")
    print(f"{'allikas':30} {'lehti':>6} {'holdout':>8}")
    hostat = Counter(r["allikas"] for _, r in rows if os.path.basename(r["failinimi"]) in hon)
    for a, n in sorted(stat.items(), key=lambda x: -x[1]):
        print(f"  {a:28} {n:6} {hostat[a]:8}")
    print("välja:", dict(valja) or "—")
    print(f"yhtlusta muutis v7 baasis {sum(yht.values())} lehte; <fw> uutes allikates {sum(fw_stat.values())}: {dict(fw_stat)}")
    for v in vead[:20]:
        print("VIGA", v)
    if vead:
        sys.exit(f"{len(vead)} viga — ehitust ei tehta")
    if KUIV:
        return
    if NEW.exists() and any(NEW.iterdir()):
        sys.exit(f"{NEW} ei ole tühi — nimeta ümber või kustuta enne käsitsi")
    (NEW / "images").mkdir(parents=True, exist_ok=True)
    with open(NEW / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["failinimi", "transkriptsioon", "allikas"]); w.writeheader()
        for k, r in rows:
            src = os.path.realpath(k / r["failinimi"])
            dst = NEW / "images" / os.path.basename(r["failinimi"])
            try:
                os.link(src, dst)
            except OSError:
                import shutil; shutil.copy2(src, dst)
            w.writerow({"failinimi": "images/" + os.path.basename(r["failinimi"]),
                        "transkriptsioon": r["transkriptsioon"], "allikas": r["allikas"]})
    with open(NEW / "holdout.txt", "w", encoding="utf-8") as f:
        f.write("# v8 (build_kurrent_v8.py): v7 holdout + uute allikate holdout\n")
        f.writelines(ho)
    (NEW / "SOURCE.txt").write_text("v8 = v7 + " + ", ".join(str(k) for k in ALLIKAS_KAUSTAD() if k.name in KINNITATUD)
                                    + f"\nlehti {len(rows)}, holdout {len(hon)}\n"
                                    + "".join(f"{a}\t{n}\n" for a, n in sorted(stat.items())))
    t = subprocess.run([sys.executable, "scripts/kontrolli_topelt.py", str(NEW / "metadata.csv")],
                       capture_output=True, text=True).stdout
    print(t[t.index("Sama leht"):] if "Sama leht" in t else t)
    if "mitu korda (võti): 0" not in t or "Sama tekst mitu korda: 0" not in t:
        print("VIGA: topeltkontroll ei ole 0/0 — vaata üle enne treeningut")
    print(f"valmis: {NEW}")


def ALLIKAS_KAUSTAD():
    return ALLIKAD


if __name__ == "__main__":
    main()
