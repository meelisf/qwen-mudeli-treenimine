#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pyarrow.parquet as pq
import ra_et_gt as R
pf = pq.ParquetFile(sys.argv[1]); siht = set(sys.argv[2].split(","))
for rg in range(pf.num_row_groups):
    d = pf.read_row_group(rg, columns=["page", "AIS_reference", "page_number"]).to_pydict()
    for s, a, lk in zip(d["page"], d["AIS_reference"], d["page_number"]):
        if f"{a}_{lk}" not in siht: continue
        _, W, H, regs = R.loe_page(s); L = max(W, H)
        for n, g in enumerate(R.ryhmita(regs, 0.01 * L)):
            if sum(len(regs[j]["read"]) for j in g) < 5: continue
            vv = R.veerud(regs, g, 0.003 * L)
            info = []
            for v in vv:
                rd = [x for j in v for x in regs[j]["read"]]
                w = max(regs[j]["kast"][2] for j in v) - min(regs[j]["kast"][0] for j in v)
                info.append(f"{len(rd)}r/{w/L:.2f}L/t{R.tabeli_osa(rd):.2f}")
            print(f"{len(vv)}\t{a}_{lk}_{n}\t" + "  ".join(info))
