"""The analysis of tsp-anomaly and tsp-coop (designs, §5-§6, Amendment 1; protocol-common C5, C8).
Frozen with its tests before the main runs (C9) and then run unchanged. Not executed by ZTES.

    python analysis.py --runs results/main_runs.jsonl --exact exact_main.json --out results/analysis

Writes <out>.json (every number, with its status labels) and <out>.md (the tables). Every number
is native; its ZTES degree is "open" until the check of seeds 1-3 (Amendment 1, change 8) is done.

Statistics (C5): the unit is a pair of runs on one instance and one draw seed; wins, losses and
ties with 95 % Wilson intervals; the exact two-sided sign test on the untied pairs; the median
paired difference with its 95 % order-statistic interval and actual coverage; Holm's adjustment
within a question. A test that is not significant is reported as "no reliable difference at this
budget".
"""
import argparse
import json
import math
from pathlib import Path

B = 100_000_000
ANYTIME = (10_000_000, 30_000_000, 50_000_000, 100_000_000)
ALPHA = 0.05

# --- C5 statistics -----------------------------------------------------------------------------


def binom_pmf(k, n, p=0.5):
    return math.comb(n, k) * p ** k * (1 - p) ** (n - k)


def sign_test(wins, losses):
    """Exact two-sided sign test on the untied pairs."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    p = 2 * sum(binom_pmf(i, n) for i in range(k + 1))
    return min(1.0, p)


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    ph = k / n
    den = 1 + z * z / n
    centre = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def median_ci(xs, conf=0.95):
    """Order-statistic interval [x_(r), x_(n+1-r)] for the median, with r the largest rank whose
    coverage is still >= conf; returns (low, high, actual coverage), or Nones when n is too small."""
    s = sorted(xs)
    n = len(s)
    best = None
    for r in range(1, n // 2 + 1):
        cov = 1 - 2 * sum(binom_pmf(i, n) for i in range(r))
        if cov >= conf:
            best = (s[r - 1], s[n - r], cov)
    return best if best else (None, None, None)


def holm(pvals):
    """Holm-adjusted p-values, in the order given."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, run = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        adj[i] = run
    return adj


def compare(pairs, better):
    """pairs: list of (a, b); better(a, b) -> 1 if a wins, -1 if b wins, 0 tie."""
    w = l = t = 0
    for a, b in pairs:
        c = better(a, b)
        w += c > 0
        l += c < 0
        t += c == 0
    n = w + l + t
    return {"pairs": n, "wins": w, "losses": l, "ties": t,
            "wins_wilson": wilson(w, n), "losses_wilson": wilson(l, n), "ties_wilson": wilson(t, n),
            "p_sign": sign_test(w, l)}


def verdict(p_adj, wins, losses):
    if p_adj is not None and p_adj < ALPHA:
        return "supported" if wins > losses else "reversed"
    return "no reliable difference at this budget"


# --- measures of one run -------------------------------------------------------------------------


def final_gap(res, opt):
    best = res.get("best")
    return math.inf if best is None else (best - opt) / opt


def ops_to_final(res, budget=B):
    curve = res.get("curve") or []
    return curve[-1][0] if curve else budget


def ops_to(res, threshold, budget=B):
    """Operations to the first tour of value <= threshold; None if censored at the budget."""
    for ops, v in res.get("curve") or []:
        if v <= threshold:
            return ops
    return None


def targets(res, opt, budget=B):
    curve = res.get("curve") or []
    return {"first": curve[0][0] if curve else None,
            "gap10": ops_to(res, opt * 1.10, budget), "gap5": ops_to(res, opt * 1.05, budget),
            "optimum": ops_to(res, opt, budget)}


def value_at(res, ops):
    v = None
    for o, val in res.get("curve") or []:
        if o <= ops:
            v = val
    return v


def primal_integral(res, opt, budget=B):
    """Berthold (2013): the primal gap |v - opt| / max(|v|, |opt|), 1 before the first tour,
    integrated over the operations from 0 to the budget and divided by it."""
    curve = [c for c in (res.get("curve") or []) if c[0] <= budget]
    total, last_ops, gap = 0.0, 0, 1.0
    for ops, v in curve:
        total += gap * (ops - last_ops)
        last_ops, gap = ops, (abs(v - opt) / max(abs(v), abs(opt)) if v != opt else 0.0)
    total += gap * (budget - last_ops)
    return total / budget


def km_median(times, budget=B):
    """Kaplan-Meier median of times to an event, None = censored at the budget; None if the
    survival curve never falls to one half."""
    n = len(times)
    events = sorted(t for t in times if t is not None)
    at_risk, surv = n, 1.0
    i = 0
    while i < len(events):
        t = events[i]
        d = 0
        while i < len(events) and events[i] == t:
            d += 1
            i += 1
        surv *= (1 - d / at_risk)
        at_risk -= d
        if surv <= 0.5:
            return t
    return None


def lexi(a, b):
    """Amendment 1, change 3: smaller gap at B wins; at equal gap fewer operations to the final
    value wins; equal in both ties. a and b are (gap, ops_final)."""
    if a[0] != b[0]:
        return 1 if a[0] < b[0] else -1
    if a[1] != b[1]:
        return 1 if a[1] < b[1] else -1
    return 0


# --- loading --------------------------------------------------------------------------------------


def load_runs(path):
    recs = []
    for line in Path(path).read_text(encoding="utf8").splitlines():
        if line.strip():
            recs.append(json.loads(line))
    return recs


def anomaly_key(rec):
    j = rec["job"]
    return (j.get("window_seed", 100), j["width"], j["arm"], j["seed"])


def instance_opt(rec, exact_by_sha, exact_by_inst):
    sha = rec.get("instance_sha256") or rec["result"].get("instance_sha256")
    if sha in exact_by_sha:
        return exact_by_sha[sha]
    j = rec["job"]
    return exact_by_inst.get((j.get("window_seed", 100), j["width"]))


# --- the analysis ---------------------------------------------------------------------------------


def analyse(recs, exact):
    exact_by_sha = {e["sha256"]: e for e in exact}
    exact_by_inst = {(e["seed"], e["half_width"]): e for e in exact}
    out = {"status": {"source": "native", "ztes": "open"}, "anomaly": {}, "coop": {}}
    an = [r for r in recs if r["job"]["kind"] == "anomaly"]
    co = [r for r in recs if r["job"]["kind"] == "coop"]
    runs = {}
    for r in an:
        ex = instance_opt(r, exact_by_sha, exact_by_inst)
        # the best known value: the proved optimum, else the best of HiGHS and of every run
        runs[anomaly_key(r)] = (r, ex)
    best_known = {}
    for (ws, w, arm, s), (r, ex) in runs.items():
        k = (ws, w)
        cands = [x for x in [ex and ex.get("length"), r["result"].get("best")] if x is not None]
        if cands:
            best_known[k] = min([best_known.get(k, math.inf)] + cands)

    def opt_of(ws, w):
        ex = exact_by_inst.get((ws, w))
        if ex and ex.get("status") == "Optimal":
            return ex["length"], "proved"
        return best_known.get((ws, w)), "best known"

    A = out["anomaly"]
    # H1: warrant
    A["H1"] = {"runs": len(an), "certificates_checked": sum(r["result"].get("checks", 0) for r in an),
               "invalid": sum(r["result"].get("invalid", 0) for r in an),
               "counterexamples_certified": sum(1 for r in an for c in r["result"].get("counterexamples", [])
                                                if c.get("unit") != "A5")}
    A["H1"]["verdict"] = "supported" if A["H1"]["invalid"] == 0 and A["H1"]["counterexamples_certified"] == 0 else "rejected"

    # per-run measures
    table = {}
    for (ws, w, arm, s), (r, ex) in runs.items():
        opt, kind = opt_of(ws, w)
        res = r["result"]
        if opt is None:
            continue
        table[(ws, w, arm, s)] = {
            "gap": final_gap(res, opt), "ops_final": ops_to_final(res, res.get("budget", B)),
            "targets": targets(res, opt, res.get("budget", B)), "pi": primal_integral(res, opt, res.get("budget", B)),
            "anytime": {str(t): value_at(res, t) for t in ANYTIME}, "opt": opt, "opt_kind": kind,
            "ys": (res.get("diagnostics", {}).get("ys_num", 0), res.get("diagnostics", {}).get("ys_den", 0)),
            "first": (res.get("curve") or [[None]])[0][0] if res.get("curve") else None}

    # H2, H3a, H3b: lexicographic, 60 pairs of both widths, Holm over three
    q2_inst = sorted({(ws, w) for (ws, w, arm, s) in table if w in (250, 750)})
    seeds = sorted({s for (ws, w, arm, s) in table if w in (250, 750)})
    hyps = [("H2", "Z3", "Z2"), ("H3a", "Z4a", "Z3"), ("H3b", "Z4b", "Z3")]
    res_h = []
    for name, x, y in hyps:
        pairs = []
        for (ws, w) in q2_inst:
            for s in seeds:
                a, b = table.get((ws, w, x, s)), table.get((ws, w, y, s))
                if a and b:
                    pairs.append(((a["gap"], a["ops_final"]), (b["gap"], b["ops_final"])))
        c = compare(pairs, lexi)
        c.update({"arm": x, "against": y})
        per_width = {}
        for wd in (250, 750):
            gd = [table[(ws, wd, x, s)]["gap"] - table[(ws, wd, y, s)]["gap"]
                  for (ws, w2) in q2_inst if w2 == wd for s in seeds
                  if (ws, wd, x, s) in table and (ws, wd, y, s) in table
                  and math.isfinite(table[(ws, wd, x, s)]["gap"]) and math.isfinite(table[(ws, wd, y, s)]["gap"])]
            lo, hi, cov = median_ci(gd)
            per_width[str(wd)] = {"pairs": len(gd), "median_gap_difference": median(gd),
                                  "ci95": [lo, hi], "coverage": cov}
        c["per_width"] = per_width
        res_h.append((name, c))
    adj = holm([c["p_sign"] for _, c in res_h])
    for (name, c), pa in zip(res_h, adj):
        c["p_holm"] = pa
        c["verdict"] = verdict(pa, c["wins"], c["losses"])
        A[name] = c

    # H5: negative control
    z5 = [r for r in an if r["job"]["arm"] == "Z5"]
    lost = [r for r in z5 if any(c.get("unit") == "A5" for c in r["result"].get("counterexamples", []))]
    pruned = [r for r in z5 if r["result"].get("exclusions", {}).get("A5", 0) > 0]
    A["H5"] = {"runs": len(z5), "lost_optimum": len(lost), "pruned": len(pruned),
               "optimal_tour_given": sum(1 for r in z5 if r.get("opt_walk_given")),
               "verdict": "supported" if lost else "not supported"}

    # H-W1: structural yield of Z1
    ys = {}
    for (ws, w, arm, s), m in table.items():
        if arm == "Z1" and m["ys"][1]:
            ys.setdefault((ws, w), []).append(m["ys"][0] / m["ys"][1])
    med = {k: median(v) for k, v in ys.items()}
    windowed = [(w, v) for (ws, w), v in med.items() if w is not None]
    rho, p_one = spearman_negative(windowed)
    zero = [v for (ws, w), v in med.items() if w is None]
    A["HW1"] = {"instances_with_windows": len(windowed), "spearman_rho": rho, "p_one_sided": p_one,
                "instances_without_windows": len(zero), "ys_without_windows": zero,
                "median_ys_by_instance": {f"{ws}/{w}": v for (ws, w), v in sorted(med.items(), key=lambda x: (x[0][0], x[0][1] or 0))}}
    A["HW1"]["verdict"] = ("supported" if rho is not None and p_one < ALPHA and rho < 0 and all(v == 0 for v in zero)
                           else "not supported")

    # H-W2: Z1 to a first tour, 250 against 100 and against 750, 50 pairs each, Holm over two
    def first_ops(ws, w, s):
        m = table.get((ws, w, "Z1", s))
        if not m:
            return None
        return m["first"] if m["first"] is not None else B   # censored: at least B
    hw2 = []
    for other in (100, 750):
        pairs = [(first_ops(ws, 250, s), first_ops(ws, other, s))
                 for ws in sorted({k[0] for k in table}) for s in range(1, 11)
                 if first_ops(ws, 250, s) is not None and first_ops(ws, other, s) is not None]
        c = compare(pairs, lambda a, b: (a > b) - (a < b))      # "win" = more work at 250
        c["against_width"] = other
        hw2.append(c)
    adj = holm([c["p_sign"] for c in hw2])
    for c, pa in zip(hw2, adj):
        c["p_holm"] = pa
    A["HW2"] = {"250_vs_100": hw2[0], "250_vs_750": hw2[1],
                "verdict": "supported" if all(c["p_holm"] < ALPHA and c["wins"] > c["losses"] for c in hw2)
                else "not supported"}

    # described: every arm by width
    desc = {}
    for (ws, w, arm, s), m in table.items():
        d = desc.setdefault(f"{arm}|{w}", {"gap": [], "pi": [], "opt_ops": [], "first": []})
        d["gap"].append(m["gap"])
        d["pi"].append(m["pi"])
        d["opt_ops"].append(m["targets"]["optimum"])
        d["first"].append(m["targets"]["first"])
    A["described"] = {k: {"runs": len(v["gap"]),
                          "median_gap_percent": (lambda x: None if x is None or not math.isfinite(x) else 100 * x)(median(v["gap"])),
                          "no_tour": sum(1 for g in v["gap"] if not math.isfinite(g)),
                          "median_primal_integral": median(v["pi"]),
                          "km_median_ops_to_optimum": km_median(v["opt_ops"]),
                          "reached_optimum": sum(1 for x in v["opt_ops"] if x is not None),
                          "km_median_ops_to_first": km_median(v["first"])}
                      for k, v in sorted(desc.items())}
    A["optima"] = {f"{k[0]}/{k[1]}": opt_of(*k) for k in sorted({(ws, w) for (ws, w, a, s) in table}, key=lambda x: (x[0], x[1] or 0))}

    # --- tsp-coop
    C = out["coop"]
    C["HC2"] = {"runs": len(co), "certificates_checked": sum(r["result"].get("checks", 0) for r in co),
                "invalid": sum(r["result"].get("invalid", 0) for r in co)}
    C["HC2"]["verdict"] = "supported" if C["HC2"]["invalid"] == 0 else "rejected"
    by = {(r["job"]["arm"], r["job"]["seed"]): r["result"] for r in co}
    seeds_c = sorted({s for (a, s) in by if (("RR", s) in by and ("PR", s) in by)})
    joint = sum(by[k]["joint_changes"] for k in by)
    openings = sum(by[k]["openings"] for k in by)
    C["HC1"] = {"gate": "not met (second pilot: median 3 joint changes per run; Amendment 1)",
                "standing": "not decidable at this rate", "joint_changes": joint, "openings": openings,
                "per_1000": 1000 * joint / openings if openings else None,
                "upper95_per_1000": 1000 * poisson_upper(joint) / openings if openings else None,
                "decisions_with_two_fresh": sum(by[k]["decisions_with_two_fresh"] for k in by)}
    C["HC1"]["described_pairs"] = compare([(by[("PR", s)]["joint_changes"], by[("RR", s)]["joint_changes"]) for s in seeds_c],
                                          lambda a, b: (a > b) - (a < b))
    sec = []
    fi = lambda r: r["first_improvement"] if r["first_improvement"] is not None else r["openings"]
    sec.append(("first_improvement", compare([(fi(by[("PR", s)]), fi(by[("RR", s)])) for s in seeds_c],
                                              lambda a, b: (a < b) - (a > b))))
    sec.append(("final_tour", compare([(by[("PR", s)]["best"], by[("RR", s)]["best"]) for s in seeds_c],
                                       lambda a, b: (a < b) - (a > b))))
    adj = holm([c["p_sign"] for _, c in sec])
    for (name, c), pa in zip(sec, adj):
        c["p_holm"] = pa
        c["verdict"] = verdict(pa, c["wins"], c["losses"])
        C[name] = c
    return out


def spearman_negative(xy):
    """Spearman's rho of (x, y) and the one-sided p-value for rho < 0 (t approximation)."""
    n = len(xy)
    if n < 4:
        return None, None
    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks([x for x, _ in xy]), ranks([y for _, y in xy])
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    if den == 0:
        return None, None
    rho = num / den
    if abs(rho) >= 1:
        return rho, 0.0 if rho < 0 else 1.0
    t = rho * math.sqrt((n - 2) / (1 - rho * rho))
    return rho, student_t_cdf(t, n - 2)


def student_t_cdf(t, df):
    """CDF of Student's t by the regularized incomplete beta function."""
    x = df / (df + t * t)
    ib = betainc(df / 2, 0.5, x)
    return 0.5 * ib if t < 0 else 1 - 0.5 * ib


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b) by its continued fraction (Numerical Recipes)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbeta) * _betacf(a, b, x) / a
    return 1 - math.exp(lbeta) * _betacf(b, a, 1 - x) / b


def _betacf(a, b, x, eps=1e-14, itmax=500):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
        delta = d * c
        h *= delta
        if abs(delta - 1) < eps:
            break
    return h


def poisson_upper(k, conf=0.95):
    """Exact two-sided (1-conf) upper bound of a Poisson mean after k events, by bisection on
    P(X <= k; mu) = (1-conf)/2."""
    target = (1 - conf) / 2
    lo, hi = float(k), float(k) + 10 * math.sqrt(k + 1) + 10
    def cdf(mu):
        term = s = math.exp(-mu)
        for i in range(1, k + 1):
            term *= mu / i
            s += term
        return s
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def fmt(x, digits=4):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.{digits}g}"
    return str(x)


def report(out):
    A, C = out["anomaly"], out["coop"]
    lines = ["# Analysis of tsp-anomaly and tsp-coop", "",
             f"Source: native; ZTES check: {out['status']['ztes']}.", "",
             "## Confirmatory", "", "| Hypothesis | Pairs or runs | Wins / losses / ties | p (Holm) | Verdict |", "|---|---|---|---|---|"]
    lines.append(f"| H1 warrant | {A['H1']['runs']} runs, {A['H1']['certificates_checked']} certificates | invalid {A['H1']['invalid']} | — | {A['H1']['verdict']} |")
    for h in ("H2", "H3a", "H3b"):
        c = A[h]
        lines.append(f"| {h} {c['arm']} vs {c['against']} | {c['pairs']} | {c['wins']} / {c['losses']} / {c['ties']} | {c['p_holm']:.4g} | {c['verdict']} |")
    lines.append(f"| H5 negative control | {A['H5']['runs']} runs | lost the optimum in {A['H5']['lost_optimum']} | — | {A['H5']['verdict']} |")
    hw = A["HW1"]
    lines.append(f"| H-W1 | {hw['instances_with_windows']} + {hw['instances_without_windows']} instances | rho {fmt(hw['spearman_rho'])} | {fmt(hw['p_one_sided'])} | {hw['verdict']} |")
    for k in ("250_vs_100", "250_vs_750"):
        c = A["HW2"][k]
        lines.append(f"| H-W2 {k} | {c['pairs']} | {c['wins']} / {c['losses']} / {c['ties']} | {c['p_holm']:.4g} | — |")
    lines.append(f"| H-W2 (both) | | | | {A['HW2']['verdict']} |")
    lines.append(f"| HC2 warrant (coop) | {C['HC2']['runs']} runs | invalid {C['HC2']['invalid']} | — | {C['HC2']['verdict']} |")
    lines.append(f"| HC1 (coop) | {C['HC1']['openings']} openings | {C['HC1']['joint_changes']} joint changes; {fmt(C['HC1']['per_1000'])} per 1,000 (upper 95 % {fmt(C['HC1']['upper95_per_1000'])}) | — | {C['HC1']['standing']} |")
    for k in ("first_improvement", "final_tour"):
        c = C[k]
        lines.append(f"| coop secondary {k}, PR vs RR | {c['pairs']} | {c['wins']} / {c['losses']} / {c['ties']} | {c['p_holm']:.4g} | {c['verdict']} |")
    lines += ["", "## Described, by arm and half-width", "",
              "| Arm, width | Runs | Median gap % | No tour | Reached optimum | KM median ops to optimum | Median primal integral |", "|---|---|---|---|---|---|---|"]
    for k, d in A["described"].items():
        lines.append(f"| {k} | {d['runs']} | {fmt(d['median_gap_percent'], 3)} | {d['no_tour']} | {d['reached_optimum']} | {fmt(d['km_median_ops_to_optimum'])} | {fmt(d['median_primal_integral'], 3)} |")
    return "\n".join(lines) + "\n"


def main(runs, exact, out):
    recs = load_runs(runs)
    ex = json.loads(Path(exact).read_text(encoding="utf8"))
    res = analyse(recs, ex)
    Path(out + ".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf8")
    Path(out + ".md").write_text(report(res), encoding="utf8")
    print(report(res))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--exact", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    main(a.runs, a.exact, a.out)
