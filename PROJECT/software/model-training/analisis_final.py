"""
Analisis evaluasi final, subbab 3.3.8 dan 3.4.2 proposal. Hanya membaca hasil yang disimpan evaluasi_final.py.

  Penyetelan  : rata-rata macro-F1 antar lipatan untuk tiap learning rate, konfigurasi terbaik, rata-rata epoch terbaik
  Uji akhir   : akurasi, macro-F1, presisi, recall, AUC satu lawan semua, Brier, rata-rata dan simpangan baku antar seed
  McNemar     : per seed, binomial eksak bila selisih kurang dari 25, chi-kuadrat dengan koreksi kontinuitas bila tidak
  Kesalahan   : pasangan spesies yang paling sering tertukar
  Uji eksternal bila ada berkas ext_*.npz, dilaporkan terpisah

Pemakaian: python analisis_final.py --gap 10
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np
from scipy.stats import binomtest, chi2
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support,
                             precision_score, recall_score, roc_auc_score)

MODELS = ['mobilenet', 'efficientnet_lite0']
NAMA = {'mobilenet': 'MobileNetV3-Small', 'efficientnet_lite0': 'EfficientNet-Lite0'}
GERBANG_F1 = 0.85
EPSILON_F1 = 0.02


def folder(gap, smoke=False):
    return os.path.join('hasil_final', 'smoke' if smoke else 'jeda%d' % gap)


def muat_cv(d, model):
    runs = {}
    for p in sorted(glob.glob(os.path.join(d, 'cv_%s_lr*_fold*.npz' % model))):
        m = re.search(r'_lr([\d.e-]+)_fold(\d+)\.npz$', p)
        lr, fold = float(m.group(1)), int(m.group(2))
        z = np.load(p, allow_pickle=False)
        probs, labels = z['probs'], z['labels']
        pred = probs.argmax(1)
        runs.setdefault(lr, []).append({
            'fold': fold,
            'f1': float(f1_score(labels, pred, average='macro', labels=np.unique(labels), zero_division=0)),
            'acc': float(accuracy_score(labels, pred)),
            'epoch': int(z['best_epoch']),
            'n': int(len(labels)),
        })
    return runs


def pilih_konfigurasi(d, model, folds_expected=5):
    """Learning rate dengan rata-rata macro-F1 lipatan tertinggi, dan rata-rata epoch terbaiknya."""
    runs = muat_cv(d, model)
    tabel = []
    for lr, rs in sorted(runs.items(), reverse=True):
        f1s = [r['f1'] for r in rs]
        tabel.append({
            'lr': lr, 'n_fold': len(rs),
            'f1_mean': float(np.mean(f1s)), 'f1_sd': float(np.std(f1s, ddof=1)) if len(f1s) > 1 else 0.0,
            'acc_mean': float(np.mean([r['acc'] for r in rs])),
            'epoch_mean': float(np.mean([r['epoch'] for r in rs])),
        })
    lengkap = [t for t in tabel if t['n_fold'] >= folds_expected]
    if not lengkap:
        return None, None, tabel
    terbaik = max(lengkap, key=lambda t: t['f1_mean'])
    return terbaik['lr'], max(1, int(round(terbaik['epoch_mean']))), tabel


def brier(probs, labels):
    onehot = np.eye(probs.shape[1])[labels]
    sq = (probs - onehot) ** 2
    return float(sq.sum(1).mean()), float(sq.mean())


def auc_macro(probs, labels):
    aucs = []
    for k in range(probs.shape[1]):
        y = (labels == k).astype(int)
        if y.sum() == 0 or y.sum() == len(y):
            continue
        aucs.append(roc_auc_score(y, probs[:, k]))
    return float(np.mean(aucs)), len(aucs)


def metrik(probs, labels):
    pred = probs.argmax(1)
    b, b_mse = brier(probs, labels)
    auc, n_auc = auc_macro(probs, labels)
    return {
        'acc': float(accuracy_score(labels, pred)),
        'f1': float(f1_score(labels, pred, average='macro', labels=np.unique(labels), zero_division=0)),
        'prec': float(precision_score(labels, pred, average='macro', labels=np.unique(labels), zero_division=0)),
        'rec': float(recall_score(labels, pred, average='macro', labels=np.unique(labels), zero_division=0)),
        'auc': auc, 'n_auc': n_auc, 'brier': b, 'brier_mse': b_mse,
    }


def mcnemar(benar_a, benar_b):
    b = int(np.sum(benar_a & ~benar_b))
    c = int(np.sum(~benar_a & benar_b))
    n = b + c
    if n == 0:
        return b, c, 1.0, 'tidak ada selisih'
    if n < 25:
        return b, c, float(binomtest(min(b, c), n, 0.5).pvalue), 'binomial eksak'
    stat = (abs(b - c) - 1) ** 2 / n
    return b, c, float(chi2.sf(stat, 1)), 'chi-kuadrat dengan koreksi'


def muat_prediksi(d, awalan, model):
    hasil = {}
    for p in sorted(glob.glob(os.path.join(d, '%s_%s_seed*.npz' % (awalan, model)))):
        idx = int(re.search(r'_seed(\d+)\.npz$', p).group(1))
        z = np.load(p, allow_pickle=False)
        hasil[idx] = {'probs': z['probs'], 'labels': z['labels'], 'stems': z['stems'], 'classes': z['classes'],
                      'epochs': int(z['epochs']), 'lr': float(z['lr'])}
    return hasil


def ms(v, dec=4):
    v = np.asarray(v, dtype=float)
    sd = v.std(ddof=1) if len(v) > 1 else 0.0
    return '%.*f ± %.*f' % (dec, v.mean(), dec, sd)


def laporan_set(judul, d, awalan, ringkasan, tulis_csv):
    data = {m: muat_prediksi(d, awalan, m) for m in MODELS}
    ada = [m for m in MODELS if data[m]]
    if not ada:
        return
    print('\n' + '=' * 100)
    print(judul)
    print('=' * 100)
    ringkasan[awalan] = {}
    for m in ada:
        seeds = sorted(data[m])
        mets = [metrik(data[m][s]['probs'], data[m][s]['labels']) for s in seeds]
        n = len(data[m][seeds[0]]['labels'])
        print('\n%s, %d seed, %d citra' % (NAMA[m], len(seeds), n))
        for k, label in [('acc', 'akurasi'), ('f1', 'macro-F1'), ('prec', 'presisi macro'), ('rec', 'recall macro'),
                         ('auc', 'AUC satu lawan semua'), ('brier', 'Brier, jumlah kelas'), ('brier_mse', 'Brier, MSE per entri')]:
            print('  %-24s %s' % (label, ms([x[k] for x in mets])))
        print('  per seed macro-F1        ' + ' '.join('%.4f' % x['f1'] for x in mets))
        f1m = float(np.mean([x['f1'] for x in mets]))
        print('  gerbang C1, macro-F1 minimal %.2f : %s' % (GERBANG_F1, 'LOLOS' if f1m >= GERBANG_F1 else 'GAGAL'))
        ringkasan[awalan][m] = {'seeds': seeds, 'metrik': mets, 'f1_mean': f1m}

        classes = [str(c) for c in data[m][seeds[0]]['classes']]
        K = len(classes)
        total = np.zeros((K, K), dtype=int)
        per_kelas = []
        for s in seeds:
            y, pr = data[m][s]['labels'], data[m][s]['probs'].argmax(1)
            total += confusion_matrix(y, pr, labels=list(range(K)))
            p_, r_, f_, sup = precision_recall_fscore_support(y, pr, labels=list(range(K)), zero_division=0)
            per_kelas.append((p_, r_, f_, sup))
        p_m, r_m, f_m = [np.mean([x[i] for x in per_kelas], axis=0) for i in range(3)]
        sup = per_kelas[0][3]
        print('\n  %-38s %6s %6s %6s %5s' % ('kelas, rata-rata antar seed', 'presisi', 'recall', 'F1', 'n'))
        for k in range(K):
            print('  %-38s %6.2f %6.2f %6.2f %5d' % (classes[k][:38], p_m[k], r_m[k], f_m[k], sup[k]))
        pasangan = sorted(((total[i, j] / len(seeds), i, j) for i in range(K) for j in range(K) if i != j and total[i, j] > 0), reverse=True)[:10]
        print('\n  Pasangan paling sering tertukar, rata-rata citra per seed:')
        for v, i, j in pasangan:
            print('   %5.1f  %-30s -> %s' % (v, classes[i][:30], classes[j][:30]))
        if tulis_csv:
            np.savetxt(os.path.join(d, 'confusion_%s_%s.csv' % (awalan, m)), total, fmt='%d', delimiter=',',
                       header=','.join('"%s"' % c for c in classes), comments='')

    if all(data[m] for m in MODELS):
        a, b = MODELS
        print('\nUji McNemar per seed, %s melawan %s' % (NAMA[a], NAMA[b]))
        print('  %-5s %9s %9s %10s %-28s %s' % ('seed', 'hanya A', 'hanya B', 'nilai p', 'jenis uji', 'arah'))
        arah_semua, p_semua = [], []
        for s in sorted(set(data[a]) & set(data[b])):
            if not np.array_equal(data[a][s]['stems'], data[b][s]['stems']):
                print('  seed %d: urutan citra uji berbeda, McNemar dilewati' % s)
                continue
            ya, yb = data[a][s]['labels'], data[b][s]['labels']
            ba = data[a][s]['probs'].argmax(1) == ya
            bb = data[b][s]['probs'].argmax(1) == yb
            n_b, n_c, p, jenis = mcnemar(ba, bb)
            arah = 'A lebih baik' if n_b > n_c else ('B lebih baik' if n_c > n_b else 'sama')
            print('  %-5d %9d %9d %10.4g %-28s %s' % (s, n_b, n_c, p, jenis, arah))
            arah_semua.append(arah)
            p_semua.append(p)
        if arah_semua:
            bermakna = all(p < 0.05 for p in p_semua) and len(set(arah_semua)) == 1 and arah_semua[0] != 'sama'
            print('  Aturan proposal: bermakna bila p < 0,05 dan arah sama pada seluruh seed. Hasil: %s' % (
                'BERMAKNA, %s' % arah_semua[0] if bermakna else 'TIDAK memenuhi'))
            ringkasan[awalan]['mcnemar'] = {'p': p_semua, 'arah': arah_semua, 'bermakna': bool(bermakna)}
        if all(m in ringkasan[awalan] for m in MODELS):
            sel = ringkasan[awalan][b]['f1_mean'] - ringkasan[awalan][a]['f1_mean']
            print('  Selisih macro-F1, B dikurangi A: %+.4f, toleransi C1 %.2f -> %s' % (
                sel, EPSILON_F1, 'setara' if abs(sel) <= EPSILON_F1 else 'berbeda'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gap', type=int, default=10)
    ap.add_argument('--smoke', action='store_true')
    args = ap.parse_args()
    d = folder(args.gap, args.smoke)
    if not os.path.isdir(d):
        sys.exit('Folder %s tidak ada. Jalankan evaluasi_final.py dulu.' % d)
    ringkasan = {'jeda': args.gap}
    folds_expected = 2 if args.smoke else 5

    print('=' * 100)
    print('PENYETELAN, stratified group 5-fold cross-validation pada data latih, jeda %d detik' % args.gap)
    print('=' * 100)
    ringkasan['cv'] = {}
    for m in MODELS:
        lr, ep, tabel = pilih_konfigurasi(d, m, folds_expected)
        if not tabel:
            continue
        print('\n%s' % NAMA[m])
        print('  %-9s %6s %18s %10s %12s' % ('lr awal', 'lipatan', 'macro-F1', 'akurasi', 'epoch terbaik'))
        for t in tabel:
            tanda = '  <- terpilih' if lr is not None and t['lr'] == lr else ''
            print('  %-9g %6d %18s %10.4f %12.1f%s' % (t['lr'], t['n_fold'], ms([t['f1_mean']], 4).split(' ±')[0] + ' ± %.4f' % t['f1_sd'],
                                                       t['acc_mean'], t['epoch_mean'], tanda))
        if lr is not None:
            print('  Konfigurasi terbaik: lr %g, epoch akhir %d' % (lr, ep))
            urut = sorted([t for t in tabel if t['n_fold'] >= folds_expected], key=lambda t: -t['f1_mean'])
            if len(urut) > 1:
                sel = urut[0]['f1_mean'] - urut[1]['f1_mean']
                print('  Selisih ke peringkat dua: %.4f, simpangan baku antar lipatan terpilih %.4f%s' % (
                    sel, urut[0]['f1_sd'], '  (selisih lebih kecil dari simpangan baku, pilihan kurang tegas)' if sel < urut[0]['f1_sd'] else ''))
        ringkasan['cv'][m] = {'lr': lr, 'epoch': ep, 'tabel': tabel}

    laporan_set('UJI AKHIR, 30 persen data uji, model dilatih ulang pada seluruh data latih', d, 'final', ringkasan, True)

    # perbandingan hasil lipatan dan hasil uji, tanda kebocoran atau overfitting menurut proposal
    if 'final' in ringkasan:
        print('\nSelisih hasil lipatan dan hasil uji, selisih besar menandakan kebocoran atau overfitting:')
        for m in MODELS:
            if m in ringkasan['final'] and ringkasan['cv'].get(m, {}).get('lr') is not None:
                lr = ringkasan['cv'][m]['lr']
                cv_f1 = [t['f1_mean'] for t in ringkasan['cv'][m]['tabel'] if t['lr'] == lr][0]
                print('  %-20s macro-F1 lipatan %.4f, uji %.4f, selisih %+.4f' % (NAMA[m], cv_f1, ringkasan['final'][m]['f1_mean'], ringkasan['final'][m]['f1_mean'] - cv_f1))

    laporan_set('UJI EKSTERNAL, sesi pemotretan berbeda, dilaporkan terpisah', d, 'ext', ringkasan, True)

    with open(os.path.join(d, 'ringkasan_final.json'), 'w') as f:
        json.dump(ringkasan, f, indent=1, default=float)
    print('\nRingkasan tersimpan di %s' % os.path.join(d, 'ringkasan_final.json'))


if __name__ == '__main__':
    main()
