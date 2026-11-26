model-training
==============

Training, evaluation and server code for comparing MobileNetV3-Small and
EfficientNet-Lite0 on 17 Usada Bali medicinal plant species. The server runs
the models, a Flutter app on the phone only sends photos and shows results.
Lives at `PROJECT/software/model-training/`.

Files
-----

- `config.py` dataset paths, class names, model list, hyperparameters
- `split_dataset.py`, `augmentation.py`, `dataset.py` dataset pipeline, split 70:30 (latih:uji)
- `model.py` builders for both architectures
- `train.py` trains every model in MODEL_LIST, no arguments needed
- `evaluate.py` test metrics, confusion matrices, params, FLOPs, latency, GPU memory
- `app.py` Flask server with `POST /predict` and `GET /models/status`
- `Dockerfile` CPU image, `Dockerfile.gpu` GPU image, both listen on port 7860
- `measure_server.py` throughput, CPU, RAM and power while the server answers requests

Train and evaluate
------------------

Put the images in `dataset_source/<class folder>/`, one folder per species,
folder names equal to CLASS_NAMES. This folder is gitignored.

Create the venv with `python3 -m venv venv`, activate it with
`source venv/bin/activate`, then run `pip install torch torchvision` and
`pip install -r requirements.txt`. After that run, in this order,
`python split_dataset.py`, `python augmentation.py`, `python train.py` and
`python evaluate.py`.

Data split
----------

Data dibagi 70:30 (latih:uji) dan tidak ada himpunan validasi terpisah, sesuai proposal subbab 3.3.4.
`split_dataset.py` memisahkan data per spesies dan, bila ada `dataset_source/groups.csv` dengan kolom
`file,individu`, juga per individu tanaman sehingga satu individu tidak terbelah antara latih dan uji.
Tanpa `groups.csv` setiap citra dianggap individu sendiri dan skrip memberi peringatan.
Daftar pembagian tersimpan di `dataset_split/split_manifest.json`.

Untuk early stopping dan penjadwal learning rate, `dataset.py` mengambil validasi dari DALAM 70% data latih
dengan stratified K-fold (`CV_FOLDS = 5`, lipatan dipilih lewat `CV_FOLD` di `config.py`). Augmentasi offline
dilakukan setelah pembagian, dan seluruh salinan satu citra asal berada pada lipatan yang sama, jadi tidak ada
kebocoran ke validasi. Validasi hanya memakai citra asli. Data uji 30% hanya dipakai `evaluate.py`.

Belum ada: loop penuh 5 lipatan untuk penyetelan learning rate, pelatihan ulang pada seluruh 70% data latih,
dan pengulangan lima seed seperti pada subbab 3.3.8. Saat ini satu lipatan dipakai per pelatihan.

Checkpoints land in `outputs/<model>/checkpoints/best_model.pth`, with the model
folders named `mobilenet` and `efficientnet_lite0`. The `outputs/` folder is
gitignored because checkpoints are large binaries.

Server
------

Build the image with `docker build -t usada-server .` and start it with
`docker run -d --name usada -p 7860:7860 usada-server`.

The server expects the checkpoints and the YOLO weights inside the image. Run
`ipconfig` or `ip a` on the laptop to find its address and give it to the phone.

Request: `POST /predict` with JSON `{"image": "data:image/jpeg;base64,..."}`.
Response: `global_status.accepted` plus `models.<name>.predicted`,
`confidence` from 0 to 1, and `inference_ms`.

Optional environment variables, all default to the full pipeline:
`ACTIVE_MODELS=mobilenet`, `USE_YOLO=0`, `USE_GRADCAM=0`.

Measuring
---------

The Dockerfile uses CPU-only PyTorch. For GPU measurements build `Dockerfile.gpu`
and run with `--gpus all`. See the header of `measure_server.py`.
