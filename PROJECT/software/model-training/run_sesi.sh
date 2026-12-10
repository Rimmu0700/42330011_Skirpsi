#!/usr/bin/env bash
# Seri pengukuran server, dua lintasan per container.
#   Lintasan A, bersih: tanpa sampler, untuk throughput dan latensi p50, p95, p99
#   Lintasan B, sumber daya: docker stats dan nvidia-smi tiap 2 detik
# Pemakaian: MODE=gpu bash run_sesi.sh     MODE: gpu, cpu, both, full
set -u
source "$(dirname "$0")/guard.sh"
MODE=${MODE:-gpu}; SESI=${SESI:-3}; COOL=${COOL:-120}; IMG=${IMG:-sample.jpg}; NB=${NB:-2000}
IMAGE=usada-server; GPU="--gpus all"; YOLO=0; CAM=0
case $MODE in
  cpu)  IMAGE=usada-server-cpu; GPU="" ;;
  full) YOLO=1; CAM=1 ;;
esac
if [ "$MODE" = gpu ] || [ "$MODE" = cpu ]; then MODELS="mobilenet efficientnet_lite0"; else MODELS="mobilenet,efficientnet_lite0"; fi
mkdir -p outputs

suhu() {
  local c=""
  for z in /sys/class/thermal/thermal_zone*; do
    if [ "$(cat $z/type 2>/dev/null)" = "x86_pkg_temp" ]; then c=$(( $(cat $z/temp) / 1000 )); fi
  done
  echo "gpu=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) cpu=${c}"
}

for s in $(seq 1 $SESI); do
  for m in $(printf '%s\n' $MODELS | shuf); do
    label="${MODE}_${m//,/_}_s${s}"
    echo "=== sesi $s dari $SESI, mode $MODE, model $m ==="
    docker rm -f usada >/dev/null 2>&1
    docker run -d --name usada $GPU -p 7860:7860 -e ACTIVE_MODELS=$m -e USE_YOLO=$YOLO -e USE_GRADCAM=$CAM -e GUNICORN_WORKERS=${WORKERS:-1} -e GUNICORN_THREADS=${THREADS:-4} $IMAGE >/dev/null
    ok=0
    for i in $(seq 1 120); do
      if curl -s localhost:7860/models/status | grep -q "${m%%,*}"; then ok=1; break; fi
      sleep 2
    done
    if [ $ok -eq 0 ]; then
      echo "GAGAL: server tidak siap"; docker logs usada | tail -20; docker rm -f usada >/dev/null 2>&1; continue
    fi
    sleep 15
    echo "$(date +%T) $label suhu_awal $(suhu)" | tee -a outputs/suhu_sesi.txt
    for n in 100 500 1000; do
      echo "  lintasan A, $n permintaan"
      python measure_server.py --image "$IMG" --container usada --label "${label}_A_n${n}" --requests $n --sampler off --idle-seconds 0 > /dev/null || echo "  galat pada A n=$n"
    done
    echo "  lintasan B, $NB permintaan dengan sampler"
    python measure_server.py --image "$IMG" --container usada --label "${label}_B" --requests $NB --sampler full --idle-seconds 20 > /dev/null || echo "  galat pada B"
    echo "$(date +%T) $label suhu_akhir $(suhu)" | tee -a outputs/suhu_sesi.txt
    docker rm -f usada >/dev/null 2>&1
    echo "  pendinginan ${COOL} detik"; sleep $COOL
  done
done
echo "Selesai. Hasil: outputs/measure_${MODE}_*.json"
