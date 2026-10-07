# software

Two subprojects for the Usada Bali medicinal plant identification research,
the mobile/backup-article track: EfficientNet-Lite0 added alongside
MobileNetV3-Small, deployed on-device via Android instead of the original
web app.

- **`model-training/`** — Python, PyTorch. Trains and compares
  MobileNetV3-Small and EfficientNet-Lite0 on 17 Usada Bali medicinal plant
  species, evaluates them, and exports the trained checkpoints to
  TensorFlow Lite for the Android app. Also contains the original Flask web
  app from the Scopus-track research (ResNet50/MobileNetV3-Small/ViT-Base16).
  See `model-training/README.md`.

- **`android-app/`** — Kotlin, Android Studio. Takes the exported `.tflite`
  models and runs classification entirely on-device. See
  `android-app/README.md` for the day-by-day build log.

## How they connect

```
model-training/train.py          -->  outputs/<model>/checkpoints/best_model.pth
model-training/export_tflite.py  -->  outputs/<model>/tflite_export/*.tflite + labels.txt
                                       |
                                       v  (copied in manually)
android-app/app/src/main/assets/ -->  mobilenet_v3_small.tflite, efficientnet_lite0.tflite, labels.txt
```

## Workflow

Each unit of work is one GitHub Issue and one branch, merged to `main` once
done, per the Gandiva Protocol workflow. See the root `README.md` for the
full protocol.
