#!/bin/bash
# Võrdlustest: 30 sammu v4 retseptiga (bf16, bs1 x ga8), mõõdame s/samm, tipp-VRAM, GPU util.
# Kasutus: sbatch -w firefly1 --cpus-per-task=32 bench.sbatch [--batch=2 --grad-acc=4 --no-gc --workers=8]
#SBATCH --job-name=kurrent-bench
#SBATCH --partition=gpu
#SBATCH -A ealloc_meelis-fri
#SBATCH -N 1 -n 1
#SBATCH --gpus-per-task=1
#SBATCH --hint=nomultithread
#SBATCH --mem=120G
#SBATCH --time=01:00:00
#SBATCH --output=logs/bench-%j-%N.log

set -euo pipefail
cd ~/qwen3.5
module load cuda/12.1.0

# Iga töö oma kaustas — treeningskript kirjutab models/…-{kuupäev}, paralleeltööd põrkaksid
TOO=bench/$SLURM_JOB_ID
mkdir -p "$TOO/models"
ln -sfn ~/qwen3.5/data "$TOO/data"
ln -sfn ~/qwen3.5/scripts "$TOO/scripts"
cd "$TOO"

nvidia-smi --query-gpu=name,memory.total --format=csv
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw,temperature.gpu \
    --format=csv -l 15 > gpu.csv &
SMI=$!

export PYTHONUNBUFFERED=1
~/qwen3.5/venv/bin/python scripts/train_kurrent.py --16bit --steps=30 "$@" 2>&1 \
    | grep --line-buffered -vE "gcc|warning: " || true

kill $SMI || true
echo "--- GPU util (mediaan, keskm) ---"
awk -F', ' 'NR>1{gsub(/ %/,"",$2); print $2}' gpu.csv | sort -n \
    | awk '{a[NR]=$1; s+=$1} END{print "mediaan", a[int((NR+1)/2)], "keskm", s/NR, "n", NR}'
