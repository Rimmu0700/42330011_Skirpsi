"""
Pengukuran tingkat model, tanpa Docker. Mencakup parameter 1 sampai 4 pada Tabel 10 proposal:

  1. Jumlah parameter    dihitung dari seluruh bobot, kepala 17 kelas ikut dihitung
  2. FLOPs               THOP, diverifikasi silang dengan FlopCounterMode. FLOPs sama dengan dua kali MAC
  3. Ukuran model        berkas bobot saja, tanpa state optimizer dan riwayat pelatihan
  4. Waktu inferensi     batch satu, 10 pemanasan, 100 proses terukur, CUDA events

Pemakaian, dari folder model-training dengan venv aktif:
    python measure_model.py
    python measure_model.py --device cpu
    python measure_model.py --models mobilenet

Hasil: outputs/measure_model_<device>.json
"""
import argparse
import copy
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time

import numpy as np

import config

# Harus sebelum "import model". Pengukuran arsitektur tidak butuh bobot ImageNet.
config.PRETRAINED = False

import torch  # noqa: E402
from config import IMAGE_SIZE, MODEL_INFO, MODEL_LIST, get_output_dirs  # noqa: E402
from model import build_model  # noqa: E402

# Batas daya maksimum RTX 2050 laptop. Pembacaan di atasnya dianggap glitch sensor.
MAX_GPU_POWER_W = 45.0


def run_text(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None


def gpu_state():
    out = run_text([
        "nvidia-smi", "--query-gpu=temperature.gpu,power.draw,utilization.gpu,memory.used",
        "--format=csv,noheader,nounits",
    ])
    try:
        temp, power, util, mem = [float(x) for x in out.split("\n")[0].split(",")]
    except Exception:
        return None
    return {
        "temp_c": temp,
        "power_w": power if power <= MAX_GPU_POWER_W else None,
        "util_percent": util,
        "memory_used_mib": mem,
    }


def cpu_temp_c():
    base = "/sys/class/thermal"
    try:
        for zone in sorted(os.listdir(base)):
            if not zone.startswith("thermal_zone"):
                continue
            with open(f"{base}/{zone}/type") as f:
                if f.read().strip() != "x86_pkg_temp":
                    continue
            with open(f"{base}/{zone}/temp") as f:
                return int(f.read()) / 1000.0
    except Exception:
        pass
    return None


def thermal_snapshot():
    return {"gpu": gpu_state(), "cpu_package_temp_c": cpu_temp_c()}


def load_weights(model, name):
    """Muat best_model.pth bila ada. Mengembalikan jalur berkas atau None."""
    path = get_output_dirs(name)["best_model_path"]
    if not os.path.exists(path):
        return None
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    state = ckpt.get("model_state") or ckpt.get("model_state_dict") or ckpt
    model.load_state_dict(state)
    return path


def weights_size(model, name, trained):
    """Simpan bobot saja dan kembalikan ukurannya."""
    state = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    if trained:
        path = os.path.join(get_output_dirs(name)["checkpoint_dir"], "weights_only.pth")
        torch.save(state, path)
        size = os.path.getsize(path)
        saved = path
    else:
        with tempfile.NamedTemporaryFile(suffix=".pth", delete=False) as tmp:
            tmp_path = tmp.name
        torch.save(state, tmp_path)
        size = os.path.getsize(tmp_path)
        os.remove(tmp_path)
        saved = None
    best = get_output_dirs(name)["best_model_path"]
    full = os.path.getsize(best) if os.path.exists(best) else None
    return {
        "weights_only_bytes": size,
        "weights_only_mb": size / 1e6,
        "weights_only_mib": size / 1024 ** 2,
        "weights_only_file": saved,
        "best_model_pth_bytes": full,
        "best_model_pth_mb": (full / 1e6) if full else None,
    }


def complexity(model):
    """Parameter dan FLOPs pada masukan 1 x 3 x IMAGE_SIZE x IMAGE_SIZE, dihitung di CPU."""
    base = copy.deepcopy(model).cpu().eval()
    dummy = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    params = sum(p.numel() for p in base.parameters())
    out = {"params": params, "params_m": params / 1e6}

    try:
        from thop import profile
        thop_model = copy.deepcopy(base)
        with torch.no_grad():
            macs, _ = profile(thop_model, inputs=(dummy,), verbose=False)
        out["thop_macs"] = float(macs)
        out["thop_flops"] = 2.0 * float(macs)
        out["thop_gflops"] = 2.0 * float(macs) / 1e9
    except Exception as e:
        out["thop_error"] = str(e)

    try:
        from torch.utils.flop_counter import FlopCounterMode
        with torch.no_grad(), FlopCounterMode(display=False) as counter:
            base(dummy)
        flops = float(counter.get_total_flops())
        out["flop_counter_flops"] = flops
        out["flop_counter_macs"] = flops / 2.0
        out["flop_counter_gflops"] = flops / 1e9
    except Exception as e:
        out["flop_counter_error"] = str(e)

    if "thop_macs" in out and "flop_counter_macs" in out and out["flop_counter_macs"] > 0:
        out["macs_rel_diff_percent"] = abs(out["thop_macs"] - out["flop_counter_macs"]) / out["flop_counter_macs"] * 100
    return out


def percentile(values, q):
    return float(np.percentile(np.asarray(values, dtype=float), q))


def latency_session(model, device, warmup, runs):
    """Satu sesi: batch satu, pemanasan lalu proses terukur."""
    model.eval()
    x = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE, device=device)
    on_cuda = device.type == "cuda"
    times = []
    with torch.no_grad():
        for _ in range(warmup):
            model(x)
        if on_cuda:
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        for _ in range(runs):
            if on_cuda:
                start = torch.cuda.Event(enable_timing=True)
                end = torch.cuda.Event(enable_timing=True)
                start.record()
                model(x)
                end.record()
                torch.cuda.synchronize()
                times.append(start.elapsed_time(end))
            else:
                t0 = time.perf_counter()
                model(x)
                times.append((time.perf_counter() - t0) * 1000.0)
    return {
        "mean_ms": statistics.mean(times),
        "std_ms": statistics.stdev(times) if len(times) > 1 else 0.0,
        "median_ms": statistics.median(times),
        "p95_ms": percentile(times, 95),
        "min_ms": min(times),
        "max_ms": max(times),
        "vram_peak_allocated_mb": (torch.cuda.max_memory_allocated() / 1024 ** 2) if on_cuda else None,
        "runs": len(times),
        "raw_ms": [round(t, 4) for t in times],
    }


def across(values):
    mean = statistics.mean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    return {"mean": mean, "std": std, "cv": (std / mean) if mean else None}


def environment(device):
    env = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "torch_cuda": torch.version.cuda,
        "device": str(device),
        "power_profile": run_text(["powerprofilesctl", "get"]),
        "cpu_threads_torch": torch.get_num_threads(),
    }
    if device.type == "cuda":
        env["gpu_name"] = torch.cuda.get_device_name(0)
        env["gpu_total_memory_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 1024 ** 3, 2)
    return env


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", default=list(MODEL_LIST))
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu", choices=["cuda", "cpu"])
    ap.add_argument("--sessions", type=int, default=3, help="jumlah pengulangan sesi, proposal menetapkan tiga")
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--cooldown", type=float, default=10.0, help="detik jeda antar model")
    ap.add_argument("--cpu-threads", type=int, default=1, help="thread torch pada mode cpu, server memakai 1")
    ap.add_argument("--seed", type=int, default=42, help="seed pengacakan urutan model")
    args = ap.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        sys.exit("CUDA tidak tersedia. Jalankan dengan --device cpu atau periksa driver.")
    device = torch.device(args.device)
    if device.type == "cpu":
        torch.set_num_threads(args.cpu_threads)

    env = environment(device)
    print("Lingkungan:", json.dumps(env, indent=2))
    if env.get("power_profile") not in (None, "performance"):
        print("PERINGATAN: mode daya bukan performance. Jalankan: powerprofilesctl set performance")

    models, static = {}, {}
    for name in args.models:
        model = build_model(name)
        ckpt_path = load_weights(model, name)
        trained = ckpt_path is not None
        model = model.to(device).eval()
        models[name] = model
        static[name] = {
            "display_name": MODEL_INFO.get(name, {}).get("display_name", name),
            "checkpoint_loaded": trained,
            "complexity": complexity(model),
            "size": weights_size(model, name, trained),
        }
        if not trained:
            print(f"[INFO] {name}: checkpoint belum ada. Parameter, FLOPs, ukuran, dan latensi tetap valid untuk arsitektur.")

    rng = random.Random(args.seed)
    sessions, per_model = [], {n: [] for n in models}
    for s in range(args.sessions):
        order = list(models)
        rng.shuffle(order)
        record = {"session": s + 1, "order": order, "models": {}}
        print(f"\nSesi {s + 1} dari {args.sessions}, urutan: {', '.join(order)}")
        for name in order:
            time.sleep(args.cooldown)
            before = thermal_snapshot()
            res = latency_session(models[name], device, args.warmup, args.runs)
            after = thermal_snapshot()
            res["thermal_before"], res["thermal_after"] = before, after
            record["models"][name] = res
            per_model[name].append(res)
            print(f"  {name:20s} median {res['median_ms']:.3f} ms | p95 {res['p95_ms']:.3f} ms | mean {res['mean_ms']:.3f} ms")
        sessions.append(record)

    summary = {}
    for name, runs in per_model.items():
        summary[name] = {
            "median_ms": across([r["median_ms"] for r in runs]),
            "p95_ms": across([r["p95_ms"] for r in runs]),
            "mean_ms": across([r["mean_ms"] for r in runs]),
            "vram_peak_allocated_mb": max((r["vram_peak_allocated_mb"] or 0) for r in runs) or None,
        }

    result = {"environment": env, "settings": vars(args), "models": static, "latency_summary": summary, "sessions": sessions}
    os.makedirs(config.OUTPUT_ROOT, exist_ok=True)
    out_path = os.path.join(config.OUTPUT_ROOT, f"measure_model_{args.device}.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print("\n" + "=" * 100)
    print(f"{'Model':20s} {'Param M':>8s} {'GFLOPs thop':>12s} {'GFLOPs FCM':>11s} {'Ukuran MB':>10s} {'Median ms':>10s} {'P95 ms':>9s} {'CV median':>10s}")
    for name in models:
        c, z, m = static[name]["complexity"], static[name]["size"], summary[name]
        print(f"{name:20s} {c['params_m']:8.3f} {c.get('thop_gflops', float('nan')):12.4f} "
              f"{c.get('flop_counter_gflops', float('nan')):11.4f} {z['weights_only_mb']:10.3f} "
              f"{m['median_ms']['mean']:10.3f} {m['p95_ms']['mean']:9.3f} {(m['median_ms']['cv'] or 0):10.3f}")
    print("=" * 100)
    print("Median dan P95 adalah rata-rata antar sesi. CV median dipakai pada aturan toleransi 2 x CV di Tabel 12.")
    print("Selisih THOP dan FlopCounterMode:", {n: round(static[n]["complexity"].get("macs_rel_diff_percent", float("nan")), 2) for n in models}, "persen")
    print("Tersimpan di", out_path)


if __name__ == "__main__":
    main()
