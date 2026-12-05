"""Tests of the reference GVNS (protocol/gvns.py): every tour it reports is feasible by the
independent checker, its moves keep the arrays and the tour consistent, it is deterministic, it
respects the budget, and on small instances it finds the optimum found by enumeration."""
import itertools
import json
import random
from pathlib import Path

from protocol import gvns as G
from protocol import tsp_units as units
from protocol.tsp_checker import _respects_precedence, _walk

ROOT = Path(__file__).resolve().parent.parent


def small(n, seed, width):
    rnd = random.Random(seed)
    pts = [(rnd.randint(0, 100), rnd.randint(0, 100)) for _ in range(n)]
    D = [[0 if i == j else int(((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2) ** 0.5) + rnd.randint(0, 9)
          for j in range(n)] for i in range(n)]
    ref = [0] + rnd.sample(range(1, n), n - 1)
    A, B, t = [0] * n, [10 ** 9] * n, 0
    for a, b in zip(ref, ref[1:]):
        t += D[a][b]
        A[b], B[b] = max(0, t - width), t + width
    pairs = [[ref[1], ref[-1]], [ref[2], ref[4]]]
    return units.Model(D, A, B, pairs)


def tour_ok(m, walk):
    data = m.data()
    ok, length, t, _ = _walk(data, list(walk))
    ok = ok and sorted(walk) == list(range(m.N)) and _respects_precedence(data, list(walk))
    back = max(t + m.D[walk[-1]][0], m.A[0])
    return ok and back <= m.B[0], length + m.D[walk[-1]][0]


def brute(m):
    best = None
    for perm in itertools.permutations(range(1, m.N)):
        ok, L = tour_ok(m, [0] + list(perm))
        if ok and (best is None or L < best):
            best = L
    return best


def test_finds_optimum_on_small_instances():
    for seed in range(6):
        m = small(8, seed, 60 + 20 * seed)
        opt = brute(m)
        r = G.GVNS(m, seed, 200000).run()
        assert r["feasible"]
        ok, L = tour_ok(m, r["best_walk"])
        assert ok and L == r["best"]
        assert r["best"] == opt, (seed, r["best"], opt)


def test_every_recorded_tour_is_feasible_and_curve_decreases():
    m = small(9, 11, 120)
    r = G.GVNS(m, 3, 100000).run()
    vals = [v for _, v in r["curve"]]
    assert vals == sorted(vals, reverse=True) and len(set(vals)) == len(vals)
    assert r["first_feasible"] is not None and r["curve"][0][0] == r["first_feasible"]
    assert tour_ok(m, r["best_walk"]) == (True, r["best"])


def test_moves_agree_with_full_evaluation():
    """Every neighborhood's best move: its delta equals the change of length computed from
    scratch, and the new tour is feasible."""
    m = small(10, 5, 150)
    g = G.GVNS(m, 1, 10 ** 9)
    x = g.phase1()
    for name in G.NEIGHBORHOODS:
        for _ in range(5):
            arrays = g.prepare(x)
            mv = g.best_move(name, *arrays)
            if mv is None:
                break
            delta, y = mv
            assert sorted(y) == sorted(x)
            assert g.full(y)[0] - g.full(x)[0] == delta < 0
            assert g.full(y)[1] == 0 and g.respects(y)
            x = y


def test_deterministic_and_budget():
    m = small(9, 2, 100)
    a = G.GVNS(m, 7, 50000).run()
    b = G.GVNS(m, 7, 50000).run()
    assert a == b
    assert a["ops"] == 50000


def test_on_the_pilot_instance_of_width_750():
    D = json.loads((ROOT / "examples" / "vns-tw" / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    fam = json.loads((ROOT / "examples" / "tsp-anomaly" / "family2.json").read_text(encoding="utf8"))
    inst = [x for x in fam["pilot"] if x["half_width"] == 750][0]
    m = units.Model(D, inst["A"], inst["B"], inst["PAIRS"])
    r = G.GVNS(m, 901, 300000).run()
    assert r["feasible"] and tour_ok(m, r["best_walk"]) == (True, r["best"])
    assert r["best"] >= 3221                      # the proven optimum of this instance
