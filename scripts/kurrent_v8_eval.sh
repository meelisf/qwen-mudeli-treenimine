#!/usr/bin/env bash
# Kurrent v8 (20261207, Rocket töö 4356505) hindamine, SEIS §3.4n etapp 6.
#
#   bash scripts/kurrent_v8_eval.sh gguf    # Rocketist adapter → merge → GGUF Q8_0 (CPU, teenuseid ei puuduta)
#   bash scripts/kurrent_v8_eval.sh eval    # NÕUAB: sudo systemctl stop llama-server-hand llama-server-print
#   bash scripts/kurrent_v8_eval.sh vordle  # ainult tabelid olemasolevatest jooksudest
#
# v8 (:8092) ja tootmise v7 (:8093) jooksevad korraga SAMA GT vastu: data/kurrent_v8 holdout (363 lk;
# ra_et GT sama mis v7 evalis, kasutaja 09.12 — ei uuendata). Herrnhut: v7 baasjoon data/mkn_test/eval olemas.
set -euo pipefail
cd ~/Dokumendid/LLM/qwen3.5

UUS=qwen3.5-ocr-kurrent-20261207
TAG=kurrent-20261207
VANA_TAG=kurrent-20261124
LLAMA=~/Dokumendid/LLM/llama.cpp
PY=venv/bin/python
PORT=8092
PORT7=8093

die() { echo "STOPP: $*" >&2; exit 1; }
samm() { echo; echo "=== $(date +%H:%M) $*"; }

gguf() {
    pgrep -f train_kurrent.py >/dev/null && die "LOSSis käib treening"
    # adapter tuleb Rocketist (runs/v8/models/$UUS) arendusmasina kaudu — LOSSil Rocketi võtit pole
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
    systemctl is-active --quiet llama-server-hand && die "llama-server-hand töötab — sudo systemctl stop llama-server-hand llama-server-print"
    systemctl is-active --quiet llama-server-print && die "llama-server-print töötab — v7+v8 korraga vajavad kogu GPU-d"
    # v8 ja v7 korraga, samade lippudega nagu llama-server-hand; mõlemad SAMA GT vastu (data/kurrent_v8 holdout)
    samm "serverid: v8 :$PORT, v7 :$PORT7"
    $LLAMA/build/bin/llama-server \
        -m models/gguf/$TAG-Q8_0.gguf --mmproj models/gguf/mmproj-$TAG-F16.gguf \
        --image-max-tokens 5000 -ngl 99 -c 65536 -np 4 -cb -fa on \
        --host 127.0.0.1 --port $PORT > logs/llama-$TAG-$PORT.log 2>&1 &
    P=$!
    $LLAMA/build/bin/llama-server \
        -m models/gguf/$VANA_TAG-Q8_0.gguf --mmproj models/gguf/mmproj-$VANA_TAG-F16.gguf \
        --image-max-tokens 5000 -ngl 99 -c 65536 -np 4 -cb -fa on \
        --host 127.0.0.1 --port $PORT7 > logs/llama-$VANA_TAG-$PORT7.log 2>&1 &
    P7=$!
    trap "kill $P $P7 2>/dev/null || true" EXIT
    for port in $PORT $PORT7; do
        for _ in $(seq 120); do curl -sf http://127.0.0.1:$port/health >/dev/null && break; sleep 5; done
        curl -sf http://127.0.0.1:$port/health >/dev/null || die "server :$port ei tõusnud (logs/)"
    done
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader

    samm "v8 holdout 363 lk (v8 + v7 paralleelselt) + Herrnhut v8"
    ( $PY scripts/eval_kurrent.py --data-dir=data/kurrent_v8 --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT --resume $TAG-Q8_0 > logs/eval-$TAG-holdout.log 2>&1
      $PY scripts/eval_kurrent.py --data-dir=data/mkn_test --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT --resume $TAG-Q8_0 > logs/eval-$TAG-mkn.log 2>&1 ) &
    E8=$!
    $PY scripts/eval_kurrent.py --data-dir=data/kurrent_v8 --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT7 --resume $VANA_TAG-Q8_0 > logs/eval-$VANA_TAG-v8holdout.log 2>&1 &
    E7=$!
    wait $E8 || die "v8 eval kukkus (logs/eval-$TAG-*.log)"
    wait $E7 || die "v7 eval kukkus (logs/eval-$VANA_TAG-v8holdout.log)"
    kill $P $P7; trap - EXIT
    samm "serverid suletud — käivita: sudo systemctl start llama-server-print llama-server-hand"
    vordle
}

vordle() {
    samm "Herrnhut, tavad samastatud (v7 baasjoon data/mkn_test/eval/$VANA_TAG-Q8_0, sama GT)"
    $PY scripts/mkn_tavad.py $VANA_TAG-Q8_0 $TAG-Q8_0 || true
    samm "v8 holdout allika kaupa (CER märgenditeta, lehtede keskmine)"
    $PY - data/kurrent_v8/eval $VANA_TAG-Q8_0 $TAG-Q8_0 <<'PYEOF'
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
print(f"{'allikas':28} {'n':>3} {'v7':>7} {'v8':>7} {'vahe pp':>8} {'v8 med':>7} {'v8 parem/halvem':>16}")
for k in sorted(g, key=lambda x: (x == "KOKKU", x)):
    v = g[k]; m1 = st.mean(x for x, _ in v); m2 = st.mean(y for _, y in v)
    par = sum(y < x - 0.005 for x, y in v); hal = sum(y > x + 0.005 for x, y in v)
    print(f"{k:28} {len(v):>3} {m1*100:6.1f}% {m2*100:6.1f}% {(m2-m1)*100:+7.1f} {st.median(y for _, y in v)*100:6.1f}% {par:>8}/{hal}")
if puudu: print("ühes jooksus puudu:", len(puudu), puudu[:5])
PYEOF
}

case "${1:-}" in
    gguf) gguf ;;
    eval) hinda ;;
    vordle) vordle ;;
    *) echo "kasutus: $0 gguf|eval|vordle"; exit 2 ;;
esac
