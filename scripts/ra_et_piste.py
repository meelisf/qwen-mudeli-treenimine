#!/usr/bin/env python3
"""Rahvusarhiivi et_handwriting_complete pistevalim: kas transkriptsioon on originaal- või
kaasajastatud ortograafias.

Kasutus: python ra_et_piste.py <Estonian.parquet> <väljundkaust> [--n 40] [--seed 7]

Väljund:
  dokumendid.tsv  — dokument, AIS viide, lehti, Transkribuse olekud, kirjaviisi tunnused
  valim/<nr>_<dok>_<lk>.jpg + .txt  — valimilehe pilt (vähendatud) ja PAGE-i read
"""
import argparse
import collections
import io
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image

NS_RE = re.compile(r"^\{[^}]+\}")

# Vana (saksapärane) kirjaviis: w, hh, sch, ÿ, "kohhus"; uus: v, õ täht, "kohus"
TUNNUSED = {
    "w": re.compile(r"[wW]"),
    "v": re.compile(r"[vV]"),
    "hh": re.compile(r"hh"),
    "õ": re.compile(r"[õÕ]"),
    "sch": re.compile(r"sch"),
    "ſ": re.compile(r"ſ"),
}


def loc(tag):
    return NS_RE.sub("", tag)


def page_info(xml_text):
    """Tagastab (olek, read[]) — read lugemisjärjekorras nagu XML-is."""
    root = ET.fromstring(xml_text)
    olek = ""
    read = []
    for el in root.iter():
        t = loc(el.tag)
        if t == "TranskribusMetadata":
            olek = el.get("status", "")
        elif t == "TextLine":
            uni = None
            # rea enda TextEquiv (mitte Word-tasandi)
            for ch in el:
                if loc(ch.tag) == "TextEquiv":
                    for u in ch:
                        if loc(u.tag) == "Unicode":
                            uni = u.text or ""
            if uni is not None:
                read.append(uni)
    return olek, read


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parquet")
    ap.add_argument("valja")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    pf = pq.ParquetFile(a.parquet)
    print("skeem:", pf.schema_arrow, file=sys.stderr)
    print("rea-gruppe:", pf.num_row_groups, "ridu:", pf.metadata.num_rows, file=sys.stderr)

    valja = Path(a.valja)
    (valja / "valim").mkdir(parents=True, exist_ok=True)

    # 1. käik: ainult metaandmed + PAGE (pildid välja) — dokumendid ja tunnused
    dok = collections.OrderedDict()
    indeks = []  # (rg, rida_rg-s, dok, lk)
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["document_title", "AIS_reference", "page_number", "page"])
        d = t.to_pydict()
        for i in range(t.num_rows):
            nimi = d["document_title"][i]
            k = dok.setdefault(nimi, {"ais": d["AIS_reference"][i], "lehti": 0,
                                      "olekud": collections.Counter(), "read": 0, "tähti": 0,
                                      **{f: 0 for f in TUNNUSED}})
            olek, read = page_info(d["page"][i])
            tekst = "\n".join(read)
            k["lehti"] += 1
            k["olekud"][olek] += 1
            k["read"] += len(read)
            k["tähti"] += sum(ch.isalpha() for ch in tekst)
            for f, r in TUNNUSED.items():
                k[f] += len(r.findall(tekst))
            indeks.append((rg, i, nimi, d["page_number"][i]))

    with open(valja / "dokumendid.tsv", "w") as f:
        f.write("dokument\tais\tlehti\tread\ttähti\tolekud\t" + "\t".join(TUNNUSED) + "\tw_osa\n")
        for nimi, k in dok.items():
            wv = k["w"] + k["v"]
            f.write(f"{nimi}\t{k['ais']}\t{k['lehti']}\t{k['read']}\t{k['tähti']}\t"
                    + ",".join(f"{o or '-'}:{c}" for o, c in k["olekud"].most_common()) + "\t"
                    + "\t".join(str(k[t]) for t in TUNNUSED)
                    + f"\t{(k['w'] / wv) if wv else 0:.2f}\n")
    print(f"dokumente {len(dok)}, lehti {len(indeks)}", file=sys.stderr)

    # 2. valim: üks leht juhuslikult valitud dokumendist, eri dokumendid
    rnd = random.Random(a.seed)
    dokid = list(dok)
    rnd.shuffle(dokid)
    valitud_dok = set(dokid[: a.n])
    kandidaadid = collections.defaultdict(list)
    for x in indeks:
        if x[2] in valitud_dok:
            kandidaadid[x[2]].append(x)
    valim = sorted((rnd.choice(v) for v in kandidaadid.values()), key=lambda x: (x[0], x[1]))

    vaja = collections.defaultdict(list)
    for nr, x in enumerate(valim):
        vaja[x[0]].append((nr, x))
    for rg, xs in vaja.items():
        t = pf.read_row_group(rg, columns=["image", "page"]).to_pydict()
        for nr, (_, i, nimi, lk) in xs:
            img = t["image"][i]
            baidid = img["bytes"] if isinstance(img, dict) else img
            im = Image.open(io.BytesIO(baidid))
            im.thumbnail((2400, 2400))
            tüvi = f"{nr:02d}_{re.sub(r'[^A-Za-z0-9._-]+', '_', str(nimi))[:60]}_{lk}"
            im.convert("RGB").save(valja / "valim" / f"{tüvi}.jpg", quality=85)
            olek, read = page_info(t["page"][i])
            (valja / "valim" / f"{tüvi}.txt").write_text(
                f"# {nimi} | lk {lk} | olek {olek}\n" + "\n".join(read) + "\n")
    print(f"valim: {len(valim)} lehte → {valja / 'valim'}", file=sys.stderr)


if __name__ == "__main__":
    main()
