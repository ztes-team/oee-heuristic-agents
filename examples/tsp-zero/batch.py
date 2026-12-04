"""The native runs of tsp-zero (DESIGN.md §8 and Amendment 1), resumable. Not executed by ZTES.

Each finished run is appended as one JSON line to the results file; a run already there is skipped,
so the batch can be stopped and started again. The instance (half-width 750) runs first, then the
window family.

    python examples/tsp-zero/batch.py --out runs.jsonl --workers 2 [--budget 1000000]
"""
import argparse
import json
import multiprocessing as mp
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def jobs(budget):
    out = []
    for seed in range(1, 21):
        for v, k in [("A0", 1), ("A1", 1), ("A2", 1), ("A3", 1), ("A4", 1), ("A4", 3), ("A4", 6), ("A5", 1), ("VNS", 1)]:
            out.append({"set": "instance", "variant": v, "k": k, "seed": seed, "width": 750, "budget": budget})
    for seed in range(1, 21):
        for w in [100, 250, 500, 750, None]:
            for v in ["A0", "A1", "A3", "A1-"]:
                out.append({"set": "family", "variant": v, "k": 1, "seed": seed, "width": w, "budget": budget})
    return out


def key(j):
    return (j["set"], j["variant"], j["k"], j["seed"], j["width"], j["budget"])


def work(j):
    def mod(name, path):
        s = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        return m
    if j["variant"] == "VNS":
        r = mod("vnsref", HERE / "vns.py").run(j["seed"], j["budget"], j["width"])
    else:
        r = mod("proto", HERE / "prototype.py").run(j["variant"], j["seed"], j["budget"], j["width"], j["k"])
    r["set"] = j["set"]
    return r


def main(out, workers, budget):
    path = Path(out)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            done.add((r["set"], r["variant"], r["k"], r["seed"], r["width"], r["budget"]))
    todo = [j for j in jobs(budget) if key(j) not in done]
    print(len(done), "done,", len(todo), "to run", flush=True)
    with mp.Pool(workers) as pool, path.open("a", encoding="utf8") as f:
        for r in pool.imap_unordered(work, todo):
            f.write(json.dumps(r) + "\n")
            f.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "runs.jsonl"))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget", type=int, default=1000000)
    a = ap.parse_args()
    main(a.out, a.workers, a.budget)
