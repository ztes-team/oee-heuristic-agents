"""The instances of the study: random TSPs with time windows and precedence.

    python examples/llm-repair/generator.py --check            every instance file is regenerated from its seed
    ZTES=../ztes-minimal python examples/llm-repair/generator.py --series [--first 101] [--count 20]

instance(seed, n, wlo, whi, npairs): n cities as integer points in [0, 100]²; the distance from i to j
is the Euclidean distance rounded down plus a random integer in [1, 25], so the matrix is asymmetric;
a random reference tour from city 0 fixes arrival times, and every city gets the window
[t − w, t + w] around its arrival t, with w drawn in [wlo, whi]; city 0 must be reached again by the
reference length plus 100; npairs precedence pairs [p, q] are drawn so that p comes before q in the
reference tour. The reference tour is feasible, so every instance has a feasible tour.

The four instances of llm-organize (in ZTES Minimal) are instance(1, 20, 100, 300, 3),
instance(6, 30, 100, 300, 4), instance(13, 30, 100, 300, 4) and instance(2, 40, 100, 300, 4).
The series (instances/series-n30) is, from seed 101 on, every instance(seed, 30, 100, 300, 4) whose
greedy tour (construct of llm-organize) is feasible, whose optimum HiGHS proves within 300 s, and at
which local search (descend of llm-organize) stops at least 2 % above that optimum, the first twenty.
--series needs ZTES (a checkout of ZTES Minimal, for construct and descend) and highspy (the solver
of examples/tsp-zero/optima.py).
"""
import argparse
import glob
import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def instance(seed, n, wlo, whi, npairs):
    r = random.Random(seed)
    xy = [(r.randint(0, 100), r.randint(0, 100)) for _ in range(n)]
    D = [[0 if i == j else int(((xy[i][0] - xy[j][0]) ** 2 + (xy[i][1] - xy[j][1]) ** 2) ** .5) + r.randint(1, 25)
          for j in range(n)] for i in range(n)]
    ref = [0] + r.sample(range(1, n), n - 1)
    t = 0
    A = [0] * n
    B = [0] * n
    for i in range(1, n):
        t += D[ref[i - 1]][ref[i]]
        w = r.randint(wlo, whi)
        A[ref[i]] = max(0, t - w)
        B[ref[i]] = t + w
    B[0] = t + D[ref[-1]][0] + 100
    idx = sorted(r.sample(range(1, n), 2 * npairs))
    P = [[ref[idx[2 * k]], ref[idx[2 * k + 1]]] for k in range(npairs)]
    return dict(D=D, A=A, B=B, PAIRS=P, gen=dict(seed=seed, n=n, wlo=wlo, whi=whi, npairs=npairs))


def check(paths):
    bad = 0
    for f in paths:
        I = json.loads(Path(f).read_text())
        g = I["gen"]
        J = instance(g["seed"], g["n"], g["wlo"], g["whi"], g["npairs"])
        same = all(I[k] == J[k] for k in ("D", "A", "B", "PAIRS"))
        bad += not same
        print(Path(f).name, "regenerated" if same else "DIFFERS")
    return bad


def series(first, count, out):
    ztes = Path(os.environ.get("ZTES", HERE.parents[2] / "ztes-minimal")).resolve()
    sys.path.insert(0, str(ztes / "examples" / "llm-organize"))
    sys.path.insert(0, str(HERE.parent / "tsp-zero"))
    import lib
    from optima import solve
    found = 0
    seed = first
    while found < count:
        I = instance(seed, 30, 100, 300, 4)
        D, A, B, P = I["D"], I["A"], I["B"], I["PAIRS"]
        w = lib.construct(D, A, B, P)
        if lib.evaluate(w, D, A, B, P)[0]:
            L = lib.evaluate(lib.descend(w, D, A, B, P), D, A, B, P)[1]
            ref = solve(D, A, B, P, 10 ** 9, 300)
            if ref["status"] == "Optimal" and 100 * (L - ref["length"]) / ref["length"] >= 2:
                I["reference"], I["ztes_local"] = ref, L
                (out / f"n30-s{seed}.json").write_text(json.dumps(I))
                found += 1
                print(seed, "local", L, "optimum", ref["length"], flush=True)
        seed += 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--series", action="store_true")
    p.add_argument("--first", type=int, default=101)
    p.add_argument("--count", type=int, default=20)
    p.add_argument("--out", default=str(HERE / "instances" / "series-n30"))
    a = p.parse_args()
    if a.check:
        sys.exit(1 if check(sorted(glob.glob(str(HERE / "instances" / "series-n30" / "*.json")))) else 0)
    if a.series:
        series(a.first, a.count, Path(a.out))


if __name__ == "__main__":
    main()
