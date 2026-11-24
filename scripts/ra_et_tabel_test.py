#!/usr/bin/env python3
"""Proov: tabeli tunnus = ridade osa, millel on samal kõrgusel kõrvalrida (kärbete kaupa, ra_et_gt rühmitus)."""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pyarrow.parquet as pq
import ra_et_gt as R

pf = pq.ParquetFile(sys.argv[1]); siht = set(sys.argv[2].split(","))
for rg in range(pf.num_row_groups):
    d = pf.read_row_group(rg, columns=["page", "AIS_reference", "page_number"]).to_pydict()
    for s, a, lk in zip(d["page"], d["AIS_reference"], d["page_number"]):
        if f"{a}_{lk}" not in siht:
            continue
        _, W, H, regs = R.loe_page(s)
        for n, g in enumerate(R.ryhmita(regs, 0.01 * max(W, H))):
            read = [x for j in g for x in regs[j]["read"]]
            if len(read) < 5:
                continue
            print(f"{R.tabeli_osa(read):.2f}\t{a}_{lk}_{n}\t{len(read)}\t{read[0][0][:40]}")
