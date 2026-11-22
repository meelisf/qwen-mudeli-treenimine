"""Kurrendi andmestike topeltkontroll: sama VUTT-i leht mitmes allikas / mitme nime all.

Võti = (VUTT work_id, lehe tüvi) failinimest (`klinger_671arc-004`, `parrot_szbnsm-001`,
`kantiana_65fgpj-012`, VUTT-i pikk nimi `...-jbc88t-wpfud0`); lisaks tekstipõhine kordus
(sama normaliseeritud transkriptsioon kahel failinimel). Kasutus:
    python topelt.py metadata.csv [metadata.csv ...]
"""
import csv, re, sys, unicodedata
from collections import defaultdict
csv.field_size_limit(10**9)
TEOSED = r"(671arc|ffqg7z|t9zd42|szbnsm|65fgpj|sypub0|jbc88t|[a-z0-9]{6})"
VOTI = re.compile(r"(?:^|[_/-])" + TEOSED + r"-([a-z0-9]{3,6})\.(?:jpg|png)$")


def norm(t):
    t = unicodedata.normalize("NFC", t).lower()
    return re.sub(r"[^\w]", "", re.sub(r"<[^>]+>", "", t))


votmed, tekstid = defaultdict(list), defaultdict(list)
for f in sys.argv[1:]:
    for r in csv.DictReader(open(f, encoding="utf-8")):
        nimi = r["failinimi"]
        allikas = r.get("allikas", "?")
        m = VOTI.search(nimi.rsplit("__", 1)[-1])
        if m and m.group(1) in ("671arc", "ffqg7z", "t9zd42", "szbnsm", "65fgpj", "sypub0", "jbc88t"):
            k = (m.group(1), m.group(2).lstrip("0") or "0")
            votmed[k].append((f, allikas, nimi))
        t = norm(r["transkriptsioon"])
        if len(t) > 150:
            tekstid[t].append((f, allikas, nimi))
teos = defaultdict(lambda: defaultdict(int))
for (w, _), v in votmed.items():
    for f, a, _ in v:
        teos[w][(f.split("/")[-2] if "/" in f else f, a)] += 1
print("VUTT-i lehed allikate kaupa:")
for w, c in sorted(teos.items()):
    print(f"  {w}: " + ", ".join(f"{a} ({d}) {n}" for (d, a), n in sorted(c.items())))
dup = {k: v for k, v in votmed.items() if len(v) > 1}
print(f"\nSama leht mitu korda (võti): {len(dup)}")
for k, v in sorted(dup.items())[:15]:
    print("  ", k, [(a, n[-40:]) for _, a, n in v])
tdup = {k: v for k, v in tekstid.items() if len(v) > 1}
print(f"Sama tekst mitu korda: {len(tdup)}")
for v in list(tdup.values())[:10]:
    print("  ", [(a, n[-45:]) for _, a, n in v])
