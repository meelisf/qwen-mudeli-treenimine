"""Kantiana „Briefe an Kant" (VUTT 65fgpj) toorlehed ↔ AA X–XII kirjatekst (korpora.org).

Klingeri/Riegeri klapituse (data/rieger/klapitus/joonda.py, #576) loogika: poolglobaalne
märgijoondus (siin edlib HW: mudelitekst tervikuna, AA otsad vabad), lõiked mudeli
reajaotuses, makronid jäävad alles. Võrdlusvorm vrd() ühtlustab ſ/s, y/ÿ/i, I/J,
diakriitikud ja suurtähe.

Samm 1 = MÕÕTMINE: lehe kaupa CER (mudel vs AA lõik), lipuread. GT-d siin ei kirjutata.

  ~/.venvs/vutt-bench/bin/python klapi.py           → tabel.tsv, kirjad.tsv, segmendid.json
"""
import glob, html, json, re, sys, unicodedata
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import edlib

ALL = Path(__file__).resolve().parent
ROOMA = {"X": 10, "XI": 11, "XII": 12}
POOLITUS = "-=‗⸗¬"
TAU = 0.6


def vrd(c):
    """Üks-ühele võrdlusvorm (joonda.py + I/J)."""
    if c in "\n\t": return " "
    if c == "ſ": return "s"
    d = unicodedata.normalize("NFKD", c.lower())
    d = "".join(x for x in d if not unicodedata.combining(x)) or c
    return {"y": "i", "ÿ": "i", "j": "i"}.get(d[0], d[0])


def lev(a, b):
    if not a or not b: return max(len(a), len(b))
    return edlib.align("".join(vrd(c) for c in a), "".join(vrd(c) for c in b))["editDistance"]


def lev_range(a, b):
    """Range: ainult tühik/reavahetus ühtlustatud."""
    a = re.sub(r"\s+", " ", a).strip(); b = re.sub(r"\s+", " ", b).strip()
    if not a or not b: return max(len(a), len(b))
    return edlib.align(a, b)["editDistance"]


# ---------- AA ----------
KIRI = "\x00KIRI "


def aa_read(f):
    """korpora.org lehekülg → AA read. Rea kaupa (<tr>): lahtrid liidetakse (kaheveeruline
    lõpp „Berlin d. 25. Dec. | dienstwilligst ergebenster Diener" on üks AA rida), AA
    reanumbri lahter jääb välja. Kirja algus on AINULT link ../briefe/NNN.html — paljas
    „1770." lahtris on aastaarv, mitte kirja number (vana regex lõikas sealt kirja pooleks)."""
    t = Path(f).read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", "", t)
    m = re.search(r"Text \(Kant\)", t)
    if not m:
        return []
    out = []
    for rida in re.findall(r"(?is)<tr\b.*?</tr>", t[m.end():]):
        k = re.search(r'href="\.\./briefe/([^"]+)\.html"', rida)
        if k:
            out.append(KIRI + k.group(1)); continue
        lahtrid = []
        for c in re.findall(r"(?is)<td\b[^>]*>(.*?)</td>", rida):
            x = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", " ", c)))
            x = re.sub(r"\s+", " ", x).strip()
            if not x or re.fullmatch(r"\d{1,2}", x):       # tühi või AA reanumber
                continue
            lahtrid.append(x)
        x = re.sub(r"\s+([.,;:!?])", r"\1", " ".join(lahtrid)).strip()
        if x and not (re.fullmatch(r"\[|\]|\] \[|Seite \d+", x) or "Inhaltsverzeichnis" in x
                      or re.match(r"\[\s*Seite \d+", x)):     # lehe navigatsioon
            out.append(x)
    return out


def aa_kirjad():
    """{(köide, nr): [read]} — kiri algab briefe/-lingist ja lõpeb järgmise ees."""
    K = {}
    for v in (10, 11, 12):
        nr, read = None, []
        for f in sorted(glob.glob(str(ALL / f"html/aa{v}_*.html"))):
            for l in aa_read(f):
                if l.startswith(KIRI):
                    if nr: K[(v, nr)] = read
                    nr, read = l[len(KIRI):], []
                elif nr: read.append(l)
        if nr: K[(v, nr)] = read
    return K


def aa_tekst(read):
    """Pealkiri (Von/An …), „Erwähnt", toimetaja sulud maha; poolitus liidetud."""
    read = list(read)
    if read and re.match(r"(Von|An)\b", read[0]): read = read[1:]
    t = ""
    for r in read:
        if re.match(r"Erwähnt\b", r) or re.fullmatch(r"\[[^\]]*\]\.?", r): continue
        if t.endswith(("⸗", "-")) and r[:1].islower(): t = t[:-1] + r
        else: t = (t + " " + r) if t else r
    t = re.sub(r"\s*\[\?\]", "", t)
    return re.sub(r" +", " ", t).strip()


def makronid(mudel, seg):
    """joonda.py: AA laiendab mm/nn-makroni; käsikirja makron jääb alles."""
    for tt in set(re.findall(r"\S*[a-zäöüß]̄\S*", mudel)):
        laiend = re.sub(r"([a-zäöüß])̄", r"\1\1", tt).strip(".,;:!?()")
        seg = re.sub(r"(?<!\w)" + re.escape(laiend) + r"(?!\w)", tt.strip(".,;:!?()"), seg)
    return seg


# ---------- joondus ----------
def kaart(P, R):
    """P-indeks → R-indeks (HW: P tervikuna, R otsad vabad)."""
    p = "".join(vrd(c) for c in P); r = "".join(vrd(c) for c in R)
    a = edlib.align(p, r, mode="HW", task="path")
    alg = a["locations"][0][0]
    k = [0] * (len(P) + 1); i, j = 0, alg
    for n, op in re.findall(r"(\d+)([=XID])", a["cigar"]):
        for _ in range(int(n)):
            k[i] = j
            if op in "=X": i += 1; j += 1
            elif op == "I": i += 1            # P-s lisa
            else: j += 1                      # R-s lisa
    k[len(P)] = j
    return k, a["editDistance"]


def kiri(arg):
    osa, lehed, R = arg                       # lehed: [(nr, [read])]
    koik = [(nr, r) for nr, rr in lehed for r in rr]
    P = "\n".join(r for _, r in koik)
    k, ed = kaart(P, R)
    piirid, pos = [], 0
    for _, r in koik:
        piirid.append(pos); pos += len(r) + 1
    loiked = [k[x] for x in piirid] + [k[len(P)]]
    for li in range(1, len(koik)):            # lõige lähima tühikuni, kui eelmine rida ei poolitu
        if koik[li - 1][1].rstrip()[-1:] in POOLITUS: continue
        b = loiked[li]
        for d in (0, 1, -1, 2, -2, 3, -3, 4, -4):
            x = b + d
            if 0 < x <= len(R) and (x == len(R) or R[x - 1] == " " or R[x] == " "):
                loiked[li] = x; break
    per = defaultdict(list)
    for li, (nr, rida) in enumerate(koik):
        seg = R[loiked[li]:loiked[li + 1]].strip()
        if rida.rstrip()[-1:] in POOLITUS and loiked[li + 1] < len(R) and R[loiked[li + 1] - 1:loiked[li + 1]].isalpha():
            seg += rida.rstrip()[-1]
        seg = makronid(rida, seg)
        c = lev(rida.strip(), seg) / max(len(rida.strip()), 1)
        per[nr].append((rida, seg, round(c, 3)))
    return osa, dict(per), ed / max(len(P), 1)


def main():
    t = (ALL / "parts_65fgpj.txt").read_text()
    osad = json.loads(t[t.index("{"):])["parts"]
    K = aa_kirjad()
    print("AA kirju parsitud:", len(K), file=sys.stderr)
    toores = {int(re.search(r"-(\d{3})\.txt$", f).group(1)): Path(f).read_text(encoding="utf-8")
              for f in glob.glob(str(ALL / "65fgpj/*.txt"))}
    tood, vahele = [], []
    for o in osad:
        m = re.search(r"AA\s+(XII|XI|X)\s*,?\s*nr\.?\s*(\d+[a-z]?)", o.get("notes") or "")
        if not m: vahele.append((o["id"], "AA viide puudub")); continue
        key = (ROOMA[m.group(1)], m.group(2))
        if key not in K: vahele.append((o["id"], f"AA {key} korporas puudub")); continue
        R = aa_tekst(K[key])
        lehed = []
        for nr in o["pages"]:
            tx = toores.get(nr, "").strip()
            if len(re.sub(r"\W", "", tx)) < 30 or tx.startswith("[tühi"): continue
            lehed.append((nr, tx.split("\n")))
        if not lehed or len(R) < 50: vahele.append((o["id"], "tekst puudub")); continue
        tood.append(((o["id"], o["title"], f"AA {m.group(1)} nr {m.group(2)}"), lehed, R))
    with ProcessPoolExecutor(12) as ex:
        tul = list(ex.map(kiri, tood))
    seg, rid, kr = {}, [], []
    for (oid, pealk, aa), per, ked in tul:
        sum_c = sum_n = 0
        for nr, rr in sorted(per.items()):
            mud = "\n".join(r for r, _, _ in rr); aaseg = " ".join(s for _, s, _ in rr)
            n = max(len(re.sub(r"\s+", " ", aaseg).strip()), 1)
            cf, cs = lev(re.sub(r"[-¬⸗]\n", "", mud), aaseg) / n, lev_range(re.sub(r"[-¬⸗]\n", "", mud), aaseg) / n
            lipud = sum(1 for *_, c in rr if c > TAU)
            tyhjad = sum(1 for _, s, _ in rr if not s)
            rid.append((nr, oid, aa, len(mud), n, cf, cs, len(rr), lipud, tyhjad))
            seg[nr] = dict(osa=oid, aa=aa, read=rr)
            sum_c += cf * n; sum_n += n
        kr.append((oid, aa, pealk[:70], len(per), sum_c / max(sum_n, 1), ked))
    with open(ALL / "tabel.tsv", "w") as f:
        f.write("leht\tosa\taa\tmudel_m\taa_m\tcer_vrd\tcer_range\tread\tlipuread\ttühjad\n")
        for r in sorted(rid):
            f.write("\t".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in r) + "\n")
    with open(ALL / "kirjad.tsv", "w") as f:
        f.write("osa\taa\tpealkiri\tlehti\tcer_vrd\tkirja_ed_suhe\n")
        for r in sorted(kr, key=lambda x: -x[4]):
            f.write("\t".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in r) + "\n")
    (ALL / "segmendid.json").write_text(json.dumps(seg, ensure_ascii=False, indent=0))
    (ALL / "vahele.tsv").write_text("".join(f"{a}\t{b}\n" for a, b in vahele))
    print(f"kirju {len(tul)}, lehti {len(rid)}, vahele {len(vahele)}", file=sys.stderr)


if __name__ == "__main__":
    main()

