#!/usr/bin/env bash
# Evali korratavus (välisülevaatus 13.12 p 3.1): sama v8 mudel (tootmise :8081, -np 4), 100 holdout-lehte,
# 3× paralleelselt (4 päringut korraga, nagu eval) ja 3× järjest (1 päring = slotid ei segune).
# Väljund data/kurrent_v8/eval/rep-{np4,seq}-{1,2,3}; võrdlus: scripts/eval_korratavus.py
set -euo pipefail
cd ~/Dokumendid/LLM/qwen3.5
for k in 1 2 3; do
  for v in np4:4 seq:1; do
    nimi=rep-${v%%:*}-$k
    echo "=== $(date +%H:%M) $nimi"
    nice venv/bin/python scripts/eval_kurrent.py --data-dir=data/kurrent_v8 --prompt=kurrent_v7 \
      --endpoint=http://127.0.0.1:8081 --limit=100 --batch=${v##*:} $nimi > logs/eval-$nimi.log 2>&1
    tail -3 logs/eval-$nimi.log
  done
done
echo "=== $(date +%H:%M) valmis"
