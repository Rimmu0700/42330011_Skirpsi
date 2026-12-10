#!/usr/bin/env bash
# Membagi ulang dengan groups.csv berjeda tertentu, augmentasi, melatih kedua model, lalu evaluasi.
# Hasil tiap jeda disimpan di ~/hasil_ukur/jeda<detik>.
# Pemakaian: GAPS="10 20" bash ulang_pipeline.sh
set -u
source "$(dirname "$0")/guard.sh"
cd ~/Gandiva-Protocol-main/PROJECT/software/model-training
source venv/bin/activate

GAPS=${GAPS:-10}
for g in $GAPS; do
  if [ ! -f outputs/groups_jeda${g}.csv ]; then echo "GAGAL: outputs/groups_jeda${g}.csv tidak ada. Jalankan analisis_grup.py."; exit 1; fi
  echo "### jeda ${g} detik, mulai $(date +%T)"
  cp outputs/groups_jeda${g}.csv dataset_source/groups.csv
  rm -rf dataset_split dataset_augmented outputs/mobilenet outputs/efficientnet_lite0 outputs/comparison

  echo "--- membagi data"
  python split_dataset.py 2>&1 | tee split_log_jeda${g}.txt
  if [ "${PIPESTATUS[0]}" != "0" ]; then echo "GAGAL pada pembagian data"; exit 1; fi
  echo "--- augmentasi  $(date +%T)"
  PYTHONHASHSEED=0 python augmentation.py > augmentasi_log_jeda${g}.txt 2>&1 || { echo "GAGAL pada augmentasi"; tail -5 augmentasi_log_jeda${g}.txt; exit 1; }
  tail -3 augmentasi_log_jeda${g}.txt
  echo "--- pelatihan  $(date +%T)"
  python train.py > train_log_jeda${g}.txt 2>&1 || { echo "GAGAL pada pelatihan"; tail -5 train_log_jeda${g}.txt; exit 1; }
  echo "--- evaluasi  $(date +%T)"
  python evaluate.py > eval_log_jeda${g}.txt 2>&1 || { echo "GAGAL pada evaluasi"; tail -5 eval_log_jeda${g}.txt; exit 1; }
  grep -E "EVALUATING|Test Accuracy|Test F1" eval_log_jeda${g}.txt

  hasil=~/hasil_ukur/jeda${g}
  mkdir -p $hasil
  cp -r outputs/mobilenet outputs/efficientnet_lite0 outputs/comparison $hasil/ 2>/dev/null
  cp dataset_split/split_manifest.json dataset_source/groups.csv split_log_jeda${g}.txt train_log_jeda${g}.txt eval_log_jeda${g}.txt $hasil/
  echo "### jeda ${g} detik selesai $(date +%T), hasil di $hasil"
done
echo "PIPELINE SELESAI $(date +%T)"
