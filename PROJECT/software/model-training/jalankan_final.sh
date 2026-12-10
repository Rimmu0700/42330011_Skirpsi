#!/usr/bin/env bash
# Evaluasi klasifikasi final: menyiapkan data bila perlu, melatih, lalu menganalisis.
# Pemakaian: SMOKE=1 bash jalankan_final.sh      uji cepat
#            GAP=10 bash jalankan_final.sh        evaluasi penuh, bisa dilanjutkan bila terputus
set -u
source "$(dirname "$0")/guard.sh"
cd ~/Gandiva-Protocol-main/PROJECT/software/model-training
source venv/bin/activate

GAP=${GAP:-10}
if [ ! -f outputs/groups_jeda${GAP}.csv ]; then echo "GAGAL: outputs/groups_jeda${GAP}.csv tidak ada. Jalankan analisis_grup.py."; exit 1; fi

if [ "$(cat dataset_split/.jeda 2>/dev/null)" != "$GAP" ] || [ ! -d dataset_augmented/train ]; then
  echo "### menyiapkan data untuk jeda ${GAP} detik, mulai $(date +%T)"
  cp outputs/groups_jeda${GAP}.csv dataset_source/groups.csv
  rm -rf dataset_split dataset_augmented
  python split_dataset.py 2>&1 | tee split_log_final_jeda${GAP}.txt
  if [ "${PIPESTATUS[0]}" != "0" ]; then echo "GAGAL pada pembagian data"; exit 1; fi
  echo "--- augmentasi  $(date +%T)"
  PYTHONHASHSEED=0 python augmentation.py > augmentasi_log_final_jeda${GAP}.txt 2>&1 || { echo "GAGAL pada augmentasi"; tail -5 augmentasi_log_final_jeda${GAP}.txt; exit 1; }
  echo $GAP > dataset_split/.jeda
else
  echo "### data jeda ${GAP} detik sudah siap, dilewati"
fi

ARGS="--gap $GAP"
if [ "${SMOKE:-0}" = "1" ]; then ARGS="$ARGS --smoke"; fi
echo "### evaluasi, mulai $(date +%T)"
python evaluasi_final.py $ARGS 2>&1 | tee -a evaluasi_final_jeda${GAP}.log
if [ "${PIPESTATUS[0]}" != "0" ]; then echo "GAGAL pada evaluasi, jalankan ulang perintah yang sama untuk melanjutkan"; exit 1; fi
python analisis_final.py $ARGS 2>&1 | tee analisis_final_jeda${GAP}.txt
echo "FINAL SELESAI $(date +%T)"
