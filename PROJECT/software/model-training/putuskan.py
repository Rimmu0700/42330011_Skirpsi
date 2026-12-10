"""
Memutuskan konfigurasi worker dan thread dari hasil uji pendahuluan.
Aturan: hanya konfigurasi dengan p95 maks 1000 ms dan RAM maks 2048 MB yang layak. Dari yang layak, throughput
tertinggi menang. Kalau 1x4 berselisih dari yang terbaik tidak lebih dari derau, yaitu maks dari 5 persen dan
2 kali CV antar-ulangan, 1x4 dipertahankan.
Keluar dengan kode 0 bila 1x4 tetap, 2 bila ada konfigurasi yang berarti lebih baik, 3 bila data belum lengkap.
"""
import re
import statistics as st
import sys
from collections import defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else 'outputs/pendahuluan_gpu_mobilenet.txt'
pat = re.compile(r'worker=(\d+) thread=(\d+) \| throughput ([\d.]+) img/s \| p50 ([\d.]+) \| p95 ([\d.]+) ms \| galat ([\d.]+) persen \| cpu ([\d.]+) persen \| ram ([\d.]+) MB')
runs = defaultdict(list)
try:
    lines = open(path).read().splitlines()
except FileNotFoundError:
    print('Berkas', path, 'belum ada. Uji pendahuluan belum selesai.')
    sys.exit(3)
for line in lines:
    m = pat.search(line)
    if m:
        w, t, thr, p50, p95, err, cpu, ram = m.groups()
        runs['%sx%s' % (w, t)].append({'thr': float(thr), 'p95': float(p95), 'err': float(err), 'ram': float(ram)})
if sum(len(v) for v in runs.values()) < 5 or '1x4' not in runs:
    print('Data belum lengkap, baru %d dari 5 baris. Tunggu sampai muncul baris Ringkasan di run_pend3.txt.' % sum(len(v) for v in runs.values()))
    sys.exit(3)

def cv(v):
    return (st.stdev(v) / st.mean(v)) if len(v) > 1 and st.mean(v) else 0.0

print('%-6s %3s %14s %10s %10s %s' % ('config', 'n', 'img/s', 'p95 ms', 'ram MB', 'layak'))
rows = {}
for c, r in sorted(runs.items()):
    thr = [x['thr'] for x in r]
    p95 = st.mean(x['p95'] for x in r)
    ram = max(x['ram'] for x in r)
    ok = p95 <= 1000 and ram <= 2048 and all(x['err'] <= 1.0 for x in r)
    rows[c] = {'thr': st.mean(thr), 'cv': cv(thr), 'ok': ok}
    print('%-6s %3d %7.1f±%-5.1f %10.0f %10.0f %s' % (c, len(r), st.mean(thr), st.stdev(thr) if len(thr) > 1 else 0, p95, ram, 'ya' if ok else 'tidak'))

eligible = {c: v for c, v in rows.items() if v['ok']}
if '1x4' not in eligible:
    print('\n1x4 tidak lolos kriteria. Periksa hasilnya sebelum melanjutkan.')
    sys.exit(2)
best = max(eligible, key=lambda c: eligible[c]['thr'])
gain = eligible[best]['thr'] / eligible['1x4']['thr'] - 1
noise = max(0.05, 2 * max(eligible['1x4']['cv'], eligible[best]['cv']))
print('\nTerbaik: %s. Keunggulan atas 1x4: %.1f persen. Batas derau: %.1f persen.' % (best, gain * 100, noise * 100))
if best == '1x4' or gain <= noise:
    print('KEPUTUSAN: 1x4 dipertahankan. Seri yang sudah bersih tetap dipakai.')
    sys.exit(0)
print('KEPUTUSAN: %s lebih baik secara berarti. Jangan lanjut dulu, tempel hasil ini ke Claude.' % best)
sys.exit(2)
