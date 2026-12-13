#!/bin/bash
# Kurrendi v5 treening H200-l (võrdlustest 13.10: workers 8, gc sees, bs 1 = 16,4 s/samm).
# Töökaust runs/v5: data → ~/qwen3.5/data (skripti vaikimisi data/kurrent_v5m), models/ = checkpointid.
#   sbatch train_v5.sbatch --test        # 5 pikimat sammu, tipumälu + MAX_SEQ väljajäetud
#   sbatch train_v5.sbatch               # täistreening (2 epohhi)
#   sbatch train_v5.sbatch --resume      # jätka viimasest checkpointist
#SBATCH --job-name=kurrent-v5
#SBATCH --partition=gpu
#SBATCH -A ealloc_meelis-fri
#SBATCH -N 1 -n 1
#SBATCH --gpus-per-task=h200-141g:1
#SBATCH --cpus-per-task=10
#SBATCH --mem=64G
#SBATCH --time=2-00:00:00
#SBATCH --output=logs/train-v5-%j.log

set -euo pipefail
cd ~/qwen3.5
module load cuda/12.1.0

TOO=runs/v5
mkdir -p "$TOO/models"
ln -sfn ~/qwen3.5/data "$TOO/data"  # skript: --data-dir vaikimisi data/kurrent_v5m
ln -sfn ~/qwen3.5/scripts "$TOO/scripts"
cd "$TOO"

nvidia-smi --query-gpu=name,memory.total --format=csv
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw,temperature.gpu \
    --format=csv -l 60 >> gpu-$SLURM_JOB_ID.csv &
SMI=$!

export PYTHONUNBUFFERED=1
rc=0
~/qwen3.5/venv/bin/python scripts/train_kurrent.py --16bit --workers=8 "$@" 2>&1 \
    | grep --line-buffered -vE "gcc|warning: " || rc=${PIPESTATUS[0]}
kill $SMI || true
echo "väljumiskood: $rc"
exit $rc
