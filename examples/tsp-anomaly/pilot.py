"""The pilot of tsp-anomaly and tsp-coop (protocol-common C10; designs, draft 2). Not executed by
ZTES.

Its only purposes are to fix the budget B of tsp-anomaly and to measure the time of a run. It runs
on the instances of window seed 100 and the draw seeds 901-903, which the main runs never use; its
results are reported and never enter a test.

    python examples/tsp-anomaly/pilot.py --out PATH.jsonl [--workers 4] [--budget 100000000]

Jobs, in this order: tsp-coop, RR and PR on seeds 901-903 (50,000 decision openings each); then
tsp-anomaly, every arm Z0-Z5 at half-widths 250 and 750 of seed 100, seeds 901-903, at the pilot
budget. Each finished job is appended as one JSON line; a job already in the file is skipped, so
the pilot can be stopped and started again. Before any run the files of the code are checked
against MANIFEST.json, and their digest is written into every record.
"""
import argparse
import hashlib
import json
import multiprocessing as mp
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

SEEDS = [901, 902, 903]
WIDTHS = [250, 750]
ARMS = ["Z0", "Z1-W", "Z1", "Z2", "Z3", "Z4a", "Z4b", "Z4", "Z5"]
OPENINGS = 50000


def manifest_digest():
    man = ROOT / "MANIFEST.json"
    if not man.exists():
        return None
    files = json.loads(man.read_text(encoding="utf8"))["files"]
    for rel, digest in files.items():
        got = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{rel} differs from MANIFEST.json; the pilot runs only the recorded code")
    return hashlib.sha256(man.read_bytes()).hexdigest()


def jobs(budget):
    out = []
    for seed in SEEDS:
        for order in ("RR", "PR"):
            out.append({"kind": "coop", "arm": order, "width": 750, "seed": seed, "budget": OPENINGS})
    for seed in SEEDS:
        for width in WIDTHS:
            for arm in ARMS:
                out.append({"kind": "anomaly", "arm": arm, "width": width, "seed": seed, "budget": budget})
    return out


def key(j):
    return (j["kind"], j["arm"], j["width"], j["seed"], j["budget"])


def work(j):
    from protocol import tsp_units as units
    from protocol import tsp_engine as eng
    from protocol import tsp_coop_engine as ce
    D = json.loads((ROOT / "examples" / "vns-tw" / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    t0 = time.time()
    if j["kind"] == "coop":
        fam = json.loads((ROOT / "examples" / "tsp-zero" / "family.json").read_text(encoding="utf8"))
        inst = {x["half_width"]: x for x in fam["instances"]}
        m = units.Model(D, inst[750]["A"], inst[750]["B"], fam["PAIRS"])
        res = ce.CoopRun(m, j["arm"], j["seed"], j["budget"], inst[250]["reference"]["walk"]).run()
    else:
        fam = json.loads((ROOT / "examples" / "tsp-anomaly" / "family2.json").read_text(encoding="utf8"))
        inst = [x for x in fam["pilot"] if x["half_width"] == j["width"]][0]
        m = units.Model(D, inst["A"], inst["B"], inst["PAIRS"])
        res = eng.Run(m, eng.ARMS[j["arm"]], j["seed"], j["budget"]).run()
        res["instance_sha256"] = inst["sha256"]
    return {"job": j, "seconds": round(time.time() - t0, 1), "result": res}


def main(out, workers, budget):
    digest = manifest_digest()
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                done.add(key(json.loads(line)["job"]))
    todo = [j for j in jobs(budget) if key(j) not in done]
    info = {"python": sys.version.split()[0], "platform": platform.platform(),
            "processor": platform.processor(), "manifest_sha256": digest}
    print(len(done), "done,", len(todo), "to run, with", workers, "workers", flush=True)
    with mp.Pool(workers) as pool, path.open("a", encoding="utf8") as f:
        for rec in pool.imap_unordered(work, todo):
            rec.update(info)
            f.write(json.dumps(rec) + "\n")
            f.flush()
            j, r = rec["job"], rec["result"]
            print(time.strftime("%H:%M:%S"), j["kind"], j["arm"], j["width"], j["seed"],
                  f"{rec['seconds']}s", "invalid", r["invalid"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--budget", type=int, default=100_000_000)
    a = ap.parse_args()
    main(a.out, a.workers, a.budget)
