"""The exact reference of tsp-anomaly (design, §2 and §4, open point O1, Amendment 1): the optimum of
every instance of family2.json and the time to prove it, with HiGHS. Not executed by ZTES.

The formulation is that of tsp-zero/optima.py: arc variables, service-start times with big-M
constraints, precedence by shortest paths and order variables against cycles of zero length; on an
instance without windows the length of its reference tour bounds the return time. (A multi-commodity
flow formulation was tried on the pilot instance without windows on 5 December 2026 and was not
better: after 600 s its bound was 1,565 against 1,587, its tour 1,642 against 1,662.) Instances
with windows get --limit seconds, those without --limit-open; where HiGHS does not prove
optimality within it, the best tour and the lower bound are recorded with the status. Every tour is
checked again here.

Results are appended to exact_<set>.jsonl one instance at a time, so the computation can be stopped
and started again; at the end exact_<set>.json holds all of them in the order of family2.json.

    python examples/tsp-anomaly/exact.py --set pilot|main [--limit 3600] [--limit-open 86400]
                                         [--only all|windows|open] [--workers 4]
"""
import argparse
import importlib.util
import json
import multiprocessing as mp
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TW = HERE.parent / "vns-tw"


def load_optima():
    spec = importlib.util.spec_from_file_location("optima", HERE.parent / "tsp-zero" / "optima.py")
    optima = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(optima)
    return optima


def tour_check(D, A, B, pairs, walk):
    pos = {c: k for k, c in enumerate(walk)}
    if sorted(walk) != list(range(len(D))) or walk[0] != 0 or any(pos[p] > pos[q] for p, q in pairs):
        return None
    t = length = 0
    for a, b in zip(walk, walk[1:] + [0]):
        length += D[a][b]
        t = max(t + D[a][b], A[b])
        if t > B[b]:
            return None
    return length


def work(task):
    inst, limit_w, limit_o = task
    D = json.loads((TW / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    ref = inst["reference_tour"]
    open_ = inst["half_width"] is None
    upper = tour_check(D, inst["A"], [min(b, 10 ** 9) for b in inst["B"]], inst["PAIRS"], ref)
    limit = limit_o if open_ else limit_w
    t0 = time.time()
    # without windows the return time is the length, so the reference tour bounds it
    r = load_optima().solve(D, inst["A"], inst["B"], inst["PAIRS"], upper if open_ else 10 ** 9, limit)
    r["seconds"] = round(time.time() - t0, 2)
    r["checked_length"] = tour_check(D, inst["A"], inst["B"], inst["PAIRS"], r["walk"]) if r["walk"] else None
    assert r["walk"] is None or r["checked_length"] == r["length"], "the tour of HiGHS does not check"
    r.update({"seed": inst["seed"], "half_width": inst["half_width"], "sha256": inst["sha256"],
              "limit": limit, "python": sys.version.split()[0], "platform": platform.platform()})
    return r


def main(which, limit_w, limit_o, only, workers):
    fam = json.loads((HERE / "family2.json").read_text(encoding="utf8"))
    insts = fam[which]
    out = HERE / f"exact_{which}.jsonl"
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf8").splitlines():
            if line.strip():
                done.add(json.loads(line)["sha256"])
    todo = [i for i in insts if i["sha256"] not in done
            and (only == "all" or (only == "open") == (i["half_width"] is None))]
    # the instances without windows and the widest windows take longest: start them first
    todo.sort(key=lambda i: -(10 ** 6 if i["half_width"] is None else i["half_width"]))
    print(len(done), "done,", len(todo), "to solve, with", workers, "workers", flush=True)
    with mp.Pool(workers) as pool, out.open("a", encoding="utf8") as f:
        for r in pool.imap_unordered(work, [(i, limit_w, limit_o) for i in todo]):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(time.strftime("%H:%M:%S"), r["seed"], r["half_width"], r["status"], r["length"],
                  r["bound"], r["seconds"], flush=True)
    recs = {json.loads(x)["sha256"]: json.loads(x) for x in out.read_text(encoding="utf8").splitlines() if x.strip()}
    if all(i["sha256"] in recs for i in insts):
        (HERE / f"exact_{which}.json").write_text(json.dumps([recs[i["sha256"]] for i in insts]), encoding="utf8")
        print("all", len(insts), "instances done; written", f"exact_{which}.json", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="pilot", choices=["pilot", "main"])
    ap.add_argument("--limit", type=int, default=3600, help="seconds per instance with windows")
    ap.add_argument("--limit-open", type=int, default=86400, help="seconds per instance without windows")
    ap.add_argument("--only", default="all", choices=["all", "windows", "open"])
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    main(a.set, a.limit, a.limit_open, a.only, a.workers)
