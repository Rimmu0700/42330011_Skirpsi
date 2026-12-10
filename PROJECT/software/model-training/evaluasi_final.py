"""
Evaluasi klasifikasi final sesuai subbab 3.3.8 proposal.

  1. Penyetelan : untuk tiap model dan tiap learning rate awal 1e-3, 5e-4, 3e-4, 1e-4, stratified group 5-fold
                  cross-validation pada 70 persen data latih. Penghentian dini pada loss lipatan validasi.
                  Konfigurasi terbaik menurut rata-rata macro-F1 lipatan, epoch akhir sama dengan rata-rata epoch terbaik.
  2. Akhir      : model dilatih ulang pada seluruh 70 persen dengan lima seed, lalu diuji sekali pada 30 persen data uji.
                  Bila folder dataset_eksternal ada, citra di dalamnya diuji terpisah.

Semua peluang prediksi disimpan di hasil_final/jeda<gap>/*.npz. Statistik dihitung oleh analisis_final.py.
Skrip bisa dilanjutkan: pekerjaan yang hasilnya sudah ada dilewati.

Pemakaian:
    python evaluasi_final.py --smoke        uji cepat, 2 lipatan, 1 learning rate, 1 seed, 2 epoch
    python evaluasi_final.py --gap 10        evaluasi penuh
Catatan implementasi: pada pelatihan akhir tidak ada data validasi, jadi penurun learning rate memakai loss latih.
"""
import argparse
import gc
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader

from analisis_final import MODELS, NAMA, folder, pilih_konfigurasi
from config import (AUG_TRAIN_DIR, CLASS_NAMES, DEVICE, EARLY_STOP_PATIENCE, LR_FACTOR, LR_MIN, LR_PATIENCE,
                    NUM_EPOCHS, NUM_WORKERS, PIN_MEMORY, TEST_DIR, USE_CLASS_WEIGHTED_LOSS, WEIGHT_DECAY, get_hyperparams)
from dataset import PlantDataset, build_fold_map, source_stem, test_transform, train_transform, val_transform
from model import build_model
from train import autocast_ctx, build_class_weights, maybe_unfreeze, set_seed, train_one_epoch, validate_one_epoch

LRS = [1e-3, 5e-4, 3e-4, 1e-4]
SEEDS = [101, 202, 303, 404, 505]
EKSTERNAL_DIR = 'dataset_eksternal'
T0 = time.time()


def log(msg):
    print('[%6.1f menit] %s' % ((time.time() - T0) / 60.0, msg), flush=True)


def bersih():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def bangun_loader(fold, seed, batch_size, fold_map):
    """fold None berarti seluruh data latih tanpa validasi."""
    if fold is None:
        f_train, f_val = None, None
    else:
        def f_train(cls, fname):
            return fold_map[cls].get(source_stem(fname)) != fold

        def f_val(cls, fname):
            return fname.endswith('_orig.jpg') and fold_map[cls].get(source_stem(fname)) == fold

    train_ds = PlantDataset(root_dir=AUG_TRAIN_DIR, transform=train_transform, split='train', file_filter=f_train)
    train_ds.file_filter = None  # fungsi lokal tidak bisa di-pickle oleh worker DataLoader
    g = torch.Generator()
    g.manual_seed(seed)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=NUM_WORKERS,
                              pin_memory=PIN_MEMORY, drop_last=True, generator=g)
    val_ds = val_loader = None
    if f_val is not None:
        val_ds = PlantDataset(root_dir=AUG_TRAIN_DIR, transform=val_transform, split='val', file_filter=f_val)
        val_ds.file_filter = None
        val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=NUM_WORKERS, pin_memory=PIN_MEMORY)
    return train_loader, val_loader, val_ds


@torch.no_grad()
def prediksi(model, dataset, batch_size=32):
    model.eval()
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=NUM_WORKERS, pin_memory=PIN_MEMORY)
    keluar = []
    for x, _ in loader:
        with autocast_ctx():
            logits = model(x.to(DEVICE, non_blocking=True))
        keluar.append(torch.softmax(logits.float(), dim=1).cpu())
    probs = torch.cat(keluar).numpy().astype(np.float32)
    labels = np.array([lab for _, lab in dataset.samples], dtype=np.int64)
    stems = np.array([os.path.relpath(p, dataset.root_dir) for p, _ in dataset.samples])
    return probs, labels, stems


def latih(model_name, lr, fold, seed, fold_map, epoch_tetap=None, maks_epoch=None):
    """Satu pelatihan. Dengan fold: penghentian dini pada loss validasi dan keluaran peluang validasi pada epoch terbaik.
    Tanpa fold: epoch_tetap epoch, model akhir adalah epoch terakhir."""
    set_seed(seed)
    batch_size = get_hyperparams(model_name)['batch_size']
    model = build_model(model_name)
    train_loader, val_loader, val_ds = bangun_loader(fold, seed, batch_size, fold_map)
    if USE_CLASS_WEIGHTED_LOSS:
        criterion = nn.CrossEntropyLoss(weight=build_class_weights())
    else:
        criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

    def buat_optimizer():
        return optim.Adam([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=WEIGHT_DECAY)

    def buat_scheduler(opt):
        return optim.lr_scheduler.ReduceLROnPlateau(opt, mode='min', factor=LR_FACTOR, patience=LR_PATIENCE, min_lr=LR_MIN)

    optimizer = buat_optimizer()
    scheduler = buat_scheduler(optimizer)
    n_epoch = epoch_tetap if epoch_tetap else NUM_EPOCHS
    if maks_epoch:
        n_epoch = min(n_epoch, maks_epoch)
    terbaik = {'loss': float('inf'), 'epoch': 0, 'state': None}
    tanpa_perbaikan = 0
    for epoch in range(1, n_epoch + 1):
        baru = maybe_unfreeze(model, model_name, epoch, lr)
        if baru is not None:
            optimizer = baru
            scheduler = buat_scheduler(optimizer)
        tr = train_one_epoch(model, train_loader, criterion, optimizer)
        if val_loader is not None:
            va = validate_one_epoch(model, val_loader, criterion)
            scheduler.step(va['loss'])
            log('    epoch %02d latih loss %.4f | val loss %.4f F1 %.4f' % (epoch, tr['loss'], va['loss'], va['f1']))
            if va['loss'] < terbaik['loss']:
                terbaik = {'loss': va['loss'], 'epoch': epoch,
                           'state': {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}}
                tanpa_perbaikan = 0
            else:
                tanpa_perbaikan += 1
                if tanpa_perbaikan >= EARLY_STOP_PATIENCE:
                    break
        else:
            scheduler.step(tr['loss'])
            if epoch % 5 == 0 or epoch == n_epoch:
                log('    epoch %02d latih loss %.4f' % (epoch, tr['loss']))

    hasil = {'model': model}
    if val_loader is not None:
        if terbaik['state'] is not None:
            model.load_state_dict(terbaik['state'])
        hasil['probs'], hasil['labels'], hasil['stems'] = prediksi(model, val_ds)
        hasil['best_epoch'] = terbaik['epoch'] or epoch
    return hasil


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gap', type=int, default=10)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--models', nargs='+', default=MODELS)
    args = ap.parse_args()

    d = folder(args.gap, args.smoke)
    os.makedirs(d, exist_ok=True)
    lrs = [3e-4] if args.smoke else LRS
    folds = [0, 1] if args.smoke else list(range(5))
    seeds = SEEDS[:1] if args.smoke else SEEDS
    maks_epoch = 2 if args.smoke else None
    classes = np.array(CLASS_NAMES)
    fold_map = build_fold_map()
    test_ds = PlantDataset(root_dir=TEST_DIR, transform=test_transform, split='test')
    ext_ds = None
    if os.path.isdir(EKSTERNAL_DIR):
        ext_ds = PlantDataset(root_dir=EKSTERNAL_DIR, transform=test_transform, split='ext')
        if len(ext_ds) == 0:
            ext_ds = None
    log('Perangkat %s, hasil ke %s, uji %d citra, eksternal %s' % (DEVICE, d, len(test_ds), len(ext_ds) if ext_ds else 'tidak ada'))
    if len(test_ds) == 0:
        sys.exit('Data uji kosong. Jalankan split_dataset.py dulu.')

    for model_name in args.models:
        log('=== %s: penyetelan ===' % NAMA.get(model_name, model_name))
        for lr in lrs:
            for fold in folds:
                path = os.path.join(d, 'cv_%s_lr%g_fold%d.npz' % (model_name, lr, fold))
                if os.path.exists(path):
                    continue
                log('  lr %g lipatan %d' % (lr, fold))
                r = latih(model_name, lr, fold, seed=SEEDS[0], fold_map=fold_map, maks_epoch=maks_epoch)
                np.savez(path, probs=r['probs'], labels=r['labels'], stems=r['stems'], classes=classes,
                         best_epoch=r['best_epoch'])
                del r
                bersih()

        lr_terbaik, epoch_akhir, tabel = pilih_konfigurasi(d, model_name, folds_expected=len(folds))
        if lr_terbaik is None:
            log('Penyetelan %s belum lengkap, berhenti.' % model_name)
            sys.exit(1)
        log('  terpilih lr %g, epoch akhir %d' % (lr_terbaik, epoch_akhir))

        log('=== %s: pelatihan akhir, %d seed ===' % (NAMA.get(model_name, model_name), len(seeds)))
        for idx, seed in enumerate(seeds):
            path = os.path.join(d, 'final_%s_seed%d.npz' % (model_name, idx))
            if os.path.exists(path):
                continue
            log('  seed %d, %d epoch' % (seed, epoch_akhir))
            r = latih(model_name, lr_terbaik, None, seed, fold_map, epoch_tetap=epoch_akhir, maks_epoch=maks_epoch)
            probs, labels, stems = prediksi(r['model'], test_ds)
            np.savez(path, probs=probs, labels=labels, stems=stems, classes=classes, epochs=epoch_akhir, lr=lr_terbaik)
            # bobot disimpan supaya foto eksternal atau himpunan tolak bisa diuji kemudian tanpa melatih ulang
            torch.save({k: v.detach().cpu() for k, v in r['model'].state_dict().items()},
                       os.path.join(d, 'final_%s_seed%d.pth' % (model_name, idx)))
            if ext_ds is not None:
                p2, l2, s2 = prediksi(r['model'], ext_ds)
                np.savez(os.path.join(d, 'ext_%s_seed%d.npz' % (model_name, idx)), probs=p2, labels=l2, stems=s2,
                         classes=classes, epochs=epoch_akhir, lr=lr_terbaik)
            acc = float((probs.argmax(1) == labels).mean())
            log('  seed %d selesai, akurasi uji %.4f' % (seed, acc))
            del r
            bersih()
    log('EVALUASI SELESAI. Jalankan: python analisis_final.py --gap %d%s' % (args.gap, ' --smoke' if args.smoke else ''))


if __name__ == '__main__':
    main()
