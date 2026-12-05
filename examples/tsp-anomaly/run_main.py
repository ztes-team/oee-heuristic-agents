"""The main runs of tsp-anomaly and tsp-coop (designs, Amendment 1 of 5 December 2026). Not
executed by ZTES; seeds 1-3 are checked in ZTES afterwards (Amendment 1, change 8).

    pypy run_main.py [--workers 8] [--only smoke|all]

Before any run: the files of the code and inputs are checked against MANIFEST.json, and a smoke
check runs four small jobs that must give known results (the pilot run Z1, w = 750, seed 901 must
reach 4,195 after 10^6 operations, as it did in the pilot). Then the jobs, in this order:

  1. tsp-coop: RR and PR on seeds 1-38, 50,000 decision openings, from the tour U3786 with
     restarts (Amendment 1 of tsp-coop);
  2. tsp-anomaly Q2/Q4: half-widths 250 and 750 of window seeds 101-105, draw seeds 1-6, arms Z0,
     Z1-W, Z1, Z2, Z3, Z4a, Z4b, Z4, Z5 and GVNS (Z1 and Z4 belong to Q1 too and run once);
  3. tsp-anomaly Q1: the other runs of Z1 and Z4, the 50 instances, draw seeds 1-10.

Every run gets B = 10^8 operations and never the optimum; where the exact method had proved an
optimal tour before the freeze (exact_for_runs.json, 48 of the 50 instances), the run receives that
tour only to record counterexamples (C3), which changes no decision. Each finished job is appended as one JSON line to results/main_runs.jsonl; a job already
there is skipped, so the batch can be stopped and started again. results/main_progress.json says
how far it is. Any invalid certificate stops the batch (H1, HC2) and writes results/STOP.json.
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
RESULTS = ROOT / "results"
RUNS = RESULTS / "main_runs.jsonl"
PROGRESS = RESULTS / "main_progress.json"
STOP = RESULTS / "STOP.json"

B = 100_000_000
OPENINGS = 50_000
Q2_WIDTHS = (250, 750)
Q2_ARMS = ("Z0", "Z1-W", "Z1", "Z2", "Z3", "Z4a", "Z4b", "Z4", "Z5", "GVNS")
Q2_SEEDS = range(1, 7)
Q1_ARMS = ("Z1", "Z4")
Q1_SEEDS = range(1, 11)
COOP_SEEDS = range(1, 39)


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf8"))


def manifest_digest():
    man = ROOT / "MANIFEST.json"
    if not man.exists():
        raise SystemExit("MANIFEST.json is missing; the main runs run only the recorded code")
    for rel, digest in json.loads(man.read_text(encoding="utf8"))["files"].items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"{rel} differs from MANIFEST.json; the main runs run only the recorded code")
    return hashlib.sha256(man.read_bytes()).hexdigest()


def instances():
    fam = load("examples/tsp-anomaly/family2.json")
    exact = {}
    p = ROOT / "examples" / "tsp-anomaly" / "exact_for_runs.json"
    if p.exists():
        exact = {r["sha256"]: r for r in json.loads(p.read_text(encoding="utf8"))}
    return fam["main"], exact


def jobs():
    insts, _ = instances()
    out = [{"kind": "coop", "arm": a, "seed": s, "budget": OPENINGS} for s in COOP_SEEDS for a in ("RR", "PR")]
    q2 = [i for i in insts if i["half_width"] in Q2_WIDTHS]
    for s in Q2_SEEDS:
        for i in q2:
            for a in Q2_ARMS:
                out.append({"kind": "anomaly", "arm": a, "window_seed": i["seed"], "width": i["half_width"],
                            "seed": s, "budget": B, "sets": ["Q2"] + (["Q1"] if a in Q1_ARMS else [])})
    for s in Q1_SEEDS:
        for i in insts:
            if i["half_width"] in Q2_WIDTHS and s in Q2_SEEDS:
                continue
            for a in Q1_ARMS:
                out.append({"kind": "anomaly", "arm": a, "window_seed": i["seed"], "width": i["half_width"],
                            "seed": s, "budget": B, "sets": ["Q1"]})
    return out


def key(j):
    return (j["kind"], j["arm"], j.get("window_seed"), j.get("width"), j["seed"], j["budget"])


def u3786():
    fx = load("examples/tsp-coop/fixtures/p3_state.json")
    return {t["id"]: t for t in fx["state"]["earlier_feasible_tours"]}["U3786"]["walk"]


def work(j):
    from protocol import tsp_units as units
    from protocol import tsp_engine as eng
    from protocol import tsp_coop_engine as ce
    from protocol import gvns as G
    D = load("examples/vns-tw/system.json")["constants"]["D"]
    t0 = time.time()
    extra = {}
    if j["kind"] == "coop":
        fam = load("examples/tsp-zero/family.json")
        inst = {x["half_width"]: x for x in fam["instances"]}
        m = units.Model(D, inst[750]["A"], inst[750]["B"], fam["PAIRS"])
        res = ce.CoopRun(m, j["arm"], j["seed"], j["budget"], u3786(), restarts=True).run()
    else:
        insts, exact = instances()
        if j.get("pilot"):
            insts = load("examples/tsp-anomaly/family2.json")["pilot"]
        inst = [x for x in insts if x["seed"] == j["window_seed"] and x["half_width"] == j["width"]][0]
        m = units.Model(D, inst["A"], inst["B"], inst["PAIRS"])
        ex = exact.get(inst["sha256"])
        opt_walk = ex["walk"] if ex and ex.get("status") == "Optimal" else None
        if j["arm"] == "GVNS":
            res = G.GVNS(m, j["seed"], j["budget"]).run()
        else:
            res = eng.Run(m, eng.ARMS[j["arm"]], j["seed"], j["budget"], opt=None, opt_walk=opt_walk).run()
        extra = {"instance_sha256": inst["sha256"], "opt_walk_given": opt_walk is not None}
    rec = {"job": j, "seconds": round(time.time() - t0, 1), "result": res}
    rec.update(extra)
    return rec


def smoke():
    """Four small jobs with known outcomes; the main runs start only if all pass."""
    checks = []
    r = work({"kind": "anomaly", "arm": "Z1", "window_seed": 100, "width": 750, "seed": 901,
              "budget": 1_000_000, "pilot": True})["result"]
    checks.append(("Z1, pilot w=750, seed 901, 10^6 ops: best 4195 as in the pilot", r["best"] == 4195 and r["invalid"] == 0))
    r = work({"kind": "anomaly", "arm": "Z5", "window_seed": 100, "width": 750, "seed": 901,
              "budget": 200_000, "pilot": True})["result"]
    checks.append(("Z5, pilot w=750, 2*10^5 ops: runs, no invalid certificate", r["invalid"] == 0))
    r = work({"kind": "anomaly", "arm": "GVNS", "window_seed": 100, "width": 750, "seed": 901,
              "budget": 300_000, "pilot": True})["result"]
    checks.append(("GVNS, pilot w=750, 3*10^5 ops: a feasible tour, not below the optimum 3221",
                   r["feasible"] and r["best"] >= 3221))
    r = work({"kind": "coop", "arm": "PR", "seed": 904, "budget": 2_000})["result"]
    checks.append(("tsp-coop PR, seed 904, 2,000 openings: no invalid certificate", r["invalid"] == 0))
    for text, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + text, flush=True)
    return all(ok for _, ok in checks)


def write_progress(state):
    PROGRESS.write_text(json.dumps(state, indent=1), encoding="utf8")


def main(workers, only):
    digest = manifest_digest()
    RESULTS.mkdir(exist_ok=True)
    if STOP.exists():
        raise SystemExit("results/STOP.json exists: an invalid certificate stopped the batch; see that file")
    print("smoke check ...", flush=True)
    if not smoke():
        raise SystemExit("the smoke check failed; nothing was run")
    if only == "smoke":
        return
    done = set()
    if RUNS.exists():
        for line in RUNS.read_text(encoding="utf8").splitlines():
            if line.strip():
                done.add(key(json.loads(line)["job"]))
    alljobs = jobs()
    todo = [j for j in alljobs if key(j) not in done]
    info = {"python": sys.version.split()[0], "implementation": platform.python_implementation(),
            "platform": platform.platform(), "processor": platform.processor(), "manifest_sha256": digest}
    started = time.time()
    state = {"total": len(alljobs), "done": len(done), "started": time.strftime("%Y-%m-%d %H:%M:%S"),
             "workers": workers, "interpreter": info["implementation"] + " " + info["python"],
             "invalid": 0, "last": None, "seconds_this_session": 0, "jobs_this_session": 0}
    write_progress(state)
    print(len(done), "done,", len(todo), "to run, with", workers, "workers", flush=True)
    with mp.Pool(workers) as pool, RUNS.open("a", encoding="utf8") as f:
        for rec in pool.imap_unordered(work, todo):
            rec.update(info)
            f.write(json.dumps(rec) + "\n")
            f.flush()
            j, r = rec["job"], rec["result"]
            state["done"] += 1
            state["jobs_this_session"] += 1
            state["seconds_this_session"] = round(time.time() - started)
            state["invalid"] += r.get("invalid", 0)
            left = state["total"] - state["done"]
            rate = state["seconds_this_session"] / state["jobs_this_session"]
            state["hours_left_estimate"] = round(left * rate / 3600, 1)
            state["last"] = {"job": j, "seconds": rec["seconds"], "best": r.get("best"), "at": time.strftime("%H:%M:%S")}
            write_progress(state)
            print(time.strftime("%H:%M:%S"), f"{state['done']}/{state['total']}", j["kind"], j["arm"],
                  j.get("window_seed", ""), j.get("width", ""), j["seed"], f"{rec['seconds']}s",
                  "best", r.get("best"), "invalid", r.get("invalid"), flush=True)
            if r.get("invalid"):
                STOP.write_text(json.dumps({"job": j, "first_invalid": r.get("first_invalid")}, indent=1), encoding="utf8")
                pool.terminate()
                raise SystemExit("an invalid certificate: the batch stops (H1, HC2); see results/STOP.json")
    state["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_progress(state)
    print("all", state["total"], "jobs done", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only", default="all", choices=["all", "smoke"])
    a = ap.parse_args()
    main(a.workers, a.only)
