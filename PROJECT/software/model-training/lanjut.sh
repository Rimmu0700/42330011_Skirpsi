#!/usr/bin/env bash
# Dijalankan setelah uji pendahuluan selesai. Memutuskan konfigurasi, lalu mengulang run yang tercemar.
set -u
source "$(dirname "$0")/guard.sh"
cd ~/Gandiva-Protocol-main/PROJECT/software/model-training
source venv/bin/activate

if [ "${SKIP_PUTUSAN:-0}" = "1" ]; then
  echo "Keputusan dilewati secara sadar: 1x4 dipakai sebagai batasan yang dicatat."
  python putuskan.py || true
else
  python putuskan.py || { echo "Berhenti: lihat pesan di atas."; exit 1; }
fi

echo "### A. grid halus GPU yang tercemar diulang  $(date +%T)"
for pair in "efficientnet_lite0 1" "mobilenet 1" "mobilenet 2"; do
  set -- $pair
  MODE=gpu MODEL=$1 WORKERS=1 THREADS=4 LEVELS=70,80,90,100,110,120 LABEL=halus_gpu_${1}_s$2 bash run_beban.sh
  sleep 120
done

echo "### B. uji beban CPU sesi 2 dan 3  $(date +%T)"
for s in 2 3; do
  for m in $(printf '%s\n' mobilenet efficientnet_lite0 | shuf); do
    MODE=cpu MODEL=$m WORKERS=1 THREADS=4 LABEL=cpu_${m}_s$s bash run_beban.sh
    sleep 120
  done
done
echo "LANJUT SELESAI $(date +%T)"
