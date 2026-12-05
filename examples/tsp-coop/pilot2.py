"""The second pilot of tsp-coop (design, Amendment 1 of 5 December 2026). Not executed by ZTES.

After the first pilot (seeds 901-903) showed almost no joint changes, Amendment 1 starts every run
from the incumbent of 3,786 (the tour U3786 of the P3 fixture) and lets each attempt restart from a
prefix of the incumbent, as G15 does in tsp-anomaly. This pilot runs RR and PR on the fresh seeds
904-906 at 50,000 decision openings and decides one thing, by the rule fixed in Amendment 1 before
it runs: whether the median number of joint changes per run, over all six runs of both arms
together, is at least 5. Its results never enter a test (C10).

    python examples/tsp-coop/pilot2.py --out PATH.jsonl [--workers 2]
"""
import argparse
import json
import multiprocessing as mp
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

SEEDS = [904, 905, 906]
OPENINGS = 50000
GATE = 5


def start_tour():
    fx = json.loads((ROOT / "examples" / "tsp-coop" / "fixtures" / "p3_state.json").read_text(encoding="utf8"))
    tours = {t["id"]: t for t in fx["state"]["earlier_feasible_tours"]}
    return tours["U3786"]["walk"]


def work(job):
    from protocol import tsp_units as units
    from protocol import tsp_coop_engine as ce
    D = json.loads((ROOT / "examples" / "vns-tw" / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    fam = json.loads((ROOT / "examples" / "tsp-zero" / "family.json").read_text(encoding="utf8"))
    inst = {x["half_width"]: x for x in fam["instances"]}
    m = units.Model(D, inst[750]["A"], inst[750]["B"], fam["PAIRS"])
    t0 = time.time()
    res = ce.CoopRun(m, job["arm"], job["seed"], OPENINGS, start_tour(), restarts=True).run()
    return {"job": job, "seconds": round(time.time() - t0, 1), "result": res,
            "python": sys.version.split()[0], "implementation": platform.python_implementation(),
            "platform": platform.platform()}


def main(out, workers):
    path = Path(out)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                j = json.loads(line)["job"]
                done.add((j["arm"], j["seed"]))
    todo = [{"kind": "coop2", "arm": a, "seed": s, "budget": OPENINGS}
            for s in SEEDS for a in ("RR", "PR") if (a, s) not in done]
    with mp.Pool(workers) as pool, path.open("a", encoding="utf8") as f:
        for rec in pool.imap_unordered(work, todo):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            r = rec["result"]
            print(rec["job"]["arm"], rec["job"]["seed"], "joint", r["joint_changes"], "two-fresh",
                  r["decisions_with_two_fresh"], "best", r["best"], f"{rec['seconds']}s", flush=True)
    recs = [json.loads(x) for x in path.read_text(encoding="utf8").splitlines() if x.strip()]
    joint = [r["result"]["joint_changes"] for r in recs]
    med = statistics.median(joint) if joint else None
    print("joint changes per run:", joint, "median", med, "gate (>= %d):" % GATE,
          "met" if med is not None and med >= GATE else "not met")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    main(a.out, a.workers)
