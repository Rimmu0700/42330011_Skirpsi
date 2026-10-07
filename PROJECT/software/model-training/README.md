---
title: Undiknas Usada
emoji: 🌿
colorFrom: green
colorTo: blue
sdk: docker
pinned: false
---

# model-training

Python side of the Usada Bali medicinal plant identification research.
Lives at `PROJECT/software/model-training/` in the SKRIPSI repo.

Trains and compares two lightweight architectures, MobileNetV3-Small and
EfficientNet-Lite0, on 17 Usada Bali medicinal plant species, then exports
the chosen checkpoints to TensorFlow Lite for the Android app at
`../android-app/`.

## Contents

- `config.py` — dataset paths, class names, model list, hyperparameters
- `dataset.py`, `augmentation.py`, `split_dataset.py` — dataset pipeline
- `model.py` — architecture builders (timm's `tf_efficientnet_lite0`,
  torchvision's `mobilenet_v3_small`)
- `train.py` — training loop, progressive unfreezing, early stopping
- `evaluate.py` — test-set metrics, confusion matrices, comparison charts
- `inference.py` — shared inference helpers
- `export_tflite.py` — converts a trained checkpoint to `.tflite` for the
  Android app (PyTorch -> ONNX -> TensorFlow Lite via `onnx2tf`)
- `app.py`, `templates/` — the Flask web app from the Scopus-track research
  (ResNet50/MobileNetV3-Small/ViT-Base/16 comparison); kept here as the
  original deliverable, separate from the Android backup-article track
- `requirements.txt` — training/web-app dependencies
- `requirements-export.txt` — separate env for `export_tflite.py` (keeps
  TensorFlow's dependency pins away from the PyTorch/ultralytics env)

## Running

```bash
python split_dataset.py
python train.py mobilenet
python train.py efficientnet_lite0
python evaluate.py
python export_tflite.py mobilenet --quantize dynamic
python export_tflite.py efficientnet_lite0 --quantize dynamic
```

Each `train.py`/`evaluate.py` run writes to `outputs/<model_name>/`,
checkpoints, metrics, and confusion matrices, which is gitignored for the
`.pth` files themselves (see `.gitignore`) but keeps the metrics/JSON/PDF
output so progress is visible in the repo history without bloating it with
binary weights.