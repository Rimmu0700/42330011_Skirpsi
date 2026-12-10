"""
Membaca waktu pengambilan foto dari EXIF dan mengelompokkan foto yang diambil berurutan dalam jeda pendek,
karena foto beruntun dari satu spesimen hampir identik dan bocor antara data latih dan uji bila dipisah per citra.
Juga mendeteksi berkas yang isinya identik. Hanya membaca dataset_source. Menulis kandidat groups ke outputs/.

Pemakaian: python analisis_grup.py
"""
import csv
import datetime
import hashlib
import os
from collections import defaultdict

from PIL import Image

ROOT = 'dataset_source'
EXT = ('.jpg', '.jpeg', '.png')
GAPS = [5, 10, 20, 30, 60]


def capture_time(path):
    """Detik dari EXIF DateTimeOriginal atau DateTime, atau None bila tidak ada."""
    try:
        e = Image.open(path).getexif()
        t = e.get_ifd(0x8769).get(36867) or e.get(306)
        if not t:
            return None
        return datetime.datetime.strptime(str(t).strip(), '%Y:%m:%d %H:%M:%S').timestamp()
    except Exception:
        return None


def cluster(times, gap):
    """Indeks kelompok per berkas. Kelompok baru bila waktu hilang, mundur, atau lompat lebih dari gap detik."""
    ids, cur, prev = [], -1, None
    for t in times:
        if t is None or prev is None or t < prev or t - prev > gap:
            cur += 1
        ids.append(cur)
        prev = t
    return ids


classes = sorted(d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d)))
data = {}
for c in classes:
    files = sorted(f for f in os.listdir(os.path.join(ROOT, c)) if f.lower().endswith(EXT))
    data[c] = (files, [capture_time(os.path.join(ROOT, c, f)) for f in files])

total = sum(len(v[0]) for v in data.values())
missing = sum(1 for v in data.values() for t in v[1] if t is None)
print('%d kelas, %d citra, %d tanpa waktu EXIF' % (len(classes), total, missing))
print('\nJumlah kelompok per kelas dan persentase kelompok terbesar, menurut jeda maksimum dalam satu kelompok')
print('%-34s %4s ' % ('kelas', 'n') + ' '.join('%11s' % ('jeda %ds' % g) for g in GAPS))
for c in classes:
    files, times = data[c]
    cells = []
    for g in GAPS:
        ids = cluster(times, g)
        sizes = defaultdict(int)
        for i in ids:
            sizes[i] += 1
        cells.append('%4d %4.0f%%' % (len(sizes), 100 * max(sizes.values()) / len(files)))
    print('%-34s %4d ' % (c[:34], len(files)) + ' '.join('%11s' % x for x in cells))

os.makedirs('outputs', exist_ok=True)
for g in GAPS:
    path = 'outputs/groups_jeda%d.csv' % g
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['kelas', 'file', 'individu'])
        for c in classes:
            files, times = data[c]
            for fn, i in zip(files, cluster(times, g)):
                w.writerow([c, fn, '%s#%d' % (c, i)])
print('\nKandidat tersimpan di outputs/groups_jeda<detik>.csv')

# berkas dengan isi identik: kelompokkan menurut ukuran dulu, hitung md5 hanya bila ukuran sama
by_size = defaultdict(list)
for c in classes:
    for f in data[c][0]:
        p = os.path.join(ROOT, c, f)
        by_size[os.path.getsize(p)].append((c, f, p))
by_hash = defaultdict(list)
for items in by_size.values():
    if len(items) > 1:
        for c, f, p in items:
            h = hashlib.md5()
            with open(p, 'rb') as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b''):
                    h.update(chunk)
            by_hash[h.hexdigest()].append((c, f))
dups = [v for v in by_hash.values() if len(v) > 1]
extra = sum(len(v) - 1 for v in dups)
cross = [v for v in dups if len({c for c, _ in v}) > 1]
print('\nBerkas identik: %d kelompok, %d salinan berlebih, %d kelompok lintas kelas' % (len(dups), extra, len(cross)))
for v in cross[:8]:
    print('  LINTAS KELAS:', [(c[:20], f) for c, f in v])
for v in [x for x in dups if x not in cross][:5]:
    print('  dalam kelas :', [(c[:20], f) for c, f in v])
