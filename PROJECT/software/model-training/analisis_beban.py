"""
Ringkasan uji beban. Pemakaian:
    python analisis_beban.py outputs/beban_<label>           tabel lengkap per tahap
    python analisis_beban.py outputs/beban_<label> --baris   satu baris untuk uji pendahuluan
"""
import csv
import json
import os
import re
import sys

base = sys.argv[1].replace(".json", "")
one_line = "--baris" in sys.argv
d = json.load(open(base + ".json"))
S = d["settings"]
settle = S["settle"]
rows = [("baseline", 1, S["base"])] + [("u%d" % n, n, S["hold"]) for n in S["levels"]]


def pct(values, q):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def to_mb(text):
    m = re.match(r"([\d.]+)\s*([KMG]i?B)", text.strip())
    if not m:
        return None
    return float(m.group(1)) * {"KB": 1 / 1024, "KIB": 1 / 1024, "MB": 1, "MIB": 1, "GB": 1024, "GIB": 1024}[m.group(2).upper()]


samples = []
if os.path.exists(base + ".stats.csv"):
    for line in open(base + ".stats.csv"):
        p = line.strip().split(",")
        try:
            t, cpu = float(p[0]), float(p[1].rstrip("%"))
            mem = to_mb(p[2].split("/")[0])
            gu = float(p[3]) if len(p) > 3 else None
            samples.append((t, cpu, mem, gu))
        except Exception:
            pass

result = {}
for name, users, dur in rows:
    st = d["stage_start"].get(name)
    if st is None:
        continue
    recs = [r for r in d["records"] if r[1] == name and r[0] >= st + settle]
    ok = [r[2] for r in recs if r[3]]
    last = max([r[0] for r in recs], default=st + settle)
    window = max(min(st + dur, last) - (st + settle), 1e-6)
    res = {"users": users, "n": len(recs), "err": (len(recs) - len(ok)) / len(recs) if recs else 1.0,
           "thr": len(ok) / window, "p50": pct(ok, 50), "p95": pct(ok, 95), "p99": pct(ok, 99)}
    if samples and d.get("t0_epoch"):
        a, b = d["t0_epoch"] + st + settle, d["t0_epoch"] + st + dur
        sel = [s for s in samples if a <= s[0] <= b]
        res["cpu"] = sum(s[1] for s in sel) / len(sel) if sel else None
        res["ram"] = max((s[2] for s in sel if s[2]), default=None)
        gu = [s[3] for s in sel if s[3] is not None]
        res["gpu"] = sum(gu) / len(gu) if gu else None
    result[name] = res

base_p95 = result.get("baseline", {}).get("p95")
cont = {}
if os.path.exists(base + ".container.txt"):
    for line in open(base + ".container.txt"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            cont[k] = v

if one_line:
    r = result.get("u%d" % S["levels"][0], {})
    f = lambda v, fmt="%.1f": "-" if v is None else fmt % v
    print("throughput %s img/s | p50 %s | p95 %s ms | galat %s persen | cpu %s persen | ram %s MB | gpu %s persen | dasar p95 %s ms" % (
        f(r.get("thr")), f(r.get("p50")), f(r.get("p95")), f(r.get("err", 0) * 100), f(r.get("cpu"), "%.0f"),
        f(r.get("ram"), "%.0f"), f(r.get("gpu"), "%.0f"), f(base_p95)))
    sys.exit()

print("Berkas", base, "| berhenti karena:", d.get("stopped_by") or "level habis", "| container:", cont or "-")
print("%-9s %5s %7s %8s %8s %8s %8s %7s %7s %7s %6s" % ("tahap", "n", "galat%", "img/s", "p50", "p95", "p99", "cpu%", "ramMB", "gpu%", "status"))
c_stab, fail_any, fail_hard = None, None, None
for name, users, dur in rows:
    r = result.get(name)
    if not r:
        continue
    flag = ""
    if name != "baseline":
        if r["n"] == 0:
            reason = "hang"
        elif r["err"] >= 0.05:
            reason = "galat"
        elif base_p95 and r["p95"] and r["p95"] > 3 * base_p95:
            reason = "lat3x"
        else:
            reason = ""
        flag = reason or "ok"
        if r["n"] and r["err"] <= 0.01 and r["p95"] is not None and r["p95"] <= 1000:
            c_stab = users
        if reason and fail_any is None:
            fail_any = (users, reason)
        if reason in ("hang", "galat") and fail_hard is None:
            fail_hard = (users, reason)
    f = lambda v, fmt: "-" if v is None else fmt % v
    print("%-9s %5d %7.2f %8.1f %8s %8s %8s %7s %7s %7s %6s" % (
        name, r["n"], r["err"] * 100, r["thr"], f(r["p50"], "%.1f"), f(r["p95"], "%.1f"), f(r["p99"], "%.0f"),
        f(r.get("cpu"), "%.0f"), f(r.get("ram"), "%.0f"), f(r.get("gpu"), "%.0f"), flag))

print()
print("Nilai dasar p95 pada 1 koneksi : %s ms" % ("-" if base_p95 is None else "%.1f" % base_p95))
print("C_stab, level tertinggi dengan galat maks 1 persen dan p95 maks 1000 ms :", c_stab if c_stab else "kurang dari %d" % S["levels"][0])
print("Titik gagal menurut salah satu syarat proposal :", "%d koneksi, %s" % fail_any if fail_any else "belum tercapai sampai level terakhir")
print("Titik gagal keras, galat 5 persen atau hang  :", "%d koneksi, %s" % fail_hard if fail_hard else "belum tercapai sampai level terakhir")
if cont.get("running") == "false" or cont.get("oomkilled") == "true":
    print("PERINGATAN: container berhenti saat uji", cont)
