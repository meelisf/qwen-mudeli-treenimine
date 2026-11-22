"""Riegeri Briefbuch, Anhang I „Briefe an Georg Friedrich Parrot" (lk 240–274) → kirjade loend.

rieger_parse.py ootab päist „CCXX. An X."; lisa kirjadel on ainult number („CCXXVII.")
või „Parrot an Klinger." — seepärast oli kogu lisa kirja CCXXVI (Egloffstein) all.
Väljund samas kujus kui rieger_kirjad.json: nr, an, datum, lehed, read, markused.

  python3 parrot_parse.py ../rieger/ocr-print-20261011 parrot_kirjad.json
"""
import glob, json, os, re, sys

NR = re.compile(r"^(C[CLXVI1l]{2,})\.?\s*\**\s*$")


def parsi(kaust):
    kirjad, praegu, sees = [], None, False
    for f in sorted(glob.glob(os.path.join(kaust, "briefbuch-*.txt"))):
        lk = int(re.search(r"(\d+)\.txt$", f).group(1))
        if lk < 240 or lk > 274:
            continue
        markus = False
        for i, rida in enumerate(open(f, encoding="utf-8").read().splitlines()):
            s = rida.strip()
            if i < 2 and re.fullmatch(r"\d{1,3}", s):
                continue
            if s.startswith("I. Briefe an Georg Friedrich Parrot"):
                sees = True; continue
            if s.startswith("II. Briefe an"):
                return kirjad
            if not sees:
                continue
            m = NR.match(s)
            if m or s.startswith("Parrot an Klinger"):
                nr = m.group(1).replace("1", "I").replace("l", "I") if m else f"Parrot→Klinger {len(kirjad)}"
                praegu = {"nr": nr, "an": "Klinger" if not m else "Parrot", "datum": None,
                          "lehed": [lk], "read": [], "markused": []}
                kirjad.append(praegu); markus = False
                continue
            if praegu is None:
                continue
            if lk not in praegu["lehed"]:
                praegu["lehed"].append(lk)
            if markus or re.match(r"^\*+\s", s):
                markus = True; praegu["markused"].append(s); continue
            if praegu["datum"] is None and s:
                if re.fullmatch(r"\(.*\)\.?", s):              # (Nach Parrots Concept)
                    praegu["markused"].append(s); continue
                praegu["datum"] = s; continue
            praegu["read"].append(rida)
    return kirjad


if __name__ == "__main__":
    k = parsi(sys.argv[1])
    json.dump(k, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    print(len(k), "kirja")
    for x in k:
        print(f"  {x['nr']:<20} lk {x['lehed'][0]}–{x['lehed'][-1]}  {(x['datum'] or '')[:40]:40}  {len(' '.join(x['read'])):5d} märki")
