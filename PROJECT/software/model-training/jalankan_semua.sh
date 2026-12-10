#!/usr/bin/env bash
set -u
source "$(dirname "$0")/guard.sh"
cd ~/Gandiva-Protocol-main/PROJECT/software/model-training
source venv/bin/activate
if [ "$(docker ps -q | wc -l)" != "0" ]; then echo "Ada container lain berjalan, hentikan dulu."; docker ps; exit 1; fi
top -bn1 | head -4
powerprofilesctl set performance
sudo -n chmod -R a+r /sys/class/powercap/intel-rapl* 2>/dev/null

mkdir -p outputs/seri_beban_latar
mv outputs/measure_gpu_*.json outputs/measure_cpu_*.json outputs/suhu_sesi.txt outputs/seri_beban_latar/ 2>/dev/null
mv run_gpu.txt run_cpu.txt outputs/seri_beban_latar/ 2>/dev/null

echo "### 1. model, GPU dan CPU"
python measure_model.py > outputs/log_measure_model_cuda.txt 2>&1
python measure_model.py --device cpu > outputs/log_measure_model_cpu.txt 2>&1
tail -8 outputs/log_measure_model_cuda.txt
sleep 120

echo "### 2. server serial, GPU"
MODE=gpu COOL=120 bash run_sesi.sh 2>&1 | tee run_gpu.txt

echo "### 3. uji beban GPU, sesi 2 dan 3"
for s in 2 3; do
  for m in $(printf '%s\n' mobilenet efficientnet_lite0 | shuf); do
    MODE=gpu MODEL=$m WORKERS=1 THREADS=4 LABEL=gpu_${m}_s$s bash run_beban.sh
    sleep 120
  done
done 2>&1 | tee run_beban_gpu_s23.txt

echo "### 4. server serial, CPU"
MODE=cpu COOL=120 bash run_sesi.sh 2>&1 | tee run_cpu.txt

echo "### 5. uji beban CPU, sesi 1"
for m in $(printf '%s\n' mobilenet efficientnet_lite0 | shuf); do
  MODE=cpu MODEL=$m WORKERS=1 THREADS=4 LABEL=cpu_${m}_s1 bash run_beban.sh
  sleep 120
done 2>&1 | tee run_beban_cpu.txt
echo "SEMUA SELESAI $(date +%T)"
