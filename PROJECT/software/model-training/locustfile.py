"""
Beban bertahap untuk uji concurrency dan stress, subbab 3.4.3 proposal.

Tahap awal 1 koneksi dipakai sebagai nilai dasar latensi p95. Lalu LEVELS koneksi bersamaan, tiap level
ditahan HOLD detik. Level sampai CONC_MAX selalu dijalankan penuh, itulah uji concurrency. Di atasnya
adalah stress test, dihentikan setelah satu level yang memenuhi syarat gagal, yaitu rasio galat minimal
5 persen, p95 lebih dari 3 kali nilai dasar, atau tidak ada permintaan yang selesai.

Setiap permintaan dicatat sendiri, hasilnya ke OUT.json. Statistik dihitung ulang oleh analisis_beban.py
dengan membuang SETTLE detik pertama tiap tahap.

Semua pengaturan lewat variabel lingkungan, lihat run_beban.sh.
"""
import base64
import json
import os
import time

from locust import HttpUser, LoadTestShape, constant, events, task

SAMPLE = os.environ.get("SAMPLE", "sample.jpg")
OUT = os.environ.get("OUT", "outputs/beban_tmp")
LEVELS = [int(x) for x in os.environ.get("LEVELS", "50,100,150,200,250,300,350,400,450,500").split(",")]
HOLD = float(os.environ.get("HOLD", "60"))
BASE = float(os.environ.get("BASE", "30"))
SETTLE = float(os.environ.get("SETTLE", "10"))
CONC_MAX = int(os.environ.get("CONC_MAX", "200"))
TIMEOUT = float(os.environ.get("TIMEOUT", "30"))
ERR_FAIL = 0.05
LAT_FACTOR = 3.0

with open(SAMPLE, "rb") as f:
    PAYLOAD = json.dumps({"image": "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()})

ROWS = [("baseline", 1, BASE)] + [("u%d" % n, n, HOLD) for n in LEVELS]
RECORDS = []  # waktu sejak mulai, nama tahap, ms, berhasil
STATE = {"stage": None, "t0": None, "t0_epoch": None, "start": {}, "stopped_by": None}


def pct(values, q):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def stage_stats(name):
    start = STATE["start"].get(name)
    if start is None:
        return None
    recs = [r for r in RECORDS if r[1] == name and r[0] >= start + SETTLE]
    ok = [r[2] for r in recs if r[3]]
    return {"n": len(recs), "err": (len(recs) - len(ok)) / len(recs) if recs else 1.0, "p95": pct(ok, 95)}


def failed(name):
    """Mengembalikan alasan gagal untuk tahap name, atau None."""
    s, base = stage_stats(name), stage_stats("baseline")
    if s is None:
        return None
    if s["n"] == 0:
        return "tidak ada permintaan yang selesai"
    if s["err"] >= ERR_FAIL:
        return "rasio galat %.1f persen" % (s["err"] * 100)
    if base and base["p95"] and s["p95"] and s["p95"] > LAT_FACTOR * base["p95"]:
        return "p95 %.0f ms lebih dari %.0f kali nilai dasar %.0f ms" % (s["p95"], LAT_FACTOR, base["p95"])
    return None


@events.test_start.add_listener
def on_start(environment, **kwargs):
    STATE["t0"] = time.time()
    STATE["t0_epoch"] = STATE["t0"]


@events.request.add_listener
def on_request(response_time=0, exception=None, **kwargs):
    if STATE["t0"] is None or STATE["stage"] in (None, "selesai"):
        return
    RECORDS.append((round(time.time() - STATE["t0"], 3), STATE["stage"], float(response_time), exception is None))


@events.quitting.add_listener
def on_quit(environment, **kwargs):
    folder = os.path.dirname(OUT)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(OUT + ".json", "w") as f:
        json.dump({
            "settings": {"levels": LEVELS, "hold": HOLD, "base": BASE, "settle": SETTLE, "conc_max": CONC_MAX,
                         "timeout": TIMEOUT, "sample": SAMPLE},
            "t0_epoch": STATE["t0_epoch"], "stage_start": STATE["start"], "stopped_by": STATE["stopped_by"],
            "records": RECORDS,
        }, f)
    print("Hasil beban tersimpan di", OUT + ".json", "| berhenti karena:", STATE["stopped_by"] or "level habis")


class Predict(HttpUser):
    wait_time = constant(0)

    @task
    def predict(self):
        with self.client.post("/predict", data=PAYLOAD, headers={"Content-Type": "application/json"},
                              timeout=TIMEOUT, catch_response=True, name="/predict") as r:
            if r.status_code != 200:
                r.failure("HTTP %s" % r.status_code)


class Staircase(LoadTestShape):
    def tick(self):
        t = self.get_run_time()
        begin = 0.0
        for name, users, dur in ROWS:
            if t < begin + dur:
                if STATE["stage"] != name:
                    prev = STATE["stage"]
                    if prev and prev != "baseline" and int(prev[1:]) > CONC_MAX:
                        why = failed(prev)
                        if why:
                            STATE["stopped_by"] = "%s: %s" % (prev, why)
                            STATE["stage"] = "selesai"
                            return None
                    STATE["stage"] = name
                    STATE["start"][name] = t
                return users, max(users, 20)
            begin += dur
        STATE["stage"] = "selesai"
        return None
