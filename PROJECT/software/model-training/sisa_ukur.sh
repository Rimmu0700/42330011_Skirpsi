#!/usr/bin/env bash
# Sisa pengukuran: sesi kedua model aktif, lalu VRAM per model di proses terpisah.
set -u
source "$(dirname "$0")/guard.sh"
cd ~/Gandiva-Protocol-main/PROJECT/software/model-training
source venv/bin/activate

echo "### 1. sesi kedua model aktif, serial  $(date +%T)"
MODE=both COOL=120 bash run_sesi.sh 2>&1 | tee run_both.txt

echo "### 2. VRAM per model, proses terpisah  $(date +%T)"
cp outputs/measure_model_cuda.json outputs/measure_model_cuda_dua_model.json
for m in mobilenet efficientnet_lite0; do
  python measure_model.py --models $m --sessions 3 --cooldown 5 > outputs/log_vram_$m.txt 2>&1
  cp outputs/measure_model_cuda.json outputs/measure_model_cuda_$m.json
  sleep 30
done
cp outputs/measure_model_cuda_dua_model.json outputs/measure_model_cuda.json
echo "SISA UKUR SELESAI $(date +%T)"
