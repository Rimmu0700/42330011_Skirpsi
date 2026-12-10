"""
Measures throughput, latency, container CPU and RAM, GPU power and memory, and
CPU package power while a running server answers /predict.

Start the server with ONE active model, ideally without YOLO and Grad-CAM:
    docker run -d --name usada -p 7860:7860 \
        -e ACTIVE_MODELS=mobilenet -e USE_YOLO=0 -e USE_GRADCAM=0 usada-server
Then:
    python measure_server.py --image sample.jpg --container usada --label mobilenet

Repeat for efficientnet_lite0 with a fresh container. Untested, check the output.
Results are written to outputs/measure_<label>.json
"""
import argparse
import base64
import json
import os
import statistics
import subprocess
import threading
import time
import urllib.request

UNITS = {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "KIB": 1024, "MIB": 1024 ** 2, "GIB": 1024 ** 3}


def to_mb(text):
    value = text.strip().upper()
    for unit in sorted(UNITS, key=len, reverse=True):
        if value.endswith(unit):
            return float(value[: -len(unit)]) * UNITS[unit] / 1e6
    return float(value) / 1e6


def docker_sample(container):
    out = subprocess.run(
        ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}|{{.MemUsage}}", container],
        capture_output=True, text=True, timeout=30,
    ).stdout.strip()
    cpu, mem = out.split("|")
    return float(cpu.strip().rstrip("%")), to_mb(mem.split("/")[0])


def gpu_sample():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=power.draw,memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip().split("\n")[0]
        power, mem, util = [float(x) for x in out.split(",")]
        return power, mem, util
    except Exception:
        return None


def rapl_energy_uj():
    path = "/sys/class/powercap/intel-rapl:0/energy_uj"
    try:
        with open(path) as f:
            return int(f.read())
    except Exception:
        return None


def post(url, payload):
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as resp:
        resp.read()
    return (time.perf_counter() - start) * 1000.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--container", required=True, help="docker container name")
    ap.add_argument("--label", required=True, help="name for the output file, e.g. mobilenet")
    ap.add_argument("--url", default="http://localhost:7860/predict")
    ap.add_argument("--requests", type=int, default=200)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--interval", type=float, default=2.0, help="seconds between resource samples")
    args = ap.parse_args()

    with open(args.image, "rb") as f:
        payload = json.dumps({"image": "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()}).encode()

    for _ in range(args.warmup):
        post(args.url, payload)

    cpu_s, ram_s, gpu_s = [], [], []
    stop = threading.Event()

    def sampler():
        while not stop.is_set():
            try:
                c, r = docker_sample(args.container)
                cpu_s.append(c)
                ram_s.append(r)
            except Exception:
                pass
            g = gpu_sample()
            if g:
                gpu_s.append(g)
            stop.wait(args.interval)

    t = threading.Thread(target=sampler)
    e0 = rapl_energy_uj()
    t.start()
    t0 = time.perf_counter()
    lat = [post(args.url, payload) for _ in range(args.requests)]
    elapsed = time.perf_counter() - t0
    e1 = rapl_energy_uj()
    stop.set()
    t.join()

    result = {
        "label": args.label,
        "requests": args.requests,
        "throughput_img_per_s": args.requests / elapsed,
        "latency_ms_mean": statistics.mean(lat),
        "latency_ms_std": statistics.pstdev(lat),
        "latency_ms_min": min(lat),
        "latency_ms_max": max(lat),
        "container_cpu_percent_mean": statistics.mean(cpu_s) if cpu_s else None,
        "container_ram_mb_mean": statistics.mean(ram_s) if ram_s else None,
        "container_ram_mb_peak": max(ram_s) if ram_s else None,
        "gpu_power_w_mean": statistics.mean(g[0] for g in gpu_s) if gpu_s else None,
        "gpu_memory_mb_peak": max(g[1] for g in gpu_s) if gpu_s else None,
        "gpu_util_percent_mean": statistics.mean(g[2] for g in gpu_s) if gpu_s else None,
        "cpu_package_power_w": ((e1 - e0) / 1e6 / elapsed) if (e0 is not None and e1 is not None and e1 >= e0) else None,
        "notes": "cpu_package_power_w is whole CPU package via RAPL, null if unreadable. Samples: %d" % len(cpu_s),
    }
    os.makedirs("outputs", exist_ok=True)
    out_path = os.path.join("outputs", "measure_%s.json" % args.label)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
    print("saved to", out_path)


if __name__ == "__main__":
    main()
