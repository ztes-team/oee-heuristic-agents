"""Tests of examples/tsp-anomaly/analysis.py: the statistics against known values, the measures of
one run, the decision rules on synthetic records whose answers are known, and a run on the pilot
records (C9)."""
import importlib.util
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("analysis", ROOT / "examples" / "tsp-anomaly" / "analysis.py")
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)


def test_statistics_known_values():
    assert an.sign_test(9, 1) == pytest.approx(0.021484375)
    assert an.sign_test(5, 5) == 1.0 and an.sign_test(0, 0) == 1.0
    lo, hi = an.wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-4) and hi == pytest.approx(0.7634, abs=1e-4)
    assert an.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    lo, hi, cov = an.median_ci(list(range(1, 21)))
    assert (lo, hi) == (6, 15) and cov == pytest.approx(0.9586, abs=1e-4)
    assert an.km_median([1, 2, 3, None]) == 2
    assert an.km_median([None, None, 5]) is None
    assert an.poisson_upper(0) == pytest.approx(3.689, abs=1e-3)
    assert an.poisson_upper(1) == pytest.approx(5.572, abs=1e-3)
    assert an.student_t_cdf(0, 10) == pytest.approx(0.5)
    assert an.student_t_cdf(2.228, 10) == pytest.approx(0.975, abs=1e-3)
    rho, p = an.spearman_negative([(i, -i) for i in range(10)])
    assert rho == pytest.approx(-1) and p == 0.0


def test_measures_of_one_run():
    res = {"curve": [[50, 200], [75, 100]], "best": 100, "budget": 100}
    assert an.primal_integral(res, 100, 100) == pytest.approx(0.625)
    assert an.targets(res, 100, 100) == {"first": 50, "gap10": 75, "gap5": 75, "optimum": 75}
    assert an.final_gap(res, 100) == 0 and an.ops_to_final(res) == 75
    assert an.final_gap({"best": None}, 100) == math.inf
    assert an.value_at(res, 60) == 200 and an.value_at(res, 10) is None
    assert an.lexi((0, 10), (0, 20)) == 1 and an.lexi((0.1, 5), (0, 50)) == -1 and an.lexi((0, 5), (0, 5)) == 0


def rec(arm, ws, w, s, best, last_ops, first=None, ys=(0, 0), a5_lost=False, invalid=0):
    curve = [[first or 1000, best + 500], [last_ops, best]] if best is not None else []
    return {"job": {"kind": "anomaly", "arm": arm, "window_seed": ws, "width": w, "seed": s, "budget": an.B},
            "instance_sha256": f"{ws}-{w}", "opt_walk_given": True,
            "result": {"best": best, "curve": curve, "budget": an.B, "checks": 10, "invalid": invalid,
                       "counterexamples": [{"unit": "A5"}] if a5_lost else [],
                       "exclusions": {"A5": 3 if arm == "Z5" else 0},
                       "diagnostics": {"ys_num": ys[0], "ys_den": ys[1]}}}


def synthetic():
    recs, exact = [], []
    widths = [100, 150, 200, 250, 300, 350, 400, 500, 750, None]
    for ws in range(101, 106):
        for w in widths:
            exact.append({"seed": ws, "half_width": w, "sha256": f"{ws}-{w}", "status": "Optimal", "length": 1000})
            for s in range(1, 11):
                # Z1: yield falls with width, zero without windows; first tour hardest at 250
                ys = (0, 100) if w is None else (int(90 - w / 10), 100)
                first = {250: 50000}.get(w, 10000)
                recs.append(rec("Z1", ws, w, s, 1100, 2000, first=first, ys=ys))
            if w in (250, 750):
                for s in range(1, 7):
                    opt_case = w == 250
                    recs.append(rec("Z2", ws, w, s, 1000 if opt_case else 1200, 5000))
                    recs.append(rec("Z3", ws, w, s, 1000 if opt_case else 1100, 4000))
                    recs.append(rec("Z4a", ws, w, s, 1000 if opt_case else 1100, 4000))   # ties Z3
                    recs.append(rec("Z4b", ws, w, s, 1000, 3000))                          # beats Z3
                    recs.append(rec("Z5", ws, w, s, None, 0, a5_lost=(ws == 101 and s == 1)))
    for s in range(1, 39):
        for arm, joint, best in (("RR", 3, 3500), ("PR", 3, 3400)):
            recs.append({"job": {"kind": "coop", "arm": arm, "seed": s, "budget": 50000},
                         "result": {"joint_changes": joint, "openings": 50000, "decisions_with_two_fresh": 3000,
                                    "first_improvement": 100, "best": best, "checks": 5, "invalid": 0}})
    return recs, exact


def test_decision_rules_on_synthetic_records():
    recs, exact = synthetic()
    out = an.analyse(recs, exact)
    A, C = out["anomaly"], out["coop"]
    assert A["H1"]["verdict"] == "supported"
    assert A["H2"]["pairs"] == 60 and A["H2"]["wins"] == 60 and A["H2"]["verdict"] == "supported"
    assert A["H3a"]["ties"] == 60 and A["H3a"]["verdict"] == "no reliable difference at this budget"
    # at 250 Z4b and Z3 both end at the optimum: the operations decide (Amendment 1, change 3)
    assert A["H3b"]["wins"] == 60 and A["H3b"]["verdict"] == "supported"
    assert A["H3b"]["per_width"]["250"]["median_gap_difference"] == 0
    assert A["H5"]["lost_optimum"] == 2 and A["H5"]["verdict"] == "supported"
    assert A["HW1"]["instances_with_windows"] == 45 and A["HW1"]["verdict"] == "supported"
    assert A["HW2"]["250_vs_100"]["wins"] == 50 and A["HW2"]["verdict"] == "supported"
    assert C["HC2"]["verdict"] == "supported" and C["HC1"]["joint_changes"] == 228
    assert C["final_tour"]["wins"] == 38 and C["final_tour"]["verdict"] == "supported"
    assert C["first_improvement"]["ties"] == 38
    assert "Confirmatory" in an.report(out)


def test_an_invalid_certificate_rejects_h1():
    recs, exact = synthetic()
    recs[0]["result"]["invalid"] = 1
    assert an.analyse(recs, exact)["anomaly"]["H1"]["verdict"] == "rejected"


def test_runs_on_the_pilot_records():
    path = ROOT / "results" / "pilot_runs.jsonl"
    if not path.exists():
        pytest.skip("pilot records not present")
    recs = an.load_runs(path)
    exact = json.loads((ROOT / "examples" / "tsp-anomaly" / "exact_pilot.json").read_text(encoding="utf8"))
    out = an.analyse(recs, exact)
    A = out["anomaly"]
    assert A["H1"]["runs"] == 54 and A["H1"]["invalid"] == 0
    assert A["described"]["Z4b|750"]["median_gap_percent"] == pytest.approx(5.6, abs=0.1)
    assert A["described"]["Z1|250"]["reached_optimum"] == 3
    assert A["described"]["Z0|250"]["no_tour"] == 3
    an.report(out)
