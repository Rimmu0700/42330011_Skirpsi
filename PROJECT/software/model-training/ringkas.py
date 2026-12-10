"""
Ringkasan seri pengukuran server. Pemakaian: python ringkas.py gpu   atau   python ringkas.py cpu
Lintasan A memakai median antar sesi supaya satu run yang tersendat tidak menyeret rata-rata.
Lintasan B memakai rata-rata dan simpangan baku.
"""
import glob, json, os, re, statistics as st, sys
from collections import defaultdict

mode = sys.argv[1] if len(sys.argv) > 1 else 'gpu'
A, B = defaultdict(list), defaultdict(list)
pattern = re.compile(r'measure_%s_(.+)_s(\d)_(?:A_n(\d+)|B)\.json' % mode)
for f in sorted(glob.glob('outputs/measure_%s_*.json' % mode)):
    m = pattern.search(f)
    if not m:
        continue
    d = json.load(open(f))
    thr = d.get('throughput_img_per_s')
    g, gi = d.get('gpu_power_w_mean'), d.get('gpu_power_idle_w')
    c, ci = d.get('cpu_package_power_w'), d.get('cpu_package_power_idle_w')
    gj = (g - gi) / thr if None not in (g, gi, thr) and thr else None
    d['energi_gpu_j'] = gj if (mode == 'gpu' and gj is not None and gj >= 0) else None  # tidak bermakna pada mode cpu
    d['energi_cpu_j'] = (c - ci) / thr if None not in (c, ci, thr) and thr else None
    s = re.search(r'Samples: (\d+)', d.get('notes', ''))
    d['cuplikan'] = int(s.group(1)) if s else None
    if m.group(3):
        A[(m.group(1), int(m.group(3)))].append(d)
    else:
        B[m.group(1)].append(d)

print('mode', mode, '| lintasan A', sum(map(len, A.values())), 'dari 18 | lintasan B', sum(map(len, B.values())), 'dari 6')

def vals(runs, key):
    return [r[key] for r in runs if r.get(key) is not None]

def med(v):
    return '-' if not v else '%.1f [%.1f-%.1f]' % (st.median(v), min(v), max(v))

def ms(v, dec=2):
    if not v:
        return '-'
    return ('%%.%df±%%.%df' % (dec, dec)) % (st.mean(v), st.stdev(v) if len(v) > 1 else 0.0)

print('\nLINTASAN A, median antar sesi dan rentang [min-maks]')
print('model n | img/s | p50 | p95 | p99')
for (model, n) in sorted(A):
    r = A[(model, n)]
    print(model, n, '|', ' | '.join(med(vals(r, k)) for k in ['throughput_img_per_s', 'latency_ms_p50', 'latency_ms_p95', 'latency_ms_p99']))

print('\nSEMUA RUN A DIGABUNG per model, sembilan run, ukuran yang paling tahan outlier')
pool = {}
for model in sorted({k[0] for k in A}):
    runs = [r for (m, n), rs in A.items() if m == model for r in rs]
    pool[model] = {k: st.median(vals(runs, k)) for k in ['throughput_img_per_s', 'latency_ms_p50', 'latency_ms_p95']}
    stall = sum(1 for r in runs if r['latency_ms_p99'] > 100)
    print('%-20s p50 %.2f ms | p95 %.2f ms | throughput %.1f img/s | run dengan p99 lebih dari 100 ms: %d dari %d' % (
        model, pool[model]['latency_ms_p50'], pool[model]['latency_ms_p95'], pool[model]['throughput_img_per_s'], stall, len(runs)))
if 'mobilenet' in pool and 'efficientnet_lite0' in pool:
    dp = pool['efficientnet_lite0']['latency_ms_p50'] - pool['mobilenet']['latency_ms_p50']
    line = 'Selisih p50 server, efficientnet dikurangi mobilenet: %+.2f ms' % dp
    for p in ['outputs/measure_model_%s.json' % ('cuda' if mode == 'gpu' else 'cpu'),
              os.path.expanduser('~/hasil_ukur/measure_model_%s.json' % ('cuda' if mode == 'gpu' else 'cpu'))]:
        if os.path.exists(p):
            j = json.load(open(p))['latency_summary']
            inf = j['efficientnet_lite0']['median_ms']['mean'] - j['mobilenet']['median_ms']['mean']
            line += ' | selisih inferensi murni dari measure_model.py: %+.2f ms' % inf
            break
    print(line)

colsB = [('container_cpu_percent_mean', 'cpu%', 1), ('container_ram_mb_peak', 'ramMB', 0), ('gpu_memory_mb_peak', 'vramMB', 0),
         ('gpu_util_percent_mean', 'gpu%', 1), ('gpu_power_w_mean', 'gpuW', 2), ('cpu_package_power_w', 'cpuW', 1),
         ('energy_per_image_j', 'J/img total', 3), ('energi_cpu_j', 'J/img cpu', 3), ('energi_gpu_j', 'J/img gpu', 4), ('cuplikan', 'cuplikan', 0)]
print('\nLINTASAN B, rata-rata dan simpangan baku')
print('model | ' + ' | '.join(c[1] for c in colsB))
for model in sorted(B):
    print(model, '|', ' | '.join(ms(vals(B[model], c[0]), c[2]) for c in colsB))
if mode == 'cpu':
    print('Catatan: energi GPU dan total tidak berlaku pada mode cpu. Pakai kolom J/img cpu.')

def compare(name, va, vb):
    if not va or not vb:
        print(name, 'data tidak lengkap')
        return
    a, b = (st.mean(va), st.stdev(va) if len(va) > 1 else 0.0), (st.mean(vb), st.stdev(vb) if len(vb) > 1 else 0.0)
    low = min(a[0], b[0])
    rel = abs(a[0] - b[0]) / low * 100 if low > 0 else float('nan')
    cv = max(a[1] / a[0] if a[0] else 0, b[1] / b[0] if b[0] else 0)
    tol = max(5.0, 2 * cv * 100)
    overlap = not (a[0] + a[1] < b[0] - b[1] or b[0] + b[1] < a[0] - a[1])
    print('%-16s mobilenet %.3f±%.3f | efficientnet %.3f±%.3f | selisih %.1f%% | toleransi %.1f%% | %s | rentang %s' % (
        name, a[0], a[1], b[0], b[1], rel, tol, 'setara' if rel <= tol else 'berbeda', 'beririsan' if overlap else 'tidak beririsan'))

print('\nPERBANDINGAN lintasan B, aturan proposal subbab 3.4')
keys = [('container_cpu_percent_mean', 'CPU persen'), ('container_ram_mb_peak', 'RAM puncak MB'), ('energi_cpu_j', 'energi CPU J')]
if mode == 'gpu':
    keys += [('gpu_memory_mb_peak', 'VRAM MB'), ('gpu_power_w_mean', 'daya GPU W'), ('energi_gpu_j', 'energi GPU J'), ('energy_per_image_j', 'energi total J')]
for key, name in keys:
    compare(name, vals(B.get('mobilenet', []), key), vals(B.get('efficientnet_lite0', []), key))
