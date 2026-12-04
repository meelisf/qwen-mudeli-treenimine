# Pilootkatse A/B/C (03.12.2026) — tulemus: v7 retsept jääb

Küsimus: kas GPT soovitused (03.12) parandavad kurrendi treeningut? Kõik piloodid: sama 2 500 lk valim
(`data/kurrent_pilot`, `scripts/build_kurrent_pilot.py`), v7 retsept (r=64, 2 epohhi, LR 2e-4, bf16), Rocket H200,
eval v7 holdoutil (270 lk) GGUF Q8_0 + llama.cpp, `--prompt kurrent_v7` (`scripts/pilot_eval.sh`, `scripts/pilot_vordle.py`).
Rocketi tööd: A 4259153, B 4259154, C 4259155 (kõik ~2 h 55 min, kokku ~20 €; testid 4259073/4259074).

| | A (v7 retsept) | B (+ visual.merger LoRA) | C (Qwen3.5-9B-Base) | A epohh-1 |
|---|---|---|---|---|
| KOKKU CER | **12,6 %** | 18,7 % | 18,7 % | 22,8 % |
| tsükliga lehti (ratio > 1,5) | **2** | 6 | 7 | — |
| CER ilma tsükliteta (258 lk) | **8,28** | 8,56 | 8,64 | — |
| mediaan (258 lk) | **5,80** | 6,10 | 6,31 | — |
| lehti vs A > 1 pp | — | 36 parem / 49 halvem | 31 parem / 60 halvem | — |
| train_loss | 0,450 | 0,449 | 0,442 | — |

Viide: v7 (19,7k lk) samal holdoutil 6,6 %.

**Järeldused**
- **Merger (B):** ei aita. Rohkem tsükleid, tsükliteta veidi halvem. Merger jääb LoRA-st välja (`--merger` lipp alles).
- **Base (C):** halvem, eriti tsüklid ka kergetel lehtedel (kantiana 584: 4 → 631 %) — instruct-treening annab
  lõpetamisoskuse. Hüpotees „Base on diplomaatilisem" ei leidnud tuge. Hoiatus: mõõdetud 2,5k lk peal; v8 mahus
  vahe võib kahaneda, aga mõlemad katsed samas suunas → ei korda.
- **Epohhid:** 2,5k lk peal annab 2. epohh palju (22,8 → 12,6 %). v8 (~30k lk) jaoks see otse üle ei kandu —
  v7 kaokõver on parem tõend; 1 epohh v8-s ainult koos vaheevaliga (epohh-1 adapter salvestub niikuinii).
- Koos resolutsioonisondiga (SEIS §2.8): retsepti tehniline pool on õige; hoob = andmed (GT kvaliteet, tasakaal)
  + tsüklid (teenuse tsüklituvastus §6 p 5, Leibnizi topeltlehe poolitus).

**Epohh-1 adapterid (eval lõppes 04.12 00:30):**

| | A | B | C | A e1 | B e1 | C e1 |
|---|---|---|---|---|---|---|
| KOKKU keskmine | 12,65 | 18,73 | 18,73 | 22,77 | 30,90 | 23,51 |
| **KOKKU mediaan** | **6,10** | 6,33 | 6,62 | 7,81 | 7,66 | 7,81 |
| tsükliga lehti | 2 | 6 | 7 | 8 | 5 | 7 |

Epohh-1 järel on kolm varianti mediaani järgi võrdsed (7,7–7,8 %), keskmisi veavad tsüklid (B e1 ra_et 134 %,
A e1/C e1 hanse_xvi ~152 %). Teise epohhiga eristub A (mediaan 6,10 vs 6,33 / 6,62) ja tsükleid jääb kõige vähem.
Mediaan on siin usaldusväärsem mõõt kui keskmine: üks tsükliga leht muudab allika keskmist kümneid pp
(nt xix_read_1900 A 105 % = üks leht; leibniz_val A 33 % < v7 52 % = tsükli juhus, mitte A eelis).
Täistabel allikate kaupa: `logs/pilot-eval-20261203.log` lõpp, `venv/bin/python scripts/pilot_vordle.py`.

**Koristus 04.12:** pilootide adapterid (kohalik `models/…-pilot-*`, 4,7 GB) ja Rocketi `runs/pilot-{a,b,c}` (17,6 GB, k.a checkpointid) kustutatud — otsus tehtud, taastamine = uus jooks `scripts/rocket/pilot.sbatch`-iga. Alles: eval-tulemused `data/kurrent_v7/eval/kurrent-20261203-pilot-*` (`pilot_vordle.py` töötab) ja Rocketi GPU-logid `logs/rocket-pilot-20261203/`.
