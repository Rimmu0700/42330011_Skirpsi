from ultralytics import YOLOWorld
from pathlib import Path
import shutil, random

model = YOLOWorld("yolov8s-worldv2.pt")
model.set_classes(["leaf"])

src = Path("dataset_source")
out = Path("yolo_leaf")
imgs = [p for c in src.iterdir() if c.is_dir() for p in c.iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
random.seed(42)
random.shuffle(imgs)
imgs = imgs[:1500]
n_val = int(len(imgs) * 0.15)

kept = 0
for i, p in enumerate(imgs):
    r = model.predict(str(p), conf=0.30, verbose=False)[0]
    rows = [b for b in r.boxes.xywhn.tolist() if b[2] * b[3] >= 0.03]
    if not rows:
        continue
    split = "val" if i < n_val else "train"
    (out / "images" / split).mkdir(parents=True, exist_ok=True)
    (out / "labels" / split).mkdir(parents=True, exist_ok=True)
    name = f"{i}_{p.stem}"
    shutil.copy(p, out / "images" / split / f"{name}{p.suffix}")
    lines = [f"0 {x:.6f} {y:.6f} {w:.6f} {h:.6f}" for x, y, w, h in rows]
    (out / "labels" / split / f"{name}.txt").write_text("\n".join(lines))
    kept += 1

(out / "data.yaml").write_text(
    f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames:\n  0: leaf\n"
)
print(f"Gambar berlabel: {kept} dari {len(imgs)}")
