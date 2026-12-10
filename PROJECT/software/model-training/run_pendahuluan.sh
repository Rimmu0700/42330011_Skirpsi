#!/usr/bin/env bash
# Uji pendahuluan konfigurasi worker dan thread gunicorn. Satu model, 50 koneksi, 40 detik per konfigurasi.
# Pemakaian: bash run_pendahuluan.sh     atau   CONFIGS="1x4 2x2" MODE=cpu bash run_pendahuluan.sh
set -u
source "$(dirname "$0")/guard.sh"
MODE=${MODE:-gpu}; MODEL=${MODEL:-mobilenet}; CONFIGS=${CONFIGS:-"1x4 2x2 2x4 3x2 4x1"}
mkdir -p outputs
rm -f outputs/pendahuluan_${MODE}_${MODEL}.txt
for c in $CONFIGS; do
  w=${c%x*}; t=${c#*x}
  L=pend_${MODE}_${MODEL}_w${w}t${t}
  echo "=== $MODE $MODEL worker=$w thread=$t ==="
  LEVELS=50 HOLD=40 BASE=10 SETTLE=10 CONC_MAX=50 SAMPLER_INT=5 MODE=$MODE MODEL=$MODEL WORKERS=$w THREADS=$t LABEL=$L bash run_beban.sh > /dev/null 2>&1
  echo "worker=$w thread=$t | $(python analisis_beban.py outputs/beban_$L --baris 2>&1 | tail -1)" | tee -a outputs/pendahuluan_${MODE}_${MODEL}.txt
  sleep 60
done
echo
echo "Ringkasan:"; cat outputs/pendahuluan_${MODE}_${MODEL}.txt
