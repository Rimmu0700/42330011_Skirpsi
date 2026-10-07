"""
export_tflite.py

Converts a trained PyTorch checkpoint (produced by train.py) into a
TensorFlow Lite (.tflite) model for on-device deployment in the Android app,
per BAB 3.3 of the proposal.

Pipeline: PyTorch checkpoint -> ONNX -> TensorFlow SavedModel -> TensorFlow Lite
The ONNX -> TFLite step uses onnx2tf, which converts in one pass and handles
the NCHW (PyTorch) -> NHWC (TensorFlow) transpose automatically.

WHY A SEPARATE ENVIRONMENT
This script needs `onnx`, `onnx2tf`, and `tensorflow` installed alongside
`onnxsim`/`onnx_graphsurgeon`. Those pin numpy/protobuf versions that can
conflict with torch + ultralytics in requirements.txt, so install from
requirements-export.txt in its own virtualenv rather than the training one:

    python -m venv venv-export
    source venv-export/bin/activate
    pip install -r requirements-export.txt

Usage
    python export_tflite.py mobilenet
    python export_tflite.py efficientnet_lite0 --quantize dynamic
    python export_tflite.py efficientnet_lite0 --quantize int8 --calib-samples 100
"""
import argparse
import os
import subprocess
import sys

import numpy as np
import torch

from config import get_output_dirs, IMAGE_SIZE, TRAIN_DIR, CLASS_NAMES, MEAN, STD
from model import build_model


def export_onnx(model_name: str, onnx_path: str) -> None:
    dirs = get_output_dirs(model_name)
    ckpt_path = dirs["best_model_path"]
    if not os.path.exists(ckpt_path):
        raise FileNotFoundError(f"No checkpoint for '{model_name}' at {ckpt_path}. Run train.py first.")

    model = build_model(model_name)
    checkpoint = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    state_dict = checkpoint.get("model_state", checkpoint) if isinstance(checkpoint, dict) else checkpoint
    model.load_state_dict(state_dict)
    model.eval()
    model.to("cpu")

    dummy_input = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    torch.onnx.export(
        model,
        dummy_input,
        onnx_path,
        input_names=["input"],
        output_names=["logits"],
        opset_version=13,
        dynamic_axes=None,
    )
    print(f"[EXPORT] Saved ONNX model to {onnx_path}")


def build_calibration_npy(npy_path: str, num_samples: int = 100) -> str:
    """Samples real training images, applies the SAME normalization used at
    training/PyTorch-inference time, and saves them as one NHWC float32
    .npy array for onnx2tf's INT8 calibration pass."""
    from PIL import Image
    import random

    samples = []
    for cls in CLASS_NAMES:
        cls_dir = os.path.join(TRAIN_DIR, cls)
        if not os.path.isdir(cls_dir):
            continue
        samples.extend(
            os.path.join(cls_dir, f) for f in os.listdir(cls_dir)
            if f.lower().endswith((".jpg", ".jpeg", ".png"))
        )

    if not samples:
        raise RuntimeError(
            f"No training images found under {TRAIN_DIR} for calibration. "
            "INT8 export needs the dataset present locally, not just a checkpoint."
        )

    random.seed(42)
    random.shuffle(samples)
    samples = samples[:num_samples]

    mean = np.array(MEAN, dtype=np.float32)
    std = np.array(STD, dtype=np.float32)
    batch = np.zeros((len(samples), IMAGE_SIZE, IMAGE_SIZE, 3), dtype=np.float32)

    for i, path in enumerate(samples):
        img = Image.open(path).convert("RGB").resize((IMAGE_SIZE, IMAGE_SIZE))
        arr = np.array(img, dtype=np.float32) / 255.0
        arr = (arr - mean) / std
        batch[i] = arr

    np.save(npy_path, batch)
    print(f"[EXPORT] Saved {len(samples)} calibration images to {npy_path}")
    return npy_path


def onnx_to_tflite(onnx_path: str, export_dir: str, quantize: str, calib_samples: int) -> None:
    cmd = ["onnx2tf", "-i", onnx_path, "-o", export_dir]

    if quantize == "int8":
        calib_npy = os.path.join(export_dir, "calibration_data.npy")
        build_calibration_npy(calib_npy, num_samples=calib_samples)
        cmd += ["-oiqt", "-cind", "input", calib_npy, "[[[[0.,0.,0.]]]]", "[[[[1.,1.,1.]]]]"]
    elif quantize == "dynamic":
        cmd.append("-odrqt")
    # "none" / "float16": a plain onnx2tf run already emits float32 and
    # float16 .tflite variants side by side with no extra flags.

    print(f"[EXPORT] Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0:
        print(
            "\n[ERROR] onnx2tf exited non-zero. If the failure mentions an unknown flag, "
            "run `onnx2tf -h` and compare against the flags used above -- this library "
            "renames quantization-related flags across releases."
        )
        sys.exit(result.returncode)
    print(f"[EXPORT] TFLite conversion output written to {export_dir}")


def main():
    parser = argparse.ArgumentParser(description="Export a trained checkpoint to TensorFlow Lite")
    parser.add_argument("model_name", choices=["mobilenet", "efficientnet_lite0"])
    parser.add_argument(
        "--quantize", choices=["none", "dynamic", "float16", "int8"], default="dynamic",
        help="Which .tflite variant to highlight. Default: dynamic",
    )
    parser.add_argument(
        "--calib-samples", type=int, default=100,
        help="Number of training images to sample for INT8 calibration (default: 100)",
    )
    args = parser.parse_args()

    dirs = get_output_dirs(args.model_name)
    export_dir = os.path.join(dirs["model_dir"], "tflite_export")
    os.makedirs(export_dir, exist_ok=True)
    onnx_path = os.path.join(export_dir, f"{args.model_name}.onnx")

    export_onnx(args.model_name, onnx_path)
    onnx_to_tflite(onnx_path, export_dir, args.quantize, args.calib_samples)

    labels_path = os.path.join(export_dir, "labels.txt")
    with open(labels_path, "w") as f:
        f.write("\n".join(CLASS_NAMES))
    print(f"[EXPORT] Wrote {labels_path} (class order must match the model's output indices)")

    print(f"\n[DONE] Check {export_dir} for the .tflite file(s).")
    print("Copy the chosen .tflite file plus labels.txt into the Android app's assets/ folder.")


if __name__ == "__main__":
    main()
