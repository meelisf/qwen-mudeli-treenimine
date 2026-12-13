#!/usr/bin/env python3
"""Kurrendi andmestik v9 (13.12.2026; SEIS §3.4o, välisülevaatus docs/kurrent-v8-ulevaatus-20261213.md).

v9 = v8 (data/kurrent_v8, 22 540 lk) + UUED allikad (ALLIKAD, pistekontroll kinnitatud)
     + KÕIGILE poolituse ühtlustus kurrent_kuju.poolitus (tähe järel rea lõpu -/=/⸗ → ¬; v7 pärandis 7431 lehte)
     + Transkribuse jäänukmärgi „<" koristus (svea/bergskollegium_adv: „lä<<ngre", „F<isken"; 15 lehte)
     + ühine yhtlusta (ka uutele), fw_kuju uutele.
Holdout: v8 holdout muutmata + uute allikate holdout (terved dokumendid). Hindamisel arvutatakse v8 ja v9
SAMA uue GT vastu (poolitus muudab ka holdout-lehti).

Erinevalt v8-st: topeltkontrolli ebaõnnestumine → väljumiskood 1 ja MANIFEST.json jääb kirjutamata;
MANIFEST.json (git commit, kontrollsummad, juhise räsi, teisenduste loendurid) = andmestik on valmis.

  venv/bin/python scripts/build_kurrent_v9.py --kuiv   # tabel + kontrollid, ei kirjuta
  venv/bin/python scripts/build_kurrent_v9.py          # → data/kurrent_v9 (sümlink /data/datasets alla)
"""
import csv, hashlib, json, os, random, re, subprocess, sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(10 ** 9)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kurrent_kuju import fw_kuju, poolitus, yhtlusta   # noqa: E402
from prompt import KURRENT_INSTRUCTION_V7               # noqa: E402

BASE = Path("data/kurrent_v8")
NEW = Path("data/kurrent_v9")
ALLIKAD = [Path("data/fin_kohtud")]
KINNITATUD = {"fin_kohtud"}          # 13.12 kasutaja: piste läbitud (GT-s üksikud HTR-jäänused, talutav)
KVOOT = 1500
SEED = 3407
LUBATUD = re.compile(r"</?(m|add|fw)>")
# Transkribuse jäänuk: „<" väljaspool märgendit (sisestusmärk). Ainult nendes allikates — mujal (xix_read „4<3",
# Leibniz „<<…>>") on märk sisuline.
JAANUK_ALLIKAD = {"svea_hovratt_seg", "bergskollegium_adv_seg"}
JAANUK = re.compile(r"<(?!/?(?:m|add|fw)>)")
PARANDUSED = {"23904_xixr_099702_0030_3826347.jpg": [("herrliche<s> Wetter", "herrliche Wetter")]}  # toimetaja lisand
# v8 baasist välja (failinimi → põhjus); MANIFEST.json kannab nimekirja kaasa
BAASI_JATA = {"leibniz_clean_LH_4_8_0073v-0072r.jpg": "<<…>> tähendus selgusetu (2 kohta), 13.12"}
KUIV = "--kuiv" in sys.argv


def nimed_failist(f):
    if not f.exists():
        return set()
    return {os.path.basename(l.strip().split("\t")[-1]) for l in open(f, encoding="utf-8")
            if l.strip() and not l.startswith("#")}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def teisenda(r, uus_allikas, loend):
    t = yhtlusta(r["transkriptsioon"])
    n = os.path.basename(r["failinimi"])
    for vana, parem in PARANDUSED.get(n, []):
        assert vana in t, (n, vana); t = t.replace(vana, parem); loend["parandus"] += 1
    if r["allikas"] in JAANUK_ALLIKAD and JAANUK.search(t):
        t = JAANUK.sub("", t); loend["„<\" jäänuk (lehti)"] += 1
    if uus_allikas:
        t, nfw = fw_kuju(t); loend["<fw> uutes"] += nfw
    t, pst = poolitus(t)
    for k, v in pst.items():
        loend[f"poolitus → ¬ (jätk {k})"] += v
    loend["poolitus: lehti"] += bool(pst)
    return t


def main():
    vead, rows, ho, nimed = [], [], [], {}
    stat, loend, valja = Counter(), Counter(), Counter()
    for r in csv.DictReader(open(BASE / "metadata.csv", encoding="utf-8")):
        if os.path.basename(r["failinimi"]) in BAASI_JATA:
            valja["v8 baas: BAASI_JATA"] += 1; continue
        r["transkriptsioon"] = teisenda(r, False, loend)
        rows.append((BASE, r)); nimed[os.path.basename(r["failinimi"])] = "v8"; stat[r["allikas"]] += 1
    ho += [l for l in open(BASE / "holdout.txt", encoding="utf-8") if not l.startswith("#")]
    for k in ALLIKAD:
        nimi = k.name
        if not (k / "metadata.csv").exists():
            vead.append(f"allikas puudub: {k}"); continue
        if nimi not in KINNITATUD:
            valja[f"{nimi} (pistekontroll kinnitamata)"] += 1; continue
        hn, jata = nimed_failist(k / "holdout.txt"), nimed_failist(k / "jata.txt")
        read = list(csv.DictReader(open(k / "metadata.csv", encoding="utf-8")))
        treen = [r for r in read if os.path.basename(r["failinimi"]) not in hn | jata]
        if len(treen) > KVOOT:
            keep = {id(r) for r in random.Random(SEED).sample(treen, KVOOT)}
            valja[f"{nimi} kvoot"] += len(treen) - KVOOT
            read = [r for r in read if id(r) in keep or os.path.basename(r["failinimi"]) in hn]
        for r in read:
            n = os.path.basename(r["failinimi"])
            if n in jata:
                valja[f"{nimi} jata.txt"] += 1; continue
            if n in nimed:
                vead.append(f"nimekonflikt {n}: {nimed[n]} ja {k}")
            nimed[n] = str(k)
            if not (k / r["failinimi"]).exists():
                vead.append(f"pilt puudub {k / r['failinimi']}")
            if not r["transkriptsioon"].strip():
                vead.append(f"tühi tekst {k}/{n}")
            r["transkriptsioon"] = teisenda(r, True, loend)
            rows.append((k, r)); stat[r["allikas"]] += 1
            if n in hn:
                ho.append(f"{r['allikas']}\timages/{n}\n")
    # lõplik valideerimine KOGU andmestikule (ka v8 baasile): ainult lubatud märgendid, paaris, ei pesastu
    for k, r in rows:
        t = r["transkriptsioon"]; n = os.path.basename(r["failinimi"])
        for m in re.finditer(r"</?([A-Za-z]+)[^>\n]*>", t):
            if not LUBATUD.fullmatch(m.group(0)):
                vead.append(f"keelatud märgend {r['allikas']}/{n}: {m.group(0)}")
        for tag in ("m", "add", "fw"):
            if t.count(f"<{tag}>") != t.count(f"</{tag}>"):
                vead.append(f"paaritu <{tag}> {r['allikas']}/{n}")
        if re.search(r"<m>[^\n]*<m>|<fw>[^\n]*<(m|add)>", t):
            vead.append(f"pesastus {r['allikas']}/{n}")
    hon = {os.path.basename(l.strip().split("\t")[-1]) for l in ho if l.strip()}
    puudu = hon - set(nimed)
    if puudu:
        vead.append(f"{len(puudu)} holdout-lehte pole andmestikus, nt {sorted(puudu)[0]}")
    print(f"v9: lehti {len(rows)} (v8 {sum(1 for b, _ in rows if b == BASE)}), holdout {len(hon)}")
    hostat = Counter(r["allikas"] for _, r in rows if os.path.basename(r["failinimi"]) in hon)
    for a, n in sorted(stat.items(), key=lambda x: -x[1]):
        print(f"  {a:28} {n:6} {hostat[a]:8}")
    print("välja:", dict(valja) or "—")
    print("teisendused:", dict(sorted(loend.items())))
    for v in vead[:25]:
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
        f.write("# v9 (build_kurrent_v9.py): v8 holdout + uute allikate holdout\n")
        f.writelines(ho)
    t = subprocess.run([sys.executable, "scripts/kontrolli_topelt.py", str(NEW / "metadata.csv")],
                       capture_output=True, text=True).stdout
    print(t[t.index("Sama leht"):] if "Sama leht" in t else t)
    if "mitu korda (võti): 0" not in t or "Sama tekst mitu korda: 0" not in t:
        sys.exit("VIGA: topeltkontroll ei ole 0/0 — MANIFEST.json kirjutamata, andmestik EI ole valmis")
    git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    must = subprocess.run(["git", "status", "--porcelain", "scripts"], capture_output=True, text=True).stdout.strip()
    jata = {str(k): sorted(nimed_failist(k / "jata.txt")) for k in ALLIKAD if (k / "jata.txt").exists()}
    (NEW / "MANIFEST.json").write_text(json.dumps({
        "ehitaja": "scripts/build_kurrent_v9.py", "git": git, "scripts_muudetud": bool(must),
        "baas": str(BASE), "baasi_metadata_sha256": sha(BASE / "metadata.csv"),
        "allikad": [str(k) for k in ALLIKAD if k.name in KINNITATUD],
        "metadata_sha256": sha(NEW / "metadata.csv"), "holdout_sha256": sha(NEW / "holdout.txt"),
        "juhis": "KURRENT_INSTRUCTION_V7",
        "juhis_sha256": hashlib.sha256(KURRENT_INSTRUCTION_V7.encode()).hexdigest(),
        "lehti": len(rows), "holdout": len(hon), "allikad_lehti": dict(stat),
        "valja": dict(valja), "teisendused": dict(loend), "jata": jata, "baasi_jata": BAASI_JATA,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"valmis: {NEW} (MANIFEST.json{' — HOIATUS: scripts/ commitimata muudatustega' if must else ''})")


if __name__ == "__main__":
    main()
