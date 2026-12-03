#!/bin/bash
# Kurrendi piloodid (04.12.2026, SEIS §2.8): sama 2 500 lk valim (data/kurrent_pilot, build_kurrent_pilot.py),
# v7 retsept (r=64, 2 epohhi, LR 2e-4, bf16), holdout = v7 holdout 270. Ainus muutuja piloodi kohta:
#   A = v7 retsept muutmata (kontroll)
#   B = + visual.merger LoRA (--merger)
#   C = alusmudel unsloth/Qwen3.5-9B-Base (chat template instruct-mudelilt)
#
#   sbatch pilot.sbatch A --test      # ~15 min: parameetrid, merger-tensorid, template, tipumälu
#   sbatch pilot.sbatch B
#   sbatch pilot.sbatch C --resume    # jätka viimasest checkpointist
#
# Prognoos (v7: 16,8 s/samm H200-l): 625 sammu ≈ 2,9 h + laadimine ≈ 3,2 h ≈ 7 € piloot.
# Epohh-1 adapter salvestub eraldi (checkpoints-…/epohh-1-adapter) → hinnata saab ka 1 epohhi.
#SBATCH --job-name=kurrent-pilot
#SBATCH --partition=gpu
#SBATCH -A ealloc_meelis-fri
#SBATCH -N 1 -n 1
#SBATCH --gpus-per-task=h200-141g:1
#SBATCH --cpus-per-task=10
#SBATCH --mem=64G
#SBATCH --time=0-05:00:00
#SBATCH --output=logs/pilot-%j.log

set -euo pipefail
V="${1:?anna piloot: A, B või C}"; shift
case "$V" in
    A) LIPUD="--name=pilot-a" ;;
    B) LIPUD="--name=pilot-b --merger" ;;
    C) LIPUD="--name=pilot-c --base=unsloth/Qwen3.5-9B-Base" ;;
    *) echo "tundmatu piloot: $V"; exit 2 ;;
esac
cd ~/qwen3.5
module load cuda/12.1.0

TOO=runs/pilot-${V,,}
mkdir -p "$TOO/models"
ln -sfn ~/qwen3.5/data "$TOO/data"
ln -sfn ~/qwen3.5/scripts "$TOO/scripts"
cd "$TOO"
echo "piloot $V: $LIPUD $*"

nvidia-smi --query-gpu=name,memory.total --format=csv
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw,temperature.gpu \
    --format=csv -l 60 >> gpu-$SLURM_JOB_ID.csv &
SMI=$!

export PYTHONUNBUFFERED=1
export HF_HUB_OFFLINE=1   # mudelid peavad olema vahemälus (Base: laadi login-sõlmes alla enne)
rc=0
~/qwen3.5/venv/bin/python scripts/train_kurrent.py --16bit --workers=8 --data-dir=data/kurrent_pilot \
    $LIPUD "$@" 2>&1 | grep --line-buffered -vE "gcc|warning: " || rc=${PIPESTATUS[0]}
kill $SMI || true
echo "väljumiskood: $rc"
exit $rc
