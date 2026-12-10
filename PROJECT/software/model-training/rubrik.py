"""
Rubrik keputusan multikriteria, subbab 3.4.4 proposal, Tabel 12 dan Persamaan 7.

  Langkah 1  model yang gagal pada salah satu ambang kelayakan dinyatakan tidak layak
  Langkah 2  unggul mutlak bila setara atau lebih baik pada semua kriteria dan lebih baik melampaui epsilon pada satu kriteria
  Langkah 3  skor berbobot, unggul bila selisih minimal 0,05, bila kurang kedua model setara
  Langkah 4  kepekaan terhadap bobot, 1.000 sampel Dirichlet, stabil bila satu model menang pada minimal 80 persen sampel

Membaca: hasil_final/jeda<gap>/final_*.npz untuk C1 dan C2, serta berkas pengukuran di folder --sumber.
Bobot bawaan adalah bobot usulan awal proposal. Ganti dengan hasil AHP lewat --bobot.
Selisih relatif dihitung terhadap nilai yang lebih kecil. Konsentrasi Dirichlet adalah pilihan implementasi.

Pemakaian: python rubrik.py --gap 10 --sumber ~/hasil_ukur/outputs_pengukuran_final
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np

from analisis_final import MODELS, NAMA, folder, metrik, muat_prediksi

KRITERIA = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6']
JUDUL = {'C1': 'Macro-F1', 'C2': 'Akurasi', 'C3': 'Latensi inferensi p95, ms', 'C4': 'Kapasitas C_stab, koneksi',
         'C5': 'RAM puncak, MB', 'C6': 'Energi per gambar, J'}
ARAH = {'C1': 'maks', 'C2': 'maks', 'C3': 'min', 'C4': 'maks', 'C5': 'min', 'C6': 'min'}
BOBOT_AWAL = [0.30, 0.15, 0.20, 0.15, 0.10, 0.10]


def cv(v):
    v = np.asarray(v, dtype=float)
    return float(v.std(ddof=1) / v.mean()) if len(v) > 1 and v.mean() else 0.0


def cstab(path):
    m = re.search(r'C_stab[^:]*:\s*(\d+)', open(path).read())
    return int(m.group(1)) if m else 0


def kumpulkan(sumber, gap):
    d = folder(gap)
    nilai = {}
    for m in MODELS:
        n = {}
        pred = muat_prediksi(d, 'final', m)
        if not pred:
            sys.exit('Hasil final %s belum ada di %s' % (m, d))
        mets = [metrik(v['probs'], v['labels']) for v in pred.values()]
        n['C1'] = float(np.mean([x['f1'] for x in mets]))
        n['C1_sd'] = float(np.std([x['f1'] for x in mets], ddof=1))
        n['C1_seed'] = [x['f1'] for x in mets]
        n['C2'] = float(np.mean([x['acc'] for x in mets]))

        mm = json.load(open(os.path.join(sumber, 'measure_model_cuda.json')))['latency_summary'][m]['p95_ms']
        n['C3'], n['C3_cv'] = float(mm['mean']), float(mm['cv'] or 0.0)
        a = [json.load(open(p))['latency_ms_p95'] for p in sorted(glob.glob(os.path.join(sumber, 'measure_gpu_%s_s*_A_n1000.json' % m)))]
        n['C3_gate'] = float(max(a)) if a else float('nan')

        kasar = [cstab(p) for p in sorted(glob.glob(os.path.join(sumber, 'beban_gpu_%s_s?.txt' % m)))]
        halus = [cstab(p) for p in sorted(glob.glob(os.path.join(sumber, 'beban_halus_gpu_%s_s?.txt' % m)))]
        n['C4'] = float(np.median(kasar)) if kasar else float('nan')
        n['C4_kasar'], n['C4_halus'] = kasar, halus

        b = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(sumber, 'measure_gpu_%s_s?_B.json' % m)))]
        ram = [x['container_ram_mb_peak'] for x in b]
        energi = [x['energy_per_image_j'] for x in b if x.get('energy_per_image_j') is not None]
        n['C5'], n['C5_cv'] = float(np.mean(ram)), cv(ram)
        n['C5_vram'] = float(max(x['gpu_memory_mb_peak'] for x in b))
        n['C6'], n['C6_cv'] = float(np.mean(energi)), cv(energi)
        nilai[m] = n
    return nilai


def setara(k, a, b, cva=0.0, cvb=0.0):
    if k in ('C1', 'C2'):
        return abs(a - b) <= 0.02, abs(a - b), 0.02
    if k == 'C4':
        return abs(a - b) <= 50, abs(a - b), 50
    rel = abs(a - b) / min(a, b)
    tol = max(0.05, 2 * max(cva, cvb))
    return rel <= tol, rel, tol


def lebih_baik(k, a, b):
    return a > b if ARAH[k] == 'maks' else a < b


def skor(nilai, bobot, c4_override=None):
    s = {}
    for m in MODELS:
        total = 0.0
        for k, w in zip(KRITERIA, bobot):
            v = {mm: (c4_override[mm] if (k == 'C4' and c4_override) else nilai[mm][k]) for mm in MODELS}
            terbaik = max(v.values()) if ARAH[k] == 'maks' else min(v.values())
            r = v[m] / terbaik if ARAH[k] == 'maks' else terbaik / v[m]
            total += w * r
        s[m] = total
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gap', type=int, default=10)
    ap.add_argument('--sumber', default=os.path.expanduser('~/hasil_ukur/outputs_pengukuran_final'))
    ap.add_argument('--bobot', default=','.join(str(x) for x in BOBOT_AWAL), help='enam bobot C1 sampai C6 dipisah koma')
    ap.add_argument('--konsentrasi', type=float, default=50.0)
    args = ap.parse_args()
    bobot = [float(x) for x in args.bobot.split(',')]
    assert len(bobot) == 6 and abs(sum(bobot) - 1) < 1e-6, 'bobot harus enam angka berjumlah 1'
    a, b = MODELS
    n = kumpulkan(os.path.expanduser(args.sumber), args.gap)

    print('=' * 100)
    print('RUBRIK KEPUTUSAN, kondisi GPU, satu worker empat thread, jeda %d detik, bobot %s' % (args.gap, bobot))
    print('=' * 100)
    print('\n%-28s %14s %14s %8s %10s %-10s' % ('kriteria', NAMA[a][:14], NAMA[b][:14], 'arah', 'selisih', 'penilaian'))
    ringkas = {}
    for k in KRITERIA:
        cva, cvb = n[a].get(k + '_cv', 0.0), n[b].get(k + '_cv', 0.0)
        eq, sel, tol = setara(k, n[a][k], n[b][k], cva, cvb)
        if eq:
            p = 'setara'
        else:
            p = '%s unggul' % (NAMA[a] if lebih_baik(k, n[a][k], n[b][k]) else NAMA[b])[:14]
        ringkas[k] = {'setara': bool(eq), 'unggul': None if eq else (a if lebih_baik(k, n[a][k], n[b][k]) else b)}
        fmt = {'C1': '%.4f', 'C2': '%.4f', 'C3': '%.3f', 'C4': '%.0f', 'C5': '%.1f', 'C6': '%.4f'}[k]
        if k in ('C1', 'C2'):
            selisih, batas = '%.4f' % sel, '%.2f' % tol
        elif k == 'C4':
            selisih, batas = '%d' % sel, '50'
        else:
            selisih, batas = '%.1f%%' % (sel * 100), '%.1f%%' % (tol * 100)
        print('%-28s %14s %14s %8s %10s  %s' % (JUDUL[k], fmt % n[a][k], fmt % n[b][k], ARAH[k], selisih, p))
        print('%-28s batas toleransi %s' % ('', batas))

    print('\nLANGKAH 1, ambang kelayakan')
    layak = {}
    for m in MODELS:
        g = [('C1 macro-F1 minimal 0,85', n[m]['C1'] >= 0.85, '%.4f' % n[m]['C1']),
             ('C3 latensi end-to-end p95 maks 1000 ms, 1 pengguna', n[m]['C3_gate'] <= 1000, '%.1f ms' % n[m]['C3_gate']),
             ('C4 C_stab minimal 50', n[m]['C4'] >= 50, '%d' % n[m]['C4']),
             ('C5 RAM maks 2048 MB', n[m]['C5'] <= 2048, '%.0f MB' % n[m]['C5']),
             ('C5 VRAM maks 4096 MiB', n[m]['C5_vram'] <= 4096, '%.0f MiB' % n[m]['C5_vram'])]
        layak[m] = all(x[1] for x in g)
        print('  %s' % NAMA[m])
        for nama, ok, v in g:
            print('    %-55s %-9s %s' % (nama, v, 'lolos' if ok else 'GAGAL'))
        print('    -> %s' % ('LAYAK' if layak[m] else 'TIDAK LAYAK'))
    for m in MODELS:
        s1 = n[m]['C1_seed']
        print('  Catatan gerbang C1 %s: rata-rata %.4f ± %.4f, selisih ke ambang %+.4f, %d dari %d seed mencapai 0,85' % (
            NAMA[m], n[m]['C1'], n[m]['C1_sd'], n[m]['C1'] - 0.85, sum(1 for x in s1 if x >= 0.85), len(s1)))

    print('\nLANGKAH 2, dominasi')
    domin = None
    for x, y in ((a, b), (b, a)):
        tdk_lebih_buruk = all(ringkas[k]['setara'] or ringkas[k]['unggul'] == x for k in KRITERIA)
        ada_unggul = any(ringkas[k]['unggul'] == x for k in KRITERIA)
        print('  %-20s setara atau lebih baik pada semua kriteria: %s, unggul melampaui epsilon pada satu atau lebih: %s' % (
            NAMA[x], 'ya' if tdk_lebih_buruk else 'tidak', 'ya' if ada_unggul else 'tidak'))
        if tdk_lebih_buruk and ada_unggul:
            domin = x
    print('  -> %s' % ('%s unggul mutlak' % NAMA[domin] if domin else 'tidak ada dominasi'))

    sk = skor(n, bobot)
    print('\nLANGKAH 3, skor berbobot, Persamaan 7')
    for m in MODELS:
        print('  %-20s %.4f' % (NAMA[m], sk[m]))
    sel = sk[a] - sk[b]
    print('  Selisih %+.4f, ambang 0,05 -> %s' % (sel, 'setara' if abs(sel) < 0.05 else '%s unggul' % (NAMA[a] if sel > 0 else NAMA[b])))

    rng = np.random.default_rng(0)
    sampel = rng.dirichlet(np.array(bobot) * args.konsentrasi, 1000)
    menang = {m: 0 for m in MODELS}
    for w in sampel:
        s = skor(n, list(w))
        menang[a if s[a] >= s[b] else b] += 1
    print('\nLANGKAH 4, kepekaan bobot, 1.000 sampel Dirichlet, konsentrasi %g' % args.konsentrasi)
    for m in MODELS:
        print('  %-20s menang %.1f%%' % (NAMA[m], menang[m] / 10))
    stabil = max(menang.values()) >= 800
    print('  Peringkat %s' % ('STABIL' if stabil else 'TIDAK stabil'))

    print('\n' + '=' * 100)
    print('KEPUTUSAN MENURUT ATURAN PROPOSAL')
    print('=' * 100)
    layak_list = [m for m in MODELS if layak[m]]
    if len(layak_list) == 0:
        print('  Tidak ada model yang lolos seluruh ambang kelayakan.')
    elif len(layak_list) == 1:
        print('  Hanya %s yang lolos ambang kelayakan, langkah 1 menentukan: %s.' % (NAMA[layak_list[0]], NAMA[layak_list[0]]))
    elif domin:
        print('  %s unggul mutlak pada langkah 2.' % NAMA[domin])
    elif abs(sel) >= 0.05:
        print('  %s unggul pada skor berbobot, peringkat %s.' % (NAMA[a] if sel > 0 else NAMA[b], 'stabil' if stabil else 'tidak stabil'))
    else:
        print('  Kedua model setara, rekomendasi bergantung skenario penggunaan.')

    print('\nKEPEKAAN, informatif, bukan bagian aturan')
    if all(n[m]['C4_halus'] for m in MODELS):
        c4h = {m: float(np.median(n[m]['C4_halus'])) for m in MODELS}
        sh = skor(n, bobot, c4h)
        print('  C_stab dari grid halus, median: %s %d, %s %d. Skor %s %.4f, %s %.4f, selisih %+.4f' % (
            NAMA[a], c4h[a], NAMA[b], c4h[b], NAMA[a], sh[a], NAMA[b], sh[b], sh[a] - sh[b]))
    print('  C_stab grid kasar tiga sesi: %s %s, %s %s' % (NAMA[a], n[a]['C4_kasar'], NAMA[b], n[b]['C4_kasar']))
    print('  Seandainya gerbang C1 diabaikan, skor berbobot memihak %s dengan selisih %+.4f.' % (NAMA[a] if sel > 0 else NAMA[b], sel))

    with open(os.path.join(folder(args.gap), 'rubrik.json'), 'w') as f:
        json.dump({'nilai': n, 'skor': sk, 'layak': layak, 'domin': domin, 'menang_dirichlet': menang, 'bobot': bobot}, f, indent=1, default=float)
    print('\nTersimpan di %s' % os.path.join(folder(args.gap), 'rubrik.json'))


if __name__ == '__main__':
    main()
