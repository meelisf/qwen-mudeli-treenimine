"""v9 poolituse ühtlustuse piste: kurrent_v8 → statistika allikate kaupa + näited + lehepildid (data/poolitus_piste.html)."""
import base64, collections, csv, html, io, random, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, "scripts")
from kurrent_kuju import poolitus, _liik, _ALGUS
csv.field_size_limit(10**9)
D = Path("data/kurrent_v8")
rows = list(csv.DictReader(open(D / "metadata.csv", encoding="utf-8")))
R = random.Random(3407)
st = collections.defaultdict(collections.Counter)
naited = collections.defaultdict(lambda: collections.defaultdict(list))
lehed = collections.defaultdict(list)
for r in rows:
    t = r["transkriptsioon"]; uus, c = poolitus(t)
    st[r["allikas"]].update(c)
    if not c: continue
    lehed[r["allikas"]].append((r, uus))
    a, b = t.split("\n"), uus.split("\n")
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            j = next((k for k in range(i + 1, len(a)) if _liik(a[k]) == _liik(x)), None)
            jt = a[j][_ALGUS.match(a[j]).end():] if j is not None else ""
            kat = "puudu" if j is None else "väike" if jt[:1].islower() else "suur" if jt[:1].isupper() else "muu"
            naited[r["allikas"]][kat].append((r["failinimi"], a[i - 1] if i else "", x, a[j] if j is not None else "(lehe lõpp)"))
def pilt(f):
    im = Image.open(D / f).convert("L"); im.thumbnail((1100, 1500))
    b = io.BytesIO(); im.save(b, "JPEG", quality=70); return base64.b64encode(b.getvalue()).decode()
e = html.escape
out = ["<!doctype html><meta charset=utf-8><title>Poolituse piste v9</title><style>body{font:14px sans-serif;max-width:1500px;margin:auto}"
       "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:2px 6px;vertical-align:top}.r{font-family:monospace;white-space:pre-wrap}"
       ".k{background:#ffe8a0}.leht{display:flex;gap:12px}.leht img{max-width:700px}</style>",
       "<h1>Poolituse ühtlustus v9 — piste</h1><p>Reegel (gt-stiil, tingimusteta nagu kõigis ¬-allikates): tähe järel rea lõpus <b>- = ⸗</b> → <b>¬</b>. "
       "Jaotus jätkurea järgi (sama liiki rida: <code>&lt;m&gt;</code>→<code>&lt;m&gt;</code>, põhirida→põhirida): väiketäht = tavaline poolitus; "
       "suurtäht = liitsõna/ellips (¬-allikates sama tava: „Kosten¬ / Verschlag“); puudu = lehe viimane rida. "
       "<b>Küsimus:</b> kas lehepildil on teisendatud kohtades tõesti rea lõpu kriips (mitte nt mõttekriips, number, täide)?</p>",
       "<table><tr><th>allikas<th>muudetud<th>jätk väike<th>suur<th>muu<th>lehe lõpp"]
jrj = sorted(st, key=lambda a: -sum(st[a].values()))
for a in jrj:
    c = st[a]
    if sum(c.values()):
        out.append(f"<tr><td><a href='#{a}'>{a}</a><td>{sum(c.values())}<td>{c['väike']}<td>{c['suur']}<td>{c['muu']}<td>{c['puudu']}")
tot = sum((st[a] for a in st), collections.Counter())
out.append(f"<tr><th>KOKKU<th>{sum(tot.values())}<th>{tot['väike']}<th>{tot['suur']}<th>{tot['muu']}<th>{tot['puudu']}</table>")
for a in jrj:
    if sum(st[a].values()) < 20: continue
    out.append(f"<h2 id='{a}'>{a}</h2>")
    for liik, n in (("väike", 8), ("suur", 6), ("muu", 4), ("puudu", 3)):
        xs = naited[a][liik]; xs = R.sample(xs, min(n, len(xs)))
        if not xs: continue
        out.append(f"<h3>{liik} (näited {len(xs)}/{len(naited[a][liik])})</h3><table>")
        for f, p, x, j in xs:
            out.append(f"<tr><td>{e(Path(f).name)}<td class=r>{e(p)}\n<span class=k>{e(x)}</span>\n{e(j)}")
        out.append("</table>")
    r, uus = R.choice(lehed[a])
    muut = [y for x, y in zip(r["transkriptsioon"].split("\n"), uus.split("\n")) if x != y]
    out.append(f"<h3>leht {e(Path(r['failinimi']).name)} — {len(muut)} muudetud rida</h3><div class=leht><img src='data:image/jpeg;base64,{pilt(r['failinimi'])}'>"
               f"<div class=r>{e(chr(10).join(muut))}</div></div>")
Path("data/poolitus_piste.html").write_text("\n".join(out), encoding="utf-8")
print("KOKKU", dict(tot)); print("lehti muutub:", sum(len(v) for v in lehed.values()))
for a in jrj[:12]: print(f"  {a:28s} {dict(st[a])}")
