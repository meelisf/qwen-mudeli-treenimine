#!/usr/bin/env python3
"""Proov: masinkirja tunnus = rea laius / tähemärke variatsioonikordaja (monospace → väike)."""
import sys, statistics as st, re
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
        for g in R.ryhmita(regs, 0.02 * max(W, H)):
            r = [(t, p) for j in g for t, p in regs[j]["read"]]
            if len(r) < 5:
                continue
            q = []; hh = []
            for t, p in r:
                if len(t) >= 15:
                    xs = [x for x, _ in p]; ys = [y for _, y in p]
                    q.append((max(xs) - min(xs)) / len(t)); hh.append(max(ys) - min(ys))
            cv = st.pstdev(q) / st.mean(q) if len(q) >= 3 else None
            hcv = st.pstdev(hh) / st.mean(hh) if len(hh) >= 3 else None
            print(f"{a}_{lk} ridu {len(r)} pikki {len(q)} laius/täht CV {cv if cv is None else round(cv,3)} kõrgus CV {hcv if hcv is None else round(hcv,3)} | {r[0][0][:50]}")
