#!/bin/bash
# Kurrendi v7 treening H200-l (24.11): sama retsept mis v5 (train_v5.sbatch), andmed data/kurrent_v7
# (v6 + ra_et + jogever_ilias + kantiana/klinger/vasar VUTT-ist, lehenumber <fw>, KURRENT_INSTRUCTION_V7).
#   sbatch train_v7.sbatch --test        # pikimad sammud, tipumälu + MAX_SEQ väljajäetud
#   sbatch train_v7.sbatch               # täistreening (2 epohhi)
#   sbatch train_v7.sbatch --resume      # jätka viimasest checkpointist
#SBATCH --job-name=kurrent-v7
#SBATCH --partition=gpu
#SBATCH -A ealloc_meelis-fri
#SBATCH -N 1 -n 1
#SBATCH --gpus-per-task=h200-141g:1
#SBATCH --cpus-per-task=10
#SBATCH --mem=64G
#SBATCH --time=2-00:00:00
#SBATCH --output=logs/train-v7-%j.log

set -euo pipefail
cd ~/qwen3.5
module load cuda/12.1.0

TOO=runs/v7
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
~/qwen3.5/venv/bin/python scripts/train_kurrent.py --16bit --workers=8 --data-dir=data/kurrent_v7 "$@" 2>&1 \
    | grep --line-buffered -vE "gcc|warning: " || rc=${PIPESTATUS[0]}
kill $SMI || true
echo "väljumiskood: $rc"
exit $rc
