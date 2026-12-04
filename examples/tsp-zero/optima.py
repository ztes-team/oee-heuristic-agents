"""Reference values of the window family (DESIGN.md §1, open question Q15), with HiGHS. Not executed
by ZTES; the values are written into family.json before any run of the agents.

The formulation is that of optima.json of vns-tw: arc variables, service-start times with big-M
constraints, precedence by shortest paths, and order variables against cycles of zero length. Each
instance gets a fixed time limit; where HiGHS does not prove optimality within it, the best tour and
the lower bound are recorded instead.

    python examples/tsp-zero/optima.py [--limit SECONDS]
"""
import argparse
import json
from pathlib import Path

import highspy
import numpy as np

HERE = Path(__file__).resolve().parent
TW = HERE.parent / "vns-tw"


def shortest_paths(D):
    n = len(D)
    sp = [row[:] for row in D]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if sp[i][k] + sp[k][j] < sp[i][j]:
                    sp[i][j] = sp[i][k] + sp[k][j]
    return sp


def solve(D, A, B, PAIRS, upper, limit):
    """Minimum length of a tour from city 0 that serves every city within its window (waiting
    allowed) and respects the precedence pairs. `upper` bounds the return time where B is open."""
    n = len(D)
    B = [min(b, upper) for b in B]
    sp = shortest_paths(D)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(limit))
    h.setOptionValue("mip_rel_gap", 0.0)
    inf = highspy.kHighsInf
    x = {}
    for i in range(n):
        for j in range(n):
            if i != j:
                x[i, j] = h.addVariable(0, 1, D[i][j])
    T = {i: h.addVariable(A[i], B[i], 0) for i in range(1, n)}
    end = h.addVariable(0, B[0], 0)
    u = {i: h.addVariable(1, n - 1, 0) for i in range(1, n)}
    h.setOptionValue("mip_feasibility_tolerance", 1e-9)
    for v in x.values():
        h.changeColIntegrality(v.index, highspy.HighsVarType.kInteger)
    for i in range(n):
        h.addRow(1, 1, n - 1, [x[i, j].index for j in range(n) if j != i], [1.0] * (n - 1))
        h.addRow(1, 1, n - 1, [x[j, i].index for j in range(n) if j != i], [1.0] * (n - 1))
    for i in range(n):
        for j in range(1, n):
            if i == j:
                continue
            ti = 0 if i == 0 else None
            M = (B[i] if i else 0) + D[i][j] - A[j]
            if M <= 0:
                continue                         # the constraint can never bind
            # T_j - T_i - M x_ij >= D_ij - M
            idx, val = [T[j].index, x[i, j].index], [1.0, -float(M)]
            if ti is None:
                idx.append(T[i].index); val.append(-1.0)
            h.addRow(D[i][j] - M, inf, len(idx), idx, val)
            if i:
                # u_j - u_i - (n - 1) x_ij >= 2 - n
                h.addRow(2 - n, inf, 3, [u[j].index, u[i].index, x[i, j].index], [1.0, -1.0, -(n - 1.0)])
    for i in range(1, n):
        M = B[i] + D[i][0]
        h.addRow(D[i][0] - M, inf, 3, [end.index, T[i].index, x[i, 0].index], [1.0, -1.0, -float(M)])
    for p, q in PAIRS:
        if p and q:
            h.addRow(sp[p][q], inf, 2, [T[q].index, T[p].index], [1.0, -1.0])
    h.run()
    info = h.getInfo()
    status = h.modelStatusToString(h.getModelStatus())
    sol = h.getSolution().col_value
    walk, c = [0], 0
    for step in range(n - 1):
        nxt = [j for j in range(n) if j != c and sol[x[c, j].index] > 0.5]
        if not nxt:
            break
        c = nxt[0]
        walk.append(c)
    length = sum(D[walk[k - 1]][walk[k]] for k in range(1, len(walk))) + D[walk[-1]][0]
    return {"status": status, "length": int(round(length)) if len(walk) == n else None,
            "bound": int(np.ceil(info.mip_dual_bound - 1e-6)), "walk": walk if len(walk) == n else None}


def main(limit):
    fam = json.loads((HERE / "family.json").read_text(encoding="utf8"))
    D = json.loads((TW / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    for inst in fam["instances"]:
        # without windows the return time is the length, so the reference tour (5,321) bounds it
        upper = 5321 if inst["half_width"] is None else 10 ** 9
        r = solve(D, inst["A"], inst["B"], fam["PAIRS"], upper, limit)
        inst["reference"] = r
        print(inst["half_width"], r["status"], r["length"], r["bound"])
    (HERE / "family.json").write_text(json.dumps(fam), encoding="utf8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=600)
    main(ap.parse_args().limit)
