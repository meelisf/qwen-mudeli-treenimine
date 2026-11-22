"""Klingeri kirjad Morgensternile (671arc, ffqg7z, t9zd42 — Valmis-märkimata lehed): segu-GT,
read toorväljundist, sõnad Riegeri Briefbuchist. Parroti ehita_gt_parrot.py koopia (klapi_morgenstern.py).
Holdout = Klingeri v5 eval-kirjad (CXXXI, CXXXVIII, CLII, CXC, CXCVIII): nende lehed ei tohi treeningusse.
Pildinimi klinger_<teos>-<nnn>.jpg = sama kui klinger_vutt (topeltkontroll võtme järgi).

Sisend: segmendid.json + tabel.tsv (klapi.py), parts_65fgpj.txt.
Lehe võtab GT-sse ainult siis, kui ühelgi real pole lippu; lipuga lehed → ylevaatus.tsv.
Holdout: kirjutajatelt, kellel ≥ 2 kirja, üks terve kiri (seed 3407).
Väljund gt/: metadata.csv (failinimi, transkriptsioon, allikas), holdout.txt, lehed.tsv,
pildid.txt (kopeeritavad lehed). Pildid tuuakse eraldi (gt/images/).

  ~/.venvs/vutt-bench/bin/python ehita_gt.py [--piir 0.40]
"""
import csv, json, random, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

ALL = Path(__file__).resolve().parent
sys.path.insert(0, str(ALL.parent / "aa_kant"))
VALJA = ALL / "gt"
ALLIKAS = "klinger_morgenstern_rieger"
PIIR = float(sys.argv[sys.argv.index("--piir") + 1]) if "--piir" in sys.argv else 0.40
TAU = 0.3       # Morgensterni käsi: Rieger toimetab kuupäevi/lühendeid, mudel nõrgem → rangem kui Kantiana 0.6
POOL = "-=‗⸗¬"
HOLDOUT_KIRJAD = {"CXXXI", "CXXXVIII", "CLII", "CXC", "CXCVIII"}
# VUTT-is keegi töötab (Töös) → tuleb hiljem klinger_vutt kaudu; siin võttes oleks topelt
VALJA_JATTA = {"671arc-001"}


def conv(t):
    """Konventsioonierinevused, mis ei ole lugemiserinevus: ÿ/y, I/J, makron."""
    t = unicodedata.normalize("NFD", t).replace("̄", "")
    t = unicodedata.normalize("NFC", t)
    return t.translate(str.maketrans("ÿŸJj", "yYIi"))


def tuum(t):
    m = re.match(r"^(\W*)(.*?)(\W*)$", t, flags=re.S)
    return m.groups() if m else ("", t, "")


# Hilisem arhiivi-/väljaandjamärge lehel (AA-s pole): jääb toorväljundi kujule, lippu ei saa.
ARHIIVIMARGE = re.compile(r"^(Gedr(\.|:|uckt)|Ein Brief vom .* angeführt)")


def ohutu_toores(r):
    """Rida, mille toorkuju võib GT-sse jääda: ainult numbrid/kirjavahemärgid või hilisem
    arhiivi-/väljaandjamärge (pliiats lehe ülaservas)."""
    r = re.sub(r"</?\w+/?>", "", r).strip()          # <fw>1</fw> = foliatsioon
    return (not re.search(r"[^\W\d_]", r) or bool(ARHIIVIMARGE.match(r))
            or bool(re.search(r"(beitr|Beitr|monatsschr|schrift)\w*\.?\s+[IVXL]+\.", r)))


def aa_sulud(seg, r_plain):
    """AA toimetaja täiendus nurksulgudes → käsikirja kuju. Sõnalõpu lahtikirjutus
    (Aufl[age], M[einers]) → punkt, kui toorväljundis on sama tüvi punktiga; muu sulgude
    sisu (ha[l]bes, s[in]d, [dem]) kustutatakse."""
    def asenda(m):
        tyvi = re.findall(r"\w+$", seg[:m.start()])
        lopus = m.end() == len(seg) or not seg[m.end()].isalnum()
        if lopus and tyvi and re.search(r"(?<!\w)" + re.escape(tyvi[0]) + r"\.", r_plain):
            return "."
        return ""
    s = re.sub(r"\[[^\]\s]{1,12}\]", asenda, seg)
    s = re.sub(r"\.\.(?!\.)", ".", s)                      # „Aufl[age].“ → „Aufl..“ → „Aufl.“
    return re.sub(r"\s{2,}", " ", s).strip()


def mahi_add(r, s):
    """Toorrea <add>…</add> → sama koht AA lõigus (märgijoondus vrd-vormis).
    Tagastab (uus_s, None) või (s, põhjus). Interlineaar loetakse sageli valesti
    (väike kiri) — tägi sisse läheb AA lugem, mitte mudeli oma."""
    import edlib
    from klapi import vrd
    plain, spans, pos = "", [], 0
    for m in re.finditer(r"<add>(.*?)</add>", r):
        plain += r[pos:m.start()]; a = len(plain)
        plain += m.group(1); spans.append((a, len(plain)))
        pos = m.end()
    plain += r[pos:]
    p = "".join(vrd(c) for c in plain); q = "".join(vrd(c) for c in s)
    al = edlib.align(p, q, mode="NW", task="path")
    k, i, j = [0] * (len(plain) + 1), 0, 0
    for n, op in re.findall(r"(\d+)([=XID])", al["cigar"]):
        for _ in range(int(n)):
            k[i] = j
            if op in "=X": i += 1; j += 1
            elif op == "I": i += 1
            else: j += 1
    k[len(plain)] = j
    uus, eel = [], 0
    for a, b in spans:
        sa, sb = k[a], k[b]
        sona_alg = a == 0 or plain[a - 1] == " "          # sõnatasemel lisandus → laienda sõnapiirini
        sona_lopp = b == len(plain) or plain[b:b + 1] in (" ", ",", ".", ";", ":")
        if sona_alg:
            while 0 < sa < len(s) and s[sa - 1] != " ": sa -= 1
            while sa < len(s) and s[sa] == " ": sa += 1
        if sona_lopp:
            while sb < len(s) and s[sb] not in " ,.;:!?": sb += 1
        while sb > sa and s[sb - 1] == " ": sb -= 1
        if sb <= sa or sa < eel:
            return s, "<add> kohal AA-s tühi"
        osa = s[sa:sb]
        if not (0.3 <= len(osa) / max(b - a, 1) <= 3):
            return s, "<add> AA vaste ebakindel"
        uus.append((sa, sb)); eel = sb
    for sa, sb in reversed(uus):
        s = s[:sa] + "<add>" + s[sa:sb] + "</add>" + s[sb:]
    return s, None


def rida(raw, seg, c):
    """→ (gt_rida, lipp|None, pehme). Pehme lipp = lühike rida (allkiri, vormel, kuupäev,
    märge), mille AA paigutab teisiti: jääb toorväljundi kujule, leht võib GT-sse minna."""
    r = raw.strip()
    lyhike = len(r.split()) <= 5
    if "<m>" in r:
        return r, "toorväljundis <m>", False
    adds = re.findall(r"<add>(.*?)</add>", r)
    r_plain = re.sub(r"</?add>", "", r)
    if ARHIIVIMARGE.match(r_plain):
        return r, None, False
    if not seg:
        if len(r) <= 8 or not re.search(r"[A-Za-zÄÖÜäöüß]{3}", r):
            return r, None, False                           # foliatsioon, number, kustos
        return r, "AA-s puudub", lyhike
    if c > TAU:
        return (r, f"CER {c:.2f}", True) if lyhike else (seg, f"CER {c:.2f}", False)
    seg = aa_sulud(seg, r_plain)
    kp = re.search(r"\.\.\.+|…", r_plain)                    # kirjutaja mõttepunktid, AA „. . .“
    if kp:
        seg = re.sub(r"\.(?:\s\.){2,}", kp.group(0), seg)
    oma_sulud = re.search(r"[\[\]]", r_plain)              # kirjutaja enda nurksulud
    if re.search(r"\(\?\)|\.\s\.\s\.", seg) or (not oma_sulud and re.search(r"[\[\]]", seg)):
        return seg, "AA toimetajamärk", False
    rt = {conv(tuum(x)[1]): tuum(x)[1] for x in r_plain.split()}
    out = []
    for t in seg.split():
        a, k, l = tuum(t)
        kand = rt.get(conv(k))
        out.append(a + (kand if kand and kand != k else k) + l)
    # AA kirjutab „u“ lahti („und“) või lisab punkti („u.“): toorväljundi lühend jääb
    import difflib
    rw, sw = r_plain.split(), out
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, rw, sw, autojunk=False).get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1:
            for x, y in zip(range(i1, i2), range(j1, j2)):
                if rw[x] == "u" and sw[y] in ("und", "u."):
                    sw[y] = "u"
    s = " ".join(sw)
    if lyhike and len(s.split()) < len(r_plain.split()):   # AA tõstis osa reast mujale (koht, kuupäev)
        return r, "AA lõigus sõnu vähem", True
    if adds:                                                # interlineaar AA lugemiga tägi sisse
        s, pohjus = mahi_add(r, s)
        if pohjus:
            return s, pohjus, False
    if s[-1:] in POOL and len(s) > 1 and s[-2].isalpha():
        s = s[:-1] + "¬"
    return s, None, False


PLOKILIPUD = ("CER", "AA-s puudub", "AA lõigus sõnu vähem")
PLOKI_TAU = 0.25    # Morgenstern: rangem (Kantiana 0.35), muidu tuleb Riegeri toimetatud rida tagasi
LYHI_TAU = 0.2


def on_nimerida(r):
    """Allkirjarida: ≤ 4 sõna, numbriteta, vähemalt üks suurtähega ≥ 4-täheline sõna
    (mitte pöördumisvormel). Mudel loeb nimesid tihti valesti (Kernholden = Reinhold)."""
    if ARHIIVIMARGE.match(r) or re.search(r"\d", r) or len(r.split()) > 4:
        return False
    if re.match(r"(Ew|Ihr|Dero|Ihnen|Mein|An )", r):
        return False
    return bool(re.search(r"\b[A-ZÄÖÜ][a-zäöüß]{3,}", r))


def ploki_aa(R, segs):
    """Ploki AA-tekst terve kirja tekstist (R), ±80 märki: esimese ringi lõigud võivad
    kirja lõpus sõna keskelt katkeda („und L“). R puudumisel lõigud ise."""
    from klapi import vrd
    segs = [s for s in segs if s]
    if not segs:
        return ""
    if R:
        Rv = "".join(vrd(c) for c in R)
        a = Rv.find("".join(vrd(c) for c in segs[0])[:30])
        lv = "".join(vrd(c) for c in segs[-1])[-30:]
        b = Rv.find(lv, max(a, 0))
        if a >= 0 and b >= 0:
            return R[max(0, a - 80):b + len(lv) + 80]
    return " ".join(segs)


def uusjoonda(read, res, R=None):
    """Teine ring lipuga plokkidele: AA paigutab kirja lõpu (vormel, koht/kuupäev, allkiri,
    järelkiri) teises järjekorras kui käsikiri. Iga lipuga rida otsitakse ploki AA-tekstist
    (+ naaberread) kohaliku joondusega järjekorrast sõltumata; hea vaste → AA lugem."""
    import edlib
    from klapi import vrd
    n, i = len(read), 0
    while i < n:
        if not (res[i][1] and res[i][1].startswith(PLOKILIPUD)):
            i += 1; continue
        j = i
        while j + 1 < n and res[j + 1][1] and res[j + 1][1].startswith(PLOKILIPUD):
            j += 1
        pool = ploki_aa(R, [read[x][1] for x in range(max(0, i - 1), min(n, j + 2))])
        q = "".join(vrd(c) for c in pool)
        for x in range(i, j + 1):
            r = read[x][0].strip()
            if len(r) < 3 or "<" in r:
                continue
            p = "".join(vrd(c) for c in r)
            a = edlib.align(p, q, mode="HW", task="path")
            nimi = on_nimerida(r)
            piir = len(p) * (PLOKI_TAU if len(p) >= 15 else LYHI_TAU)   # lühike → range (juhuvaste)
            if a["editDistance"] > piir or a["locations"][0][0] is None:
                if nimi:                       # valesti loetud allkiri ei tohi GT-sse jääda
                    res[x] = [r, "allkiri AA-ga ei klapi", False]
                continue
            sa, sb = a["locations"][0][0], a["locations"][0][1] + 1
            if nimi and (sb - sa) > len(r) * 1.5:
                res[x] = [r, "allkiri AA-ga ei klapi", False]
                continue
            while sa > 0 and pool[sa - 1] != " ": sa -= 1
            while sb < len(pool) and pool[sb] not in " ": sb += 1
            s = sonad(r, pool[sa:sb].strip())
            if r[-1:] in POOL and s[-1:].isalpha():
                s += "¬"
            res[x] = [s, None, False]
        i = j + 1


def sonad(r_plain, seg):
    """Konventsioonid toorväljundist: ÿ/y, I/J, makron samas sõnas; AA „und“/„u.“ → toores „u“."""
    import difflib
    rt = {conv(tuum(x)[1]): tuum(x)[1] for x in r_plain.split()}
    out = []
    for t in seg.split():
        a, k, l = tuum(t)
        kand = rt.get(conv(k))
        out.append(a + (kand if kand and kand != k else k) + l)
    rw = r_plain.split()
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, rw, out, autojunk=False).get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1:
            for x, y in zip(range(i1, i2), range(j1, j2)):
                if rw[x] == "u" and out[y] in ("und", "u."):
                    out[y] = "u"
    return " ".join(out)


TARN = re.compile(r" ?\*+(?=[\s.,;:]|$)")


def puhasta_tarnid(read, res):
    """Riegeri joonealuse viite tärn (*) maha, kui toorväljundis seda pole."""
    for (raw, _, _), x in zip(read, res):
        if "*" in x[0] and "*" not in raw:
            x[0] = TARN.sub("", x[0])


def main():
    seg = json.loads((ALL / "segmendid.json").read_text())
    import klapi_morgenstern as KP
    RK = {k["nr"]: k for k in KP.vastavus.kirjad}

    def kirja_tekst(viide):
        k = RK.get(viide.replace("Rieger ", "", 1))
        return KP.kapiitel(KP.puhas_tekst(k)[0].replace("ſ", "s")) if k else None
    cer = {x["leht"]: float(x["cer_vrd"]) for x in csv.DictReader(open(ALL / "tabel.tsv"), delimiter="\t")}
    gt, yl, lehed, pehmed_gt = {}, [], [], []
    for nr, d in sorted(seg.items()):
        if nr in VALJA_JATTA:
            continue
        if cer.get(nr, 9) >= PIIR:
            continue
        res = [list(rida(raw, s, c)) for raw, s, c in d["read"]]
        uusjoonda(d["read"], res, kirja_tekst(d["aa"]))
        puhasta_tarnid(d["read"], res)
        read, lipud, pehmed = [], [], []
        for i, ((raw, s, c), (g, lipp, pehme)) in enumerate(zip(d["read"], res), 1):
            read.append(g)
            if lipp:
                (pehmed if pehme else lipud).append((i, lipp + (" (toores alles)" if pehme else ""), raw.strip(), s))
        # toorväljundi kujul tohib jääda ainult ohutu rida (number, arhiivimärge); muu → ülevaatus
        lipud += [x for x in pehmed if not ohutu_toores(x[2])]
        pehmed = [x for x in pehmed if ohutu_toores(x[2])]
        if lipud:
            yl += [(nr, d["aa"], *x) for x in lipud]
        else:
            gt[nr] = (d["osa"], d["aa"], "\n".join(read))
            pehmed_gt += [(nr, d["aa"], *x) for x in pehmed]
        lehed.append((nr, d["osa"], d["aa"], f"{cer[nr]:.4f}", len(read), len(lipud), len(pehmed),
                      "GT" if not lipud else "ülevaatus"))
    # holdout: kirjutaja → tema kirjad (GT-s olevad); ≥2 kirja → üks kiri holdouti
    # üks kirjutaja (Klinger) → 3 tervet kirja holdouti (seed 3407); Klingeri v5 holdout on eraldi
    ho_kirjad = {aa for _, aa, _ in gt.values() if aa.replace("Rieger ", "") in HOLDOUT_KIRJAD}
    VALJA.mkdir(exist_ok=True)
    ho = []
    with open(VALJA / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"])
        for nr, (oid, aa, tekst) in sorted(gt.items()):
            nimi = f"klinger_{nr}.jpg"
            # kurrendi juhis: ainult <add> ja <m> (v6-s pole <fw>/<catch>) → märgend maha, sisu jääb
            w.writerow([f"images/{nimi}", re.sub(r"</?(?:fw|catch)>", "", tekst), ALLIKAS])
            if aa in ho_kirjad: ho.append(nimi)
    (VALJA / "holdout.txt").write_text(
        "# Klinger→Morgenstern Riegeri segu-GT holdout = Klingeri v5 eval-kirjad (ei tohi treeningusse)\n"
        + "".join(x + "\n" for x in ho), encoding="utf-8")
    (VALJA / "pildid.txt").write_text("".join(f"klinger_{nr}.jpg\n" for nr in sorted(gt)))
    with open(VALJA / "lehed.tsv", "w", encoding="utf-8") as f:
        f.write("leht\tosa\taa\tcer_vrd\tread\tlipuread\tpehmed\tolek\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in lehed)
    with open(VALJA / "pehmed.tsv", "w", encoding="utf-8") as f:
        f.write("leht\taa\trida\tlipp\ttoores\taa_lõik\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in pehmed_gt)
    with open(VALJA / "ylevaatus.tsv", "w", encoding="utf-8") as f:
        f.write("leht\taa\trida\tlipp\ttoores\taa_lõik\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in yl)
    from collections import Counter
    print(f"piir {PIIR}: lehti kandidaadina {len(lehed)}, GT {len(gt)}, ülevaatusse {len(lehed) - len(gt)} "
          f"({len(yl)} lipurida), holdout {len(ho)} lk {len(ho_kirjad)} kirjast")
    print("lipud:", Counter(x[3].split()[0] for x in yl).most_common())
    for lo, hi in ((0, .05), (.05, .10), (.10, .20), (.20, .40)):
        print(f"  CER {lo:.2f}–{hi:.2f}: GT {sum(1 for n in gt if lo <= cer[n] < hi)}")


if __name__ == "__main__":
    main()
