import os
import csv
import json
import shutil
import random
from collections import defaultdict
from pathlib import Path
from config import (
    DATA_SOURCE, DATA_SPLIT, TRAIN_DIR, TEST_DIR,
    TRAIN_RATIO, TEST_RATIO, GROUPS_CSV,
    CLASS_NAMES, RANDOM_SEED
)

IMG_EXT = (".jpg", ".jpeg", ".png")


def validate_source_folders():
    print("======================================================================")
    print("DATASET FOLDER STRUCTURE VALIDATION")
    print("======================================================================")
    if not os.path.exists(DATA_SOURCE):
        raise FileNotFoundError(f"Source folder dataset_source not found at {DATA_SOURCE}")
    actual_folders = set(f for f in os.listdir(DATA_SOURCE) if os.path.isdir(os.path.join(DATA_SOURCE, f)))
    expected_folders = set(CLASS_NAMES)
    missing = expected_folders - actual_folders
    extra = actual_folders - expected_folders
    if missing:
        print("\n[ERROR] The following folders are defined in CLASS_NAMES but MISSING in dataset_source:")
        for f in missing:
            print(f"    - {f}")
        raise FileNotFoundError("Verify CLASS_NAMES spelling in config.py; it must be exact and case-sensitive.")
    if extra:
        print("\n[INFO] The following folders EXIST in dataset_source but will be IGNORED:")
        for f in sorted(extra):
            print(f"    - {f} (skipped)")
    print(f"\n[OK] All {len(CLASS_NAMES)} class directories have been successfully located.\n")


def create_split_dirs():
    for split in [TRAIN_DIR, TEST_DIR]:
        for cls in CLASS_NAMES:
            Path(os.path.join(split, cls)).mkdir(parents=True, exist_ok=True)
    print("[INFO] Target split directories created successfully.")


def load_groups() -> dict:
    """Baca groups.csv dengan kolom kelas,file,individu. Mengembalikan {(kelas, file): id_kelompok}.
    Kunci memuat nama kelas karena nama berkas seperti IMG_001.JPG berulang di banyak kelas."""
    mapping = {}
    if not os.path.exists(GROUPS_CSV):
        return mapping
    with open(GROUPS_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            mapping[(row["kelas"].strip(), row["file"].strip())] = row["individu"].strip()
    print(f"[INFO] groups.csv terbaca: {len(mapping)} citra memiliki identitas individu.")
    return mapping


def split_class(files: list, groups: dict, rng: random.Random, cls: str):
    """Stratified group split untuk satu kelas. Citra satu individu selalu berada di satu bagian."""
    by_group = defaultdict(list)
    for fname in files:
        gid = groups.get((cls, fname), f"__single__{fname}")
        by_group[gid].append(fname)
    group_ids = sorted(by_group)
    rng.shuffle(group_ids)

    n_total = len(files)
    n_train_target = round(n_total * TRAIN_RATIO)
    train_files, test_files = [], []
    for gid in group_ids:
        members = by_group[gid]
        # satu kelompok masuk latih bila itu membuat jumlah latih lebih dekat ke target 70 persen
        if abs(len(train_files) + len(members) - n_train_target) <= abs(len(train_files) - n_train_target):
            train_files.extend(members)
        else:
            test_files.extend(members)
    if not test_files and len(group_ids) > 1:
        last = by_group[group_ids[-1]]
        train_files = [f for f in train_files if f not in last]
        test_files = list(last)
    return train_files, test_files, len(group_ids)


def split_dataset():
    rng = random.Random(RANDOM_SEED)
    groups = load_groups()
    if not groups:
        print("[WARNING] groups.csv tidak ditemukan. Setiap citra dianggap individu terpisah, "
              "sehingga ada risiko kebocoran data antar bagian. Lengkapi groups.csv untuk split berkelompok.")

    total_per_class = {}
    manifest = {"ratio": f"{int(TRAIN_RATIO*100)}:{int(TEST_RATIO*100)}", "seed": RANDOM_SEED, "classes": {}}

    for cls in CLASS_NAMES:
        source_cls_dir = os.path.join(DATA_SOURCE, cls)
        if not os.path.exists(source_cls_dir):
            print(f"[WARNING] Directory not found: {source_cls_dir}")
            continue
        all_files = sorted(f for f in os.listdir(source_cls_dir) if f.lower().endswith(IMG_EXT))
        if len(all_files) == 0:
            print(f"[WARNING] No image assets found in: {source_cls_dir}")
            continue

        train_files, test_files, n_groups = split_class(all_files, groups, rng, cls)
        if not test_files:
            raise SystemExit(f"[ERROR] Kelas {cls} hanya {n_groups} kelompok sehingga tidak ada data uji. "
                             "Pakai jeda waktu yang lebih kecil pada groups.csv.")
        if groups and n_groups < 4:
            print(f"[PERINGATAN] Kelas {cls} hanya {n_groups} kelompok. Pembagian 70:30 kurang bermakna untuk kelas ini.")

        for fname in train_files:
            shutil.copy(os.path.join(source_cls_dir, fname), os.path.join(TRAIN_DIR, cls, fname))
        for fname in test_files:
            shutil.copy(os.path.join(source_cls_dir, fname), os.path.join(TEST_DIR, cls, fname))

        total_per_class[cls] = {"total": len(all_files), "train": len(train_files), "test": len(test_files)}
        manifest["classes"][cls] = {"train": sorted(train_files), "test": sorted(test_files)}
        print(f"[SPLIT] {cls:38s} Total: {len(all_files):4d} | Train: {len(train_files):4d} | Test: {len(test_files):3d}")

    print("\n======================================================================")
    total_all = sum(v["total"] for v in total_per_class.values())
    total_train = sum(v["train"] for v in total_per_class.values())
    total_test = sum(v["test"] for v in total_per_class.values())

    print(f"[SUMMARY] Total dataset images : {total_all}")
    print(f"          Training subset      : {total_train} ({total_train/total_all*100:.1f}%)")
    print(f"          Testing subset       : {total_test} ({total_test/total_all*100:.1f}%)")

    min_test = min(v["test"] for v in total_per_class.values())
    if min_test < 5:
        print(f"\n[WARNING] Ada kelas dengan data uji hanya {min_test} citra, di bawah 5.")

    with open(os.path.join(DATA_SPLIT, "split_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("[INFO] Dataset split selesai. Berkas sumber tidak diubah. Daftar pembagian disimpan di split_manifest.json.")
    print("[INFO] Pembagian yang sama dipakai oleh MobileNetV3-Small dan EfficientNet-Lite0.")
    print("======================================================================")
    return total_per_class


if __name__ == "__main__":
    validate_source_folders()
    create_split_dirs()
    split_dataset()
