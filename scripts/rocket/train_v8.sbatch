#!/bin/bash
# Kurrendi v8 (kitsas) treening H200-l (SEIS §3.4n): v7 retsept MUUTMATA (piloodid A/B/C 03.12), andmed data/kurrent_v8
# (v7 + vutt_kasikiri, vutt_vennaste, truk_vutt, Bozen, mkn, FONDUE, Frauen, Fanny; KURRENT_INSTRUCTION_V7).
# v7 kestis 23:01 h (19 987 lk) → v8 ~22 800 lk ≈ 26 h; töölimiit 48 h, katkemisel --resume.
#   sbatch train_v8.sbatch --test        # pikimad sammud, tipumälu + MAX_SEQ väljajäetud
#   sbatch train_v8.sbatch               # täistreening (2 epohhi)
#   sbatch train_v8.sbatch --resume      # jätka viimasest checkpointist
#SBATCH --job-name=kurrent-v8
#SBATCH --partition=gpu
#SBATCH -A ealloc_meelis-fri
#SBATCH -N 1 -n 1
#SBATCH --gpus-per-task=h200-141g:1
#SBATCH --cpus-per-task=10
#SBATCH --mem=64G
#SBATCH --time=2-00:00:00
#SBATCH --output=logs/train-v8-%j.log

set -euo pipefail
cd ~/qwen3.5
module load cuda/12.1.0

TOO=runs/v8
mkdir -p "$TOO/models"
ln -sfn ~/qwen3.5/data "$TOO/data"
ln -sfn ~/qwen3.5/scripts "$TOO/scripts"
cd "$TOO"

nvidia-smi --query-gpu=name,memory.total --format=csv
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw,temperature.gpu \
    --format=csv -l 60 >> gpu-$SLURM_JOB_ID.csv &
SMI=$!

export PYTHONUNBUFFERED=1
rc=0
~/qwen3.5/venv/bin/python scripts/train_kurrent.py --16bit --workers=8 --data-dir=data/kurrent_v8 "$@" 2>&1 \
    | grep --line-buffered -vE "gcc|warning: " || rc=${PIPESTATUS[0]}
kill $SMI || true
echo "väljumiskood: $rc"
exit $rc
