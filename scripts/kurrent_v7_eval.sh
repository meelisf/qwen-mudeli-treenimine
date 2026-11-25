#!/usr/bin/env bash
# Kurrent v7 (20261124, Rocket töö 3914228) hindamine, SEIS §3.4m p 0a+0b.
#
#   bash scripts/kurrent_v7_eval.sh gguf   # Rocketist adapter → merge → GGUF Q8_0 (CPU, teenuseid ei puuduta)
#   bash scripts/kurrent_v7_eval.sh eval   # NÕUAB: sudo systemctl stop llama-server-hand
#
# Lähtetasemed on juba olemas (tootmine 8081, --prompt kurrent_v5):
#   data/kurrent_v7/eval/kurrent-20261013-Q8_0-v7holdout, data/mkn_test/eval/kurrent-20261013-Q8_0
# v7 server samade lippudega nagu llama-server-hand, port 8092, --prompt kurrent_v7.
set -euo pipefail
cd ~/Dokumendid/LLM/qwen3.5

UUS=qwen3.5-ocr-kurrent-20261124
TAG=kurrent-20261124
VANA=kurrent-20261013-Q8_0
LLAMA=~/Dokumendid/LLM/llama.cpp
PY=venv/bin/python
PORT=8092

die() { echo "STOPP: $*" >&2; exit 1; }
samm() { echo; echo "=== $(date +%H:%M) $*"; }

gguf() {
    pgrep -f train_kurrent.py >/dev/null && die "LOSSis käib treening"
    # adapter tuleb Rocketist (runs/v7/models/$UUS) arendusmasina kaudu — LOSSil Rocketi võtit pole
    [[ -f models/$UUS/adapter_model.safetensors ]] || die "adapter puudub"
    if [[ -f models/gguf/$TAG-Q8_0.gguf && -f models/gguf/mmproj-$TAG-F16.gguf ]]; then
        samm "GGUF juba olemas"; return
    fi
    samm "merge (CPU, ~18 GB RAM)"
    [[ -d models/merged/$UUS-bf16 ]] || nice $PY scripts/merge_lora.py models/$UUS
    samm "convert bf16 + mmproj"
    nice $PY $LLAMA/convert_hf_to_gguf.py models/merged/$UUS-bf16 --outtype bf16 --no-nextn \
        --outfile models/gguf/$TAG-BF16.gguf
    nice $PY $LLAMA/convert_hf_to_gguf.py models/merged/$UUS-bf16 --mmproj --outtype f16 \
        --outfile models/gguf/mmproj-$TAG-F16.gguf
    samm "quantize Q8_0"
    nice $LLAMA/build/bin/llama-quantize models/gguf/$TAG-BF16.gguf models/gguf/$TAG-Q8_0.gguf Q8_0 16
    ls -lh models/gguf/*$TAG*
}

hinda() {
    [[ -f models/gguf/$TAG-Q8_0.gguf ]] || die "GGUF puudub — käivita enne: $0 gguf"
    systemctl is-active --quiet llama-server-hand && die "llama-server-hand töötab — sudo systemctl stop llama-server-hand"
    samm "v7 server :$PORT"
    $LLAMA/build/bin/llama-server \
        -m models/gguf/$TAG-Q8_0.gguf --mmproj models/gguf/mmproj-$TAG-F16.gguf \
        --image-max-tokens 5000 -ngl 99 -c 65536 -np 4 -cb -fa on \
        --host 127.0.0.1 --port $PORT > logs/llama-$TAG-$PORT.log 2>&1 &
    P=$!
    trap "kill $P 2>/dev/null || true" EXIT
    for _ in $(seq 120); do curl -sf http://127.0.0.1:$PORT/health >/dev/null && break; sleep 5; done
    curl -sf http://127.0.0.1:$PORT/health >/dev/null || die "server ei tõusnud (logs/llama-$TAG-$PORT.log)"
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader

    samm "Herrnhut 20 lk"
    $PY scripts/eval_kurrent.py --data-dir=data/mkn_test --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT $TAG-Q8_0
    samm "v7 holdout 270 lk"
    $PY scripts/eval_kurrent.py --data-dir=data/kurrent_v7 --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT $TAG-Q8_0
    kill $P; trap - EXIT
    samm "server suletud — käivita: sudo systemctl start llama-server-hand"

    samm "Herrnhut, tavad samastatud"
    $PY scripts/mkn_tavad.py $VANA $TAG-Q8_0 || true
    samm "holdout allika kaupa (CER märgenditeta, lehtede keskmine)"
    $PY - data/kurrent_v7/eval $VANA-v7holdout $TAG-Q8_0 <<'PYEOF'
import csv, sys, statistics as st
from collections import defaultdict
root, a, b = sys.argv[1:]
def lae(j):
    with open(f"{root}/{j}/results.csv", encoding="utf-8") as f:
        return {r["failinimi"]: r for r in csv.DictReader(f)}
A, B = lae(a), lae(b)
yhine = sorted(set(A) & set(B))
puudu = sorted(set(A) ^ set(B))
g = defaultdict(list)
for k in yhine:
    g[A[k]["allikas"]].append((float(A[k]["cer"]), float(B[k]["cer"])))
    g["KOKKU"].append((float(A[k]["cer"]), float(B[k]["cer"])))
print(f"{'allikas':28} {'n':>3} {'vana':>7} {'v7':>7} {'vahe pp':>8} {'v7 med':>7}")
for k in sorted(g, key=lambda x: (x == "KOKKU", x)):
    v = g[k]; m1 = st.mean(x for x, _ in v); m2 = st.mean(y for _, y in v)
    print(f"{k:28} {len(v):>3} {m1*100:6.1f}% {m2*100:6.1f}% {(m2-m1)*100:+7.1f} {st.median(y for _, y in v)*100:6.1f}%")
if puudu: print("ühes jooksus puudu:", len(puudu), puudu[:5])
PYEOF
}

case "${1:-}" in
    gguf) gguf ;;
    eval) hinda ;;
    *) echo "kasutus: $0 gguf|eval"; exit 2 ;;
esac
