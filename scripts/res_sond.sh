#!/usr/bin/env bash
# Resolutsioonisond (03.12.2026): SAMA v7 checkpoint (kurrent-20261124-Q8_0) v7 holdoutil
# eri pildieelarvega. Küsimus: kas käsikirja vead on visuaalsed (sisendinfo puudu) või
# keelelised. Kui CER suurema pildiga langeb → kõrgema resolutsiooniga treening tasub.
# Hoiatus: >5,12 MP on treeningjaotusest väljas — negatiivne tulemus ei ole lõplik.
#
#   sudo systemctl stop llama-server-hand
#   bash scripts/res_sond.sh            # ~1,5–2 h
#   sudo systemctl start llama-server-hand
#
# Kontrollrühm: 58 holdouti lehte on ≤ 5,12 MP → suurema eelarvega pilt ei muutu (müra mõõt).
set -euo pipefail
cd ~/Dokumendid/LLM/qwen3.5

TAG=kurrent-20261124
LLAMA=~/Dokumendid/LLM/llama.cpp
PY=venv/bin/python
PORT=8092
EELARVED="${EELARVED:-5120000 3072000 6553600 8192000}"   # 5,12M = korduse kontroll (lähtejooks 25.11)

die() { echo "STOPP: $*" >&2; exit 1; }
samm() { echo; echo "=== $(date +%H:%M) $*"; }

systemctl is-active --quiet llama-server-hand && die "llama-server-hand töötab — sudo systemctl stop llama-server-hand"

samm "server :$PORT, --image-max-tokens 8200"
$LLAMA/build/bin/llama-server \
    -m models/gguf/$TAG-Q8_0.gguf --mmproj models/gguf/mmproj-$TAG-F16.gguf \
    --image-max-tokens 8200 -ngl 99 -c 65536 -np 4 -cb -fa on \
    --host 127.0.0.1 --port $PORT > logs/llama-res-sond-$PORT.log 2>&1 &
P=$!
trap "kill $P 2>/dev/null || true" EXIT
for _ in $(seq 120); do curl -sf http://127.0.0.1:$PORT/health >/dev/null && break; sleep 5; done
curl -sf http://127.0.0.1:$PORT/health >/dev/null || die "server ei tõusnud (logs/llama-res-sond-$PORT.log)"
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader

for PX in $EELARVED; do
    NIMI=$TAG-Q8_0-px$((PX / 1000))k
    samm "eelarve $PX px → $NIMI"
    # kärpimise kontroll: pildiga − pildita prompt_tokens peab olema ≈ PX/1024
    $PY - "$PX" "$PORT" <<'PYEOF'
import sys, io, base64, json, urllib.request
sys.path.insert(0, "scripts")
from PIL import Image
from imaging import fit_to_grid
px, port = int(sys.argv[1]), sys.argv[2]
# suurim leht (svea 33 MP) — piisavalt suur, et iga eelarve täis tuleks
im = fit_to_grid(Image.open(sorted(__import__("glob").glob("data/kurrent_v7/images/*svea*"))[0]).convert("RGB"), budget=px)
b = io.BytesIO(); im.save(b, "PNG")
uri = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
def pt(content):
    req = {"messages": [{"role": "user", "content": content}], "max_tokens": 1,
           "chat_template_kwargs": {"enable_thinking": False}}
    r = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
        json.dumps(req).encode(), {"Content-Type": "application/json"}), timeout=300)
    return json.load(r)["usage"]["prompt_tokens"]
t = [{"type": "text", "text": "x"}]
vahe = pt([{"type": "image_url", "image_url": {"url": uri}}] + t) - pt(t)
oodatud = im.size[0] * im.size[1] // 1024
print(f"pilt {im.size}, visuaaltokeneid {vahe}, oodatud ~{oodatud}")
if vahe < 0.97 * oodatud:
    sys.exit(f"STOPP: server kärbib ({vahe} < {oodatud})")
PYEOF
    nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 2000 > logs/res-sond-$NIMI-gpu.txt &
    S=$!
    $PY scripts/eval_kurrent.py --data-dir=data/kurrent_v7 --prompt kurrent_v7 \
        --endpoint http://127.0.0.1:$PORT --pixels=$PX --name=$NIMI $TAG-Q8_0
    kill $S || true
    echo "GPU tipp: $(sort -n logs/res-sond-$NIMI-gpu.txt | tail -1) MiB"
done

kill $P; trap - EXIT
samm "server suletud — käivita: sudo systemctl start llama-server-hand"
$PY scripts/res_sond_vordle.py
