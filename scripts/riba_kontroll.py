#!/usr/bin/env python3
"""Rikutud pildi tuvastus: alumine riba ühtlaselt hall (kärbitud JPEG, dekooder täitis halliga) — 1c2590 lk 6 juhtum.
Mudel hallutsineerib sellisele lehele lõppu teksti; GT võib seda sisaldada. Kasutus: python3 scripts/riba_kontroll.py"""
import csv, glob, os, sys
from PIL import Image, ImageStat
csv.field_size_limit(10 ** 9)


def riba(p):
    """(ühtlaste ridade osakaal altpoolt, nende keskmine hall). Rida on ühtlane, kui std < 3."""
    im = Image.open(p); im.draft("L", (im.size[0] // 4, im.size[1] // 4))   # JPEG kiirdekodeering 1/4
    im = im.convert("L"); w, h = im.size
    n, kesk = 0, 0.0
    for y in range(h - 1, int(h * 0.7), -1):
        s = ImageStat.Stat(im.crop((0, y, w, y + 1)))
        if s.stddev[0] >= 3:
            break
        n += 1; kesk += s.mean[0]
    return n / h, (kesk / n if n else 0)


d = "/data/backups/vutt/snapshots/20261207T011502Z/data/1810-kangro-peebo-liso-elulugu"
for f in sorted(glob.glob(d + "/*.jpg")):
    osa, m = riba(f); print("viide 1c2590", f[-11:-4], f"{osa:.3f}", round(m), flush=True)
for src in sys.argv[1:] or ["data/vutt_vennaste", "data/vutt_kasikiri", "data/truk_kurrendiks", "data/read_bozen",
                            "data/mkn_herrnhut", "data/fondue_de18", "data/sbb_frauen", "data/sbb_fanny", "data/kurrent_v7"]:
    R = list(csv.DictReader(open(src + "/metadata.csv", encoding="utf-8")))
    hits = []
    for r in R:
        try:
            osa, m = riba(src + "/" + r["failinimi"])
        except Exception as e:
            hits.append(("VIGA", r["failinimi"], str(e)[:40])); continue
        if osa >= 0.005 and 20 < m < 235:          # ≥ 0,5 % kõrgusest ühtlast halli, mitte valge/must
            hits.append((r["allikas"], r["failinimi"], f"{osa:.3f}", round(m)))
    print(f"{src}: {len(R)} lehte, ühtlane mitte-valge allserv {len(hits)}", flush=True)
    for h in hits:
        print("   ", *h, flush=True)
print("=== valmis", flush=True)
