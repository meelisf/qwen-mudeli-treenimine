#!/bin/bash
# Trükimudeli treening H200-l: absoluutne <f> (VUTT ADR 0077), retsept nagu print-base-r64-mi-vl-20261006.
# Puhas baas unsloth/Qwen3.5-9B, r=64, --keep-m-italics, --valitud-lehekyljed (Lexicon 21–440 + Ianua, kreeka).
# Töökaust runs/print-f: data → ~/qwen3.5/data, scripts → ~/qwen3.5/scripts, models/ = väljund + checkpointid.
#   sbatch train_print.sbatch --test     # 5 sammu, ei salvesta
#   sbatch train_print.sbatch            # täistreening
#SBATCH --job-name=print-f
#SBATCH --partition=gpu
#SBATCH -A ealloc_meelis-fri
#SBATCH -N 1 -n 1
#SBATCH --gpus-per-task=h200-141g:1
#SBATCH --cpus-per-task=10
#SBATCH --mem=64G
#SBATCH --time=2-00:00:00
#SBATCH --output=logs/train-print-f-%j.log
set -euo pipefail
cd ~/qwen3.5
module load cuda/12.1.0
TOO=runs/print-f
mkdir -p "$TOO/models" logs
ln -sfn ~/qwen3.5/data "$TOO/data"
ln -sfn ~/qwen3.5/scripts "$TOO/scripts"
cd "$TOO"
echo "skriptid: LOSS $(cat scripts/.REVISION_LOSS)"
nvidia-smi --query-gpu=name,memory.total --format=csv
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw,temperature.gpu \
    --format=csv -l 60 >> gpu-$SLURM_JOB_ID.csv &
SMI=$!
export PYTHONUNBUFFERED=1
rc=0
~/qwen3.5/venv/bin/python scripts/train_markup.py \
    --base=unsloth/Qwen3.5-9B --lora-rank=64 --keep-m-italics --valitud-lehekyljed "$@" || rc=$?
kill $SMI 2>/dev/null || true
exit $rc
