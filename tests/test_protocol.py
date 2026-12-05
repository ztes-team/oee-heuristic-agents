"""Tests of the shared protocol code: random streams (C2), the independent checker (C3) and the
test that must fail (C4), on small instances whose continuations are all enumerated."""
import itertools
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from protocol import rng                                   # noqa: E402
from protocol import tsp_checker as chk                    # noqa: E402
from protocol import tsp_units as units                    # noqa: E402


# --- C2 --------------------------------------------------------------------------------------------

def test_draw_is_deterministic_and_in_range():
    a = rng.draw(7, "construct", 2, 1234, 0)
    assert a == rng.draw(7, "construct", 2, 1234, 0)
    assert 0 <= a < rng.SPAN
    assert a != rng.draw(7, "construct", 2, 1235, 0)
    assert a != rng.draw(8, "construct", 2, 1234, 0)
    assert a != rng.draw(7, "sample", 2, 1234, 0)


def test_choose_is_the_inverse_of_the_cumulative_distribution():
    w = [1, 0, 3]
    assert rng.choose(0, w) == 0
    assert rng.choose(rng.SPAN // 4 - 1, w) == 0
    assert rng.choose(rng.SPAN // 4, w) == 2
    assert rng.choose(rng.SPAN - 1, w) == 2
    counts = [0, 0, 0]
    for d in range(4000):
        counts[rng.choose(rng.draw(1, "t", 0, d), w)] += 1
    assert counts[1] == 0 and 800 < counts[0] < 1200


def test_choose_rejects_bad_weights():
    with pytest.raises(ValueError):
        rng.choose(0, [0, 0])
    with pytest.raises(ValueError):
        rng.choose(0, [1.5, 1])


# --- small instances -------------------------------------------------------------------------------

def instance(seed, n=7, half=None):
    """A small TSP with windows around a reference tour and two precedence pairs consistent with
    it; distances need not satisfy the triangle inequality, so G3, G5 and G5d differ."""
    half = half if half is not None else (25 if seed % 2 else 70)
    r = random.Random(seed)
    D = [[0 if i == j else r.randint(5, 40) for j in range(n)] for i in range(n)]
    ref = [0] + r.sample(range(1, n), n - 1)
    t, A, B = 0, [0] * n, [0] * n
    for a, b in zip(ref, ref[1:]):
        t += D[a][b]
        A[b], B[b] = max(0, t - r.randint(0, half)), t + r.randint(0, half)
    A[0], B[0] = 0, t + D[ref[-1]][0] + half
    i, j = sorted(r.sample(range(1, n), 2), key=ref.index)
    k, m = sorted(r.sample(range(1, n), 2), key=ref.index)
    return units.Model(D, A, B, [[i, j], [k, m]])


def feasible_route(model, route):
    ok, _, _, _ = chk._walk(model.data(), route)
    return ok and chk._respects_precedence(model.data(), route)


def tour_length(model, tour):
    """Length of a feasible closed tour, or None."""
    if not feasible_route(model, tour):
        return None
    _, length, t, _ = chk._walk(model.data(), tour)
    if max(t + model.D[tour[-1]][0], model.A[0]) > model.B[0]:
        return None
    return length + model.D[tour[-1]][0]


def completions(model, route):
    rest = [c for c in range(model.N) if c not in route]
    for perm in itertools.permutations(rest):
        tour = route + list(perm)
        L = tour_length(model, tour)
        if L is not None:
            yield list(perm), L


def best_tour(model):
    best = None
    for perm in itertools.permutations(range(1, model.N)):
        tour = [0] + list(perm)
        L = tour_length(model, tour)
        if L is not None and (best is None or L < best[0]):
            best = (L, tour)
    return best


def explore(model, incumbent, faults=(), mode="all"):
    """Every certificate the units issue on every feasible prefix, depth first, with G6 fed by the
    prefixes recorded before."""
    memo, certs = {}, []

    def visit(prefix, length, t):
        units.remember(memo, prefix, length, t)
        for c in range(model.N):
            if c in prefix:
                continue
            certs.extend(units.certificates(model, prefix, length, t, c, memo, incumbent, mode,
                                            faults=faults))
            child = prefix + [c]
            if feasible_route(model, child):
                l2, t2 = units.extend(model, length, t, prefix[-1], c)
                visit(child, l2, t2)
    visit([0], 0, 0)
    return certs


def semantically_valid(model, cert):
    """Ground truth by enumeration of every completion of the excluded extension."""
    route = cert["prefix"] + [cert["ext"]]
    comps = list(completions(model, route))
    u = cert["unit"]
    if u in ("G3", "G4", "G5", "G5d"):
        return not comps
    if u == "G6":
        by = cert["evidence"]["by"]
        for perm, L in comps:
            Lb = tour_length(model, by + perm)
            if Lb is None or Lb > L:
                return False
        return True
    if u == "G7":
        return all(L >= cert["evidence"]["U"] for _, L in comps)
    return False


SEEDS = range(1, 9)


def test_valid_units_pass_the_checker_and_the_enumeration():
    seen = set()
    for s in SEEDS:
        model = instance(s)
        best = best_tour(model)
        assert best is not None
        certs = explore(model, best)
        assert chk.first_invalid(model.data(), certs) is None
        for cert in certs:
            assert semantically_valid(model, cert), cert
            seen.add(cert["unit"])
    assert seen == set(units.ORDER), seen


def test_the_checker_accepts_a_bound_equal_to_the_incumbent():
    found = False
    for s in SEEDS:
        model = instance(s)
        best = best_tour(model)
        for cert in explore(model, best):
            if cert["unit"] != "G7":
                continue
            pre, c = cert["prefix"], cert["ext"]
            _, length, _, _ = chk._walk(model.data(), pre)
            l2 = length + model.D[pre[-1]][c]
            if l2 + sum(e for _, e in cert["evidence"]["terms"]) == cert["evidence"]["U"]:
                assert chk.check(model.data(), cert) == (True, "")
                found = True
    assert found, "no instance gave L = U; widen SEEDS"


@pytest.mark.parametrize("fault, unit", [("g6_reversed", "G6"), ("g7_double", "G7"),
                                         ("g5d_inflated", "G5d")])
def test_the_checker_reports_the_first_invalid_certificate(fault, unit):
    caught, masked = False, False
    for s in SEEDS:
        model = instance(s)
        best = best_tour(model)
        certs = explore(model, best, faults=(fault,))
        bad = chk.first_invalid(model.data(), certs)
        if bad is None:
            continue
        caught = True
        assert bad["unit"] == unit
        assert bad["prefix"] and "reason" in bad and bad["premise"] is not None
        invalid = {(tuple(c["prefix"]), c["ext"]) for c in certs if not chk.check(model.data(), c)[0]}
        valid = {(tuple(c["prefix"]), c["ext"]) for c in certs if chk.check(model.data(), c)[0]}
        masked = masked or bool(invalid & valid)
        for c in certs:
            if not chk.check(model.data(), c)[0]:
                assert c["unit"] == unit
    assert caught, f"the fault {fault} produced no invalid certificate"
    assert masked, f"no invalid {unit} certificate shared its candidate with a valid reason"


def test_the_checker_is_written_apart():
    import ast
    tree = ast.parse((ROOT / "protocol" / "tsp_checker.py").read_text(encoding="utf8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("exec", "eval", "__import__"):
            raise AssertionError("the checker executes code it does not contain")
    assert not any("tsp_units" in m or "library" in m or "general" in m for m in imported), imported
