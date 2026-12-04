"""The analysis of tsp-zero (examples/tsp-zero/DESIGN.md, §6 and Amendments 1-2).

Written after the runs, without changing the decision rules of the design (see the note on the
analysis at the end of DESIGN.md). It reads the records of the main batch (batch.py) and of the
comparison of sharing against isolation (parallel.py), and prints every number of Section 6.3 and
of the rows H1-H5, H4b and H-W of Table 10 of the paper. With --figure it also draws Figure 3.

    python scripts/zero.py --runs results/tsp_zero_runs.jsonl \
        --parallel results/tsp_zero_parallel.jsonl [--figure figure3.png]

Standard library only; matplotlib and numpy only for --figure.
"""
import argparse
import json
import math
import random
import statistics as st
from collections import Counter

BUDGET = 1_000_000
OPT = 3415                  # ftv38 with windows of half-width 750 and precedence (optima.py)
BOOT_SEED, BOOT_N = 20261204, 10_000
WIDTHS = ["100", "250", "500", "750", "None"]


def load(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sign_test(pairs):
    """Two-sided sign test on paired values, lower is better; ties dropped (DESIGN.md §6).
    Returns (first better, second better, ties, p)."""
    a = sum(1 for x, y in pairs if x < y)
    b = sum(1 for x, y in pairs if x > y)
    n, m = a + b, min(a, b)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n) if n else 1.0
    return a, b, len(pairs) - n, round(p, 4)


def best(r):
    return r["best"] if r["best"] is not None else math.inf


def first(r):
    """Evaluations to the first feasible tour (Amendment 1); a run without one counts the budget."""
    return r["first_feasible"] if r["first_feasible"] is not None else BUDGET


def gap_pct(length, opt=OPT):
    return (length - opt) / opt * 100


def boot_median(xs, seed=BOOT_SEED, n=BOOT_N):
    rng = random.Random(seed)
    ms = sorted(st.median(rng.choices(xs, k=len(xs))) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def instance(runs):
    inst = {(r["variant"], r["k"], r["seed"]): r for r in runs if r["set"] == "instance"}
    get = lambda v, k, s: inst[(v, k, s)]
    seeds = range(1, 21)
    print("== The instance: ftv38 with windows of half-width 750, seeds 1-20, budget 10^6 ==")
    for v, k in [("A0", 1), ("A1", 1), ("A2", 1), ("A3", 1), ("A4", 1), ("A4", 3), ("A4", 6), ("A5", 1), ("VNS", 1)]:
        rs = [get(v, k, s) for s in seeds]
        bs = [r["best"] for r in rs if r["best"] is not None]
        ffs = [r["first_feasible"] for r in rs if r["first_feasible"] is not None]
        print(f"{v:>3} k={k}: runs with a tour {len(bs):2d}; median gap "
              f"{round(gap_pct(st.median(bs)), 1) if bs else '-'} %; optimum reached {sum(b == OPT for b in bs)}; "
              f"median first tour {st.median(ffs) if ffs else '-'} (none in {20 - len(ffs)})")
    # H1: no certified exclusion removes the optimum (G6 only for a tour at least as good; prototype.py)
    certified = [get(v, k, s) for v, k in [("A1", 1), ("A2", 1), ("A3", 1), ("A4", 1), ("A4", 3), ("A4", 6)] for s in seeds]
    ex = Counter()
    for r in [get("A1", 1, s) for s in seeds]:
        ex.update(r["exclusions"])
    tot = sum(ex.values())
    print("H1: runs of A1-A4 whose certified exclusions remove the optimum:",
          sum(1 for r in certified if r["optimum_removed_by"]), "of", len(certified),
          "| exclusions of A1 by unit (%):", {u: round(100 * c / tot, 1) for u, c in ex.items() if c})
    print("H2: A2 against A1, gap at the budget:", sign_test([(best(get("A2", 1, s)), best(get("A1", 1, s))) for s in seeds]),
          "| feasible rate:", sign_test([(-get("A2", 1, s)["feasible"] / get("A2", 1, s)["attempts"],
                                          -get("A1", 1, s)["feasible"] / get("A1", 1, s)["attempts"]) for s in seeds]))
    print("H3: A3 against A2, gap at the budget:", sign_test([(best(get("A3", 1, s)), best(get("A2", 1, s))) for s in seeds]),
          "| replay: open (the ZTES runs of seeds 1-3, Amendment 1)")
    print("H4: first tour, k = 3 against 1:", sign_test([(first(get("A4", 3, s)), first(get("A4", 1, s))) for s in seeds]),
          "| k = 6 against 3:", sign_test([(first(get("A4", 6, s)), first(get("A4", 3, s))) for s in seeds]))
    print("    A4 with k = 1 equals A3 in every seed:",
          all(get("A4", 1, s)["curve"] == get("A3", 1, s)["curve"] for s in seeds))
    a5 = [get("A5", 1, s) for s in seeds]
    print("H5: runs of A5 that lose the optimum:", sum(1 for r in a5 if r["optimum_removed_by"]),
          "| runs in which the uncertified unit pruned:", sum(1 for r in a5 if r["exclusions"]["A5"] > 0),
          "| runs with a tour:", sum(1 for r in a5 if r["best"] is not None))
    vns = [get("VNS", 1, s) for s in seeds]
    print("Reference: VNS first tour", sorted({r["first_feasible"] for r in vns}),
          "| A3 against VNS, gap at the budget:", sign_test([(best(get("A3", 1, s)), best(get("VNS", 1, s))) for s in seeds]))
    return get


def family(runs):
    fam = {(r["variant"], str(r["width"]), r["seed"]): r for r in runs if r["set"] == "family"}
    print("== The window family: H-W ==")
    for w in WIDTHS:
        ys, censored = [], 0
        for s in range(1, 21):
            a1, a1m = fam[("A1", w, s)], fam[("A1-", w, s)]
            W, Wx = first(a1m), first(a1)
            W_rho = a1["recognized"] - a1m["recognized"]   # units of G3-G5 published at recognition
            censored += (a1m["first_feasible"] is None) + (a1["first_feasible"] is None)
            ys.append((W - Wx - W_rho) / W)
        lo, hi = boot_median(ys)
        print(f"width {w:>4}: median yield {st.median(ys):+.4f}, 95 % interval [{lo:+.4f}, {hi:+.4f}], censored {censored}")
    for w in WIDTHS:
        line = []
        for v in ["A0", "A1-", "A1", "A3"]:
            rs = [fam[(v, w, s)] for s in range(1, 21)]
            bs = [r["best"] for r in rs if r["best"] is not None]
            opt = rs[0]["optimum"]
            line.append(f"{v}: tours {len(bs)}, optimum {sum(b == opt for b in bs)}, median gap "
                        f"{round(gap_pct(st.median(bs), opt), 1) if bs else '-'} %")
        print(f"width {w:>4}:", " | ".join(line))


def parallel(par, get):
    P = {(r["variant"], r["k"], r["seed"]): r for r in par}
    print("== Sharing against isolation: H4b and provenance (Amendment 2) ==")
    for k in (3, 6):
        sh = [P[("A4", k, s)] for s in range(1, 21)]
        iso = [P[("A4-iso", k, s)] for s in range(1, 21)]
        print(f"k={k}: H4b", sign_test([(best(a), best(b)) for a, b in zip(sh, iso)]),
              "| median best", st.median(best(r) for r in sh), "against", st.median(best(r) for r in iso),
              "| optimum", sum(r["best"] == OPT for r in sh), "against", sum(r["best"] == OPT for r in iso),
              "| median feasible", st.median(r["feasible"] for r in sh), "against", st.median(r["feasible"] for r in iso))
        prov = Counter()
        for r in sh:
            prov.update(r["provenance"]["G6"])
        tot = sum(prov.values())
        imp = sum(r["improvements"] for r in sh)
        print(f"      G6 own/another's/joint (%): {round(100 * prov['own'] / tot)}/{round(100 * prov['other'] / tot)}/"
              f"{round(100 * prov['joint'] / tot)}; improvements built on others {round(100 * sum(r['built_on_others'] for r in sh) / imp)} %, "
              f"joint tours {round(100 * sum(r['joint_tours'] for r in sh) / imp)} %")
        same = all(r["best"] == get("A4", k, r["seed"])["best"] and r["curve"] == get("A4", k, r["seed"])["curve"]
                   and r["first_feasible"] == get("A4", k, r["seed"])["first_feasible"] for r in sh)
        print(f"      traced runs equal the main batch in best tour, curve and first tour: {same}")


def figure(get, path):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 400})
    grid = np.unique(np.round(np.logspace(1, 6, 400)).astype(int))

    def median_curve(v, k):
        M = np.full((20, len(grid)), np.inf)
        for i, s in enumerate(range(1, 21)):
            for e, length in get(v, k, s)["curve"]:
                M[i, grid >= e] = gap_pct(length)
        med = np.median(M, axis=0)          # infinite while more than half of the runs have no tour
        med[~np.isfinite(med)] = np.nan
        return med
    series = [("A1", 1, "A1 certified units", "#6baed6"), ("A2", 1, "A2 + empirical patterns", "#2b7bba"),
              ("A3", 1, "A3 + governed library", "#08306b"), ("A4", 3, "A4, three constructors", "#d95f02"),
              ("VNS", 1, "VNS reference", "#555555")]
    meds = {v: median_curve(v, k) for v, k, _, _ in series}
    fig, ax = plt.subplots(figsize=(6.0, 2.6))
    fig.subplots_adjust(left=0.085, right=0.75, bottom=0.17, top=0.97)
    ends = []
    for v, k, label, c in series:
        ax.step(grid, meds[v], where="post", color=c, lw=2.0 if v == "A3" else 1.3,
                ls="--" if v == "VNS" else "-", zorder=3 if v == "A3" else 2)
        ok = np.isfinite(meds[v])
        ends.append((meds[v][ok][-1], label, c))
    top = max(np.nanmax(m) for m in meds.values())
    ax.set_xscale("log")
    ax.set_xlim(10, 1e6)
    ax.set_ylim(0, math.ceil(top / 5) * 5 + 2)
    ax.set_xticks([1e1, 1e2, 1e3, 1e4, 1e5, 1e6], ["10", "100", "1k", "10k", "100k", "1M"])
    ax.minorticks_off()
    ax.set_xlabel("Evaluations")
    ax.set_ylabel("Gap to the optimum (%)")
    step, last, ypos = ax.get_ylim()[1] * 0.075, -1e9, {}
    for i in sorted(range(len(ends)), key=lambda i: ends[i][0]):
        ypos[i] = last = max(ends[i][0], last + step)
    for i, (y0, label, c) in enumerate(ends):
        ax.annotate(label, xy=(1e6, y0), xytext=(1.25e6, ypos[i]), color=c, fontsize=8, va="center", ha="left",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=c, lw=0.5, shrinkA=0, shrinkB=0))
    fig.savefig(path)
    print("Figure 3 written to", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="records of batch.py")
    ap.add_argument("--parallel", help="records of parallel.py (H4b and provenance)")
    ap.add_argument("--figure", help="write Figure 3 of the paper to this PNG")
    a = ap.parse_args()
    runs = load(a.runs)
    get = instance(runs)
    family(runs)
    if a.parallel:
        parallel(load(a.parallel), get)
    if a.figure:
        figure(get, a.figure)
