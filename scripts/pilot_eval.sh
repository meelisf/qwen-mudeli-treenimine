#!/usr/bin/env bash
# Pilootide A/B/C hindamine (03.12.2026, SEIS §3.4m p 0d): 6 adapterit (2 epohhi + epohh-1)
# → merge (CPU) → GGUF Q8_0 + mmproj → v7 holdout 270 lk llama-serveriga (GPU), juhis kurrent_v7.
# Konveier: GGUF-i ehitus (CPU) käib taustal, eval (GPU) võtab valmis mudeli järjest.
#
#   sudo systemctl stop llama-server-hand llama-server-print   # GPU vabaks
#   bash scripts/pilot_eval.sh
#   venv/bin/python scripts/pilot_vordle.py
set -euo pipefail
cd ~/Dokumendid/LLM/qwen3.5

LLAMA=~/Dokumendid/LLM/llama.cpp
PY=venv/bin/python
PORT=8092
MUDELID="${MUDELID:-pilot-a pilot-b pilot-c pilot-a-e1 pilot-b-e1 pilot-c-e1}"

die() { echo "STOPP: $*" >&2; exit 1; }
samm() { echo; echo "=== $(date +%H:%M) $*"; }

systemctl is-active --quiet llama-server-hand && die "llama-server-hand töötab"

ehita() {   # CPU: adapter → Q8_0 GGUF + mmproj; vaheastmed kustutatakse kohe
    for m in $MUDELID; do
        T=kurrent-20261203-$m
        A=models/qwen3.5-ocr-$T
        if [[ -f models/gguf/$T-Q8_0.gguf && -f models/gguf/mmproj-$T-F16.gguf ]]; then continue; fi
        samm "[gguf] $T"
        nice $PY scripts/merge_lora.py $A --out models/merged/$T-bf16
        nice $PY $LLAMA/convert_hf_to_gguf.py models/merged/$T-bf16 --outtype bf16 --no-nextn \
            --outfile models/gguf/$T-BF16.gguf
        nice $PY $LLAMA/convert_hf_to_gguf.py models/merged/$T-bf16 --mmproj --outtype f16 \
            --outfile models/gguf/mmproj-$T-F16.part
        nice $LLAMA/build/bin/llama-quantize models/gguf/$T-BF16.gguf models/gguf/$T-Q8_0.part Q8_0 16
        rm -rf models/merged/$T-bf16 models/gguf/$T-BF16.gguf
        mv models/gguf/mmproj-$T-F16.part models/gguf/mmproj-$T-F16.gguf
        mv models/gguf/$T-Q8_0.part models/gguf/$T-Q8_0.gguf
        samm "[gguf] $T valmis"
    done
}

ehita > logs/pilot-gguf-20261203.log 2>&1 &
EHITUS=$!
trap "kill $EHITUS 2>/dev/null || true" EXIT

for m in $MUDELID; do
    T=kurrent-20261203-$m
    [[ -f data/kurrent_v7/eval/$T-Q8_0/run.json ]] && { samm "$T juba hinnatud"; continue; }
    while [[ ! -f models/gguf/$T-Q8_0.gguf || ! -f models/gguf/mmproj-$T-F16.gguf ]]; do
        kill -0 $EHITUS 2>/dev/null || die "GGUF-i ehitus katkes (logs/pilot-gguf-20261203.log)"
        sleep 20
    done
    samm "[eval] $T"
    $LLAMA/build/bin/llama-server \
        -m models/gguf/$T-Q8_0.gguf --mmproj models/gguf/mmproj-$T-F16.gguf \
        --image-max-tokens 5000 -ngl 99 -c 65536 -np 4 -cb -fa on \
        --host 127.0.0.1 --port $PORT > logs/llama-pilot-$PORT.log 2>&1 &
    P=$!
    for _ in $(seq 120); do curl -sf http://127.0.0.1:$PORT/health >/dev/null && break; sleep 5; done
    curl -sf http://127.0.0.1:$PORT/health >/dev/null || die "server ei tõusnud ($T)"
    grep -m1 -i "chat template\|chat_template" logs/llama-pilot-$PORT.log || true
    $PY scripts/eval_kurrent.py --data-dir=data/kurrent_v7 --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT $T-Q8_0
    kill $P; wait $P 2>/dev/null || true
done

wait $EHITUS || true
trap - EXIT
samm "kõik hinnatud — serverid tagasi: sudo systemctl start llama-server-print llama-server-hand"
$PY scripts/pilot_vordle.py
