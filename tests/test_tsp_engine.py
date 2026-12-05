"""Tests of the engine of tsp-anomaly: every arm runs with every certificate valid; the sampling
of C6 changes nothing in a run and every recomputed decision reproduces the actual one (C7); the
uncertified unit of Z5 can lose the optimum; empirical units only weight; runs are deterministic."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from protocol import tsp_engine as eng                      # noqa: E402
import test_protocol as tp                                  # noqa: E402

BUDGET = 20000


def strip(res):
    return {k: v for k, v in res.items() if k != "diagnostics"}


def test_every_arm_runs_with_every_certificate_valid():
    for s in (1, 2, 3, 4):
        model = tp.instance(s)
        best = tp.best_tour(model)
        for name, arm in eng.ARMS.items():
            res = eng.Run(model, arm, seed=7, budget=BUDGET, opt=best[0], opt_walk=best[1]).run()
            assert res["invalid"] == 0, (s, name, res["first_invalid"])
            certified = sum(v for k, v in res["exclusions"].items() if k != "A5")
            assert res["checks"] == certified
            assert res["ops"] <= BUDGET
            if res["best"] is not None:
                assert res["best"] >= best[0]
                assert tp.tour_length(model, res["best_walk"]) == res["best"]
            for ce in res["counterexamples"]:
                assert ce["valid"] or ce["unit"] == "A5"


def test_sampling_changes_nothing_and_reproduces_every_decision():
    for s in (1, 2):
        model = tp.instance(s)
        best = tp.best_tour(model)
        for name in ("Z1", "Z2", "Z4", "Z5"):
            a = eng.Run(model, eng.ARMS[name], 3, BUDGET, None, best[1], sample=True).run()
            b = eng.Run(model, eng.ARMS[name], 3, BUDGET, None, best[1], sample=False).run()
            assert strip(a) == strip(b)
            d = a["diagnostics"]
            assert d["sampled"] > 0 and d["reproduced"] == d["sampled"]


def test_runs_are_deterministic_and_depend_on_the_seed():
    model = tp.instance(2)
    a = eng.Run(model, eng.ARMS["Z4"], 11, BUDGET).run()
    b = eng.Run(model, eng.ARMS["Z4"], 11, BUDGET).run()
    c = eng.Run(model, eng.ARMS["Z4"], 12, BUDGET).run()
    assert a == b and a["curve"] != c["curve"] or a["attempts"] != c["attempts"]


def test_empirical_weights_are_positive_integers():
    model = tp.instance(3)
    run = eng.Run(model, eng.ARMS["Z4"], 5, BUDGET)
    run.run()
    w = run.weights(0, list(range(1, model.N)))
    assert all(isinstance(x, int) and x > 0 for x in w)


def test_the_uncertified_unit_can_lose_the_optimum():
    lost = False
    for s in range(1, 40):
        model = tp.instance(s)
        best = tp.best_tour(model)
        if best is None:
            continue
        res = eng.Run(model, eng.ARMS["Z5"], 1, BUDGET, best[0], best[1]).run()
        if any(ce["unit"] == "A5" for ce in res["counterexamples"]):
            assert res["targets"]["optimum"] is None
            lost = True
            break
    assert lost, "no small instance in which Z5 excludes an arc of the optimum"
