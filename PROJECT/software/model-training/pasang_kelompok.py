"""Membuat pencocokan kelompok memakai pasangan kelas dan nama berkas, dan pembagian lebih dekat ke 70:30."""


def patch(path, marker, pairs):
    s = open(path).read()
    if marker in s:
        print(path, 'sudah ditambal')
        return
    for old, new in pairs:
        assert s.count(old) == 1, path + ': tidak ditemukan atau ganda: ' + old[:60]
        s = s.replace(old, new)
    open(path, 'w').write(s)
    print(path, 'OK')


patch('split_dataset.py', 'n_groups', [
    ('    """Baca groups.csv (file,individu). Mengembalikan {(kelas, file): id_individu}."""',
     '    """Baca groups.csv dengan kolom kelas,file,individu. Mengembalikan {(kelas, file): id_kelompok}.\n'
     '    Kunci memuat nama kelas karena nama berkas seperti IMG_001.JPG berulang di banyak kelas."""'),
    ('            mapping[row["file"].strip()] = row["individu"].strip()',
     '            mapping[(row["kelas"].strip(), row["file"].strip())] = row["individu"].strip()'),
    ('def split_class(files: list, groups: dict, rng: random.Random):',
     'def split_class(files: list, groups: dict, rng: random.Random, cls: str):'),
    ('        gid = groups.get(fname, f"__single__{fname}")',
     '        gid = groups.get((cls, fname), f"__single__{fname}")'),
    ('''    train_files, test_files = [], []
    for gid in group_ids:
        members = by_group[gid]
        if len(train_files) < n_train_target:
            train_files.extend(members)
        else:
            test_files.extend(members)
    if not test_files and len(group_ids) > 1:
        last = by_group[group_ids[-1]]
        train_files = [f for f in train_files if f not in last]
        test_files = list(last)
    return train_files, test_files''',
     '''    train_files, test_files = [], []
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
    return train_files, test_files, len(group_ids)'''),
    ('        train_files, test_files = split_class(all_files, groups, rng)',
     '''        train_files, test_files, n_groups = split_class(all_files, groups, rng, cls)
        if not test_files:
            raise SystemExit(f"[ERROR] Kelas {cls} hanya {n_groups} kelompok sehingga tidak ada data uji. "
                             "Pakai jeda waktu yang lebih kecil pada groups.csv.")
        if groups and n_groups < 4:
            print(f"[PERINGATAN] Kelas {cls} hanya {n_groups} kelompok. Pembagian 70:30 kurang bermakna untuk kelas ini.")'''),
])

patch('dataset.py', '(cls, st)', [
    ('                mapping[os.path.splitext(row["file"].strip())[0]] = row["individu"].strip()',
     '                mapping[(row["kelas"].strip(), os.path.splitext(row["file"].strip())[0])] = row["individu"].strip()'),
    ('            by_group[group_of.get(st, st)].append(st)',
     '            by_group[group_of.get((cls, st), st)].append(st)'),
])
