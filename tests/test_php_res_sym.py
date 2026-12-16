"""Proposition 4.8(b) of the companion paper (Proposition 3(b) up to manuscript v10.79):
PHP(n+1, n) has a refutation in resolution with the global rule of symmetry with n(n+1)(n+2)/3
resolution steps and n(n+1)/2 symmetry steps, each a transposition of two pigeons.
examples/ksat-sym/php_res_sym.py writes the refutation and checks every step; this test runs it
for n = 1 to 10 and compares the counts with the formula.

The soundness of the rule needs the source clause to be derived from F alone. The second test shows
what goes wrong without it, on the formula of Amendment 1 of the design of ksat-sym.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("php_res_sym", ROOT / "examples" / "ksat-sym" / "php_res_sym.py")
prs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prs)


def test_refutation_checks_and_has_the_stated_size():
    for n in range(1, 11):
        steps = prs.refute(n)
        assert steps["resolution"] == n * (n + 1) * (n + 2) // 3
        assert steps["symmetry"] == n * (n + 1) // 2


def test_clause_count_matches_table_7():
    expected = {3: 22, 4: 45, 5: 81, 6: 133, 7: 204, 8: 297}
    for n, count in expected.items():
        assert len(prs.php(n)) == count


def models(clauses, names):
    out = []
    for bits in range(1 << len(names)):
        a = {v: bool(bits >> i & 1) for i, v in enumerate(names)}
        if all(any(a[v] == positive for v, positive in c) for c in clauses):
            out.append(a)
    return out


def test_orbit_clause_of_a_clause_learned_with_a_breaking_clause_is_unsound():
    """F = (x | y) & (-x | -y); s exchanges x and y; the breaking clause x keeps a model. From F and x
    the clause -y follows; its image -x does not follow from F with x, and with x it gives no model."""
    x, y = ("x", True), ("y", True)
    nx, ny = ("x", False), ("y", False)
    F = [{x, y}, {nx, ny}]
    swapped = [{(("y" if v == "x" else "x"), p) for v, p in c} for c in F]
    assert sorted(map(sorted, swapped)) == sorted(map(sorted, F))      # s maps F onto itself
    B = [{x}]
    assert models(F + B, ["x", "y"])                                    # breaking keeps a model
    learned = {ny}                                                      # follows from F and x
    assert all(not a["y"] for a in models(F + B, ["x", "y"]))
    orbit = {nx}                                                        # the image of -y under s
    assert models(F, ["x", "y"]) and not models(F + B + [orbit], ["x", "y"])   # a false UNSAT
    # the condition of the amendment: the premises of -y include the breaking clause x, and s does
    # not map {x} onto itself, so the orbit clause is refused
    premises = [{x}]
    image_of_premises = [{(("y" if v == "x" else "x"), p) for v, p in c} for c in premises]
    assert image_of_premises != premises
