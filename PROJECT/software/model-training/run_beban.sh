#!/usr/bin/env bash
# Satu container, satu model, beban bertahap Locust, subbab 3.4.3 proposal.
# Pemakaian:
#   MODE=gpu MODEL=mobilenet WORKERS=1 THREADS=4 bash run_beban.sh
#   MODE=cpu MODEL=efficientnet_lite0 WORKERS=2 THREADS=2 bash run_beban.sh
# Variabel: LEVELS HOLD BASE SETTLE CONC_MAX IMG LABEL, SAMPLER_INT detik antar cuplikan, 0 mematikan sampler
set -u
source "$(dirname "$0")/guard.sh"
MODE=${MODE:-gpu}; MODEL=${MODEL:-mobilenet}; WORKERS=${WORKERS:-1}; THREADS=${THREADS:-4}
LABEL=${LABEL:-${MODE}_${MODEL}_w${WORKERS}t${THREADS}}
export LEVELS=${LEVELS:-50,100,150,200,250,300,350,400,450,500}
export HOLD=${HOLD:-60} BASE=${BASE:-30} SETTLE=${SETTLE:-10} CONC_MAX=${CONC_MAX:-200}
SAMPLER_INT=${SAMPLER_INT:-10}
export SAMPLE=${IMG:-sample.jpg}
export OUT=outputs/beban_${LABEL}
IMAGE=usada-server; GPU="--gpus all"
if [ "$MODE" = cpu ]; then IMAGE=usada-server-cpu; GPU=""; fi
mkdir -p outputs
command -v locust >/dev/null || { echo "locust belum terpasang. Jalankan: pip install locust"; exit 1; }

suhu() {
  local c=""
  for z in /sys/class/thermal/thermal_zone*; do
    if [ "$(cat $z/type 2>/dev/null)" = "x86_pkg_temp" ]; then c=$(( $(cat $z/temp) / 1000 )); fi
  done
  echo "gpu=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>/dev/null) cpu=${c}"
}

docker rm -f usada >/dev/null 2>&1
docker run -d --name usada $GPU -p 7860:7860 -e ACTIVE_MODELS=$MODEL -e USE_YOLO=0 -e USE_GRADCAM=0 \
    -e GUNICORN_WORKERS=$WORKERS -e GUNICORN_THREADS=$THREADS $IMAGE >/dev/null
ok=0
for i in $(seq 1 120); do
  if curl -s localhost:7860/models/status | grep -q "${MODEL}"; then ok=1; break; fi
  sleep 2
done
if [ $ok -eq 0 ]; then echo "GAGAL: server tidak siap"; docker logs usada | tail -20; docker rm -f usada >/dev/null 2>&1; exit 1; fi
sleep $((15 + 10 * WORKERS))
echo "$(date +%T) $LABEL suhu_awal $(suhu)" | tee -a outputs/suhu_beban.txt

rm -f $OUT.stats.csv
SAMP=""
if [ "$SAMPLER_INT" != "0" ]; then
  ( while true; do
      s=$(docker stats --no-stream --format '{{.CPUPerc}},{{.MemUsage}}' usada 2>/dev/null)
      g=$(nvidia-smi --query-gpu=utilization.gpu,power.draw --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
      echo "$(date +%s.%N),${s},${g}" >> $OUT.stats.csv
      sleep $SAMPLER_INT
    done ) 9>&- &
  SAMP=$!
fi

locust -f locustfile.py --headless --host http://localhost:7860 --only-summary --loglevel WARNING > $OUT.locust.txt 2>&1
[ -n "$SAMP" ] && kill $SAMP 2>/dev/null

{
  echo "running=$(docker inspect -f '{{.State.Running}}' usada)"
  echo "oomkilled=$(docker inspect -f '{{.State.OOMKilled}}' usada)"
  echo "restarts=$(docker inspect -f '{{.RestartCount}}' usada)"
} > $OUT.container.txt
echo "$(date +%T) $LABEL suhu_akhir $(suhu)" | tee -a outputs/suhu_beban.txt
docker logs usada 2>&1 | tail -5 > $OUT.log.txt
docker rm -f usada >/dev/null 2>&1
python analisis_beban.py $OUT | tee $OUT.txt
