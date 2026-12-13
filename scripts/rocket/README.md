# Rocket (UT HPC) — treeningkeskkond

Treening jookseb Rocketis (`~/qwen3.5`, GPU H200). Andmed ehitatakse LOSSis ja saadetakse rsync-iga
(SEIS §3.4n etapp 5). Adapter tuuakse tagasi LOSSi, seal tehakse GGUF ja eval.

| fail | mis |
|---|---|
| `train_v8.sbatch` | viimane kurrendi treening (v7 retsept) → `scripts/train_kurrent.py` |
| `train_v7.sbatch`, `train_v5.sbatch` | varasemad kurrendi treeningud (ajalugu) |
| `train_print.sbatch` | trükimudel (`<f>`, ADR 0077) → `scripts/train_markup.py` |
| `bench.sbatch` | kiirusetest 13.10 (workers / batch / gc võrdlus) |
| `pilot.sbatch` | piloodid A/B/C 03.12 |
| `venv-freeze.txt` | Rocketi venv-i täpne `pip freeze` (13.12.2026) |
| `req-esimene.txt`, `req-teine.txt`, `requirements-loss.txt` | paigaldusel kasutatud nimekirjad (13.10; teine = mamba/fla kernelid) |

Rocketis on LOSSi skriptid `~/qwen3.5/scripts/` all ühekaupa kopeeritud (git-i seal ei ole). 13.12 kontroll:
treeninguks kasutatavad (`train_kurrent.py`, `train_markup.py`, `prompt.py`, `imaging.py`, `textmetrics.py` …)
on identsed; `eval_kurrent.py`, `gt_kontroll.py`, `merge_lora.py`, `reocr_vutt.py` on seal vanemad, aga neid
Rocketis ei jooksutata.
