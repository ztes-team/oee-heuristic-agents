"""Tests of library/general.py: each general unit against cases worked by hand, the rules of the
ZTES language, and the copies in the examples.

The expected values are written here, not computed by the library. Where a unit claims validity
for every input (the completion bound of G7, the arc exclusions of G3 and G4), a small instance is
enumerated exhaustively and the claim is checked against every tour.
"""
import itertools
import subprocess
import sys
from pathlib import Path

from ztes.model import language

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "library" / "general.py").read_text(encoding="utf8")
G = dict(language.library(SRC, language.SAFE))


def test_library_obeys_the_rules_of_ztes():
    assert language.library_problems(SRC, set(language.SAFE)) == []


# G1 ------------------------------------------------------------------------------------------------

def php(pigeons, holes):
    """PHP(pigeons, holes): variable p*holes + h + 1 says pigeon p is in hole h."""
    var = lambda p, h: p * holes + h + 1
    clauses = [[var(p, h) for h in range(holes)] for p in range(pigeons)]
    clauses += [[-var(p, h), -var(q, h)] for h in range(holes)
                for p in range(pigeons) for q in range(p + 1, pigeons)]
    return clauses, var


def test_g1_a_swap_of_pigeons_or_holes_is_a_symmetry():
    clauses, var = php(3, 2)
    pigeons = G["swap_perm"](6, [[var(0, h), var(1, h)] for h in range(2)])
    holes = G["swap_perm"](6, [[var(p, 0), var(p, 1)] for p in range(3)])
    assert G["maps_onto_itself"](clauses, pigeons)
    assert G["maps_onto_itself"](clauses, holes)


def test_g1_a_swap_of_two_single_variables_is_not():
    clauses, var = php(3, 2)
    assert not G["maps_onto_itself"](clauses, G["swap_perm"](6, [[var(0, 0), var(0, 1)]] + [[var(1, 0), var(2, 1)]]))
    assert not G["maps_onto_itself"](clauses, [1, 1, 3, 4, 5, 6])   # not a permutation


def test_g1_orbit_clause():
    assert G["image_of_clause"]([2, 1, 4, 3], [-1, 3]) == [-2, 4]


# G2 ------------------------------------------------------------------------------------------------

def test_g2_canonical_form():
    assert G["canonical"]([2, 0, 1, 3], False) == [0, 1, 3, 2]
    assert G["canonical"]([2, 0, 3, 1], True) == [0, 2, 1, 3]   # [0, 3, 1, 2] reversed is [0, 2, 1, 3]


# G3, G4, G5 on a small instance, checked against every tour ---------------------------------------

D4 = [[0, 3, 9, 4], [3, 0, 2, 8], [9, 2, 0, 5], [4, 8, 5, 0]]
A4 = [0, 0, 10, 2]
B4 = [100, 6, 14, 12]
PAIRS4 = [[3, 2]]


def schedule_ok(walk):
    t = 0
    for k in range(1, len(walk)):
        t = max(t + D4[walk[k - 1]][walk[k]], A4[walk[k]])
        if t > B4[walk[k]]:
            return False
    return all(walk.index(p) < walk.index(q) for p, q in PAIRS4)


def feasible_tours():
    return [[0] + list(r) for r in itertools.permutations([1, 2, 3]) if schedule_ok([0] + list(r))]


def test_g3_excluded_arcs_are_in_no_feasible_tour():
    excluded = [(i, j) for i in range(4) for j in range(4) if i != j and G["arc_infeasible"](A4, B4, D4, i, j)]
    assert (2, 1) in excluded                        # A[2] + D[2][1] = 12 > B[1] = 6
    for w in feasible_tours():
        arcs = {(w[k], w[k + 1]) for k in range(len(w) - 1)}
        assert not arcs & set(excluded)


def test_g4_precedence_and_its_closure():
    assert G["violates_precedence"]([[3, 2]], [0, 1], 2)
    assert not G["violates_precedence"]([[3, 2]], [0, 3], 2)
    must = G["precedence_closure"]([[1, 2], [2, 3]], 4)
    assert must[1][3] and not must[3][1]
    assert G["arc_against_precedence"](must, 3, 1)     # arc 3 -> 1 puts 3 before 1


def test_g5_a_late_prefix_has_no_feasible_extension():
    assert G["service_times"](A4, D4, [0, 1, 2]) == [0, 3, 10]
    assert G["late_prefix"](A4, B4, D4, [0, 2, 1])     # 9, then 11 > B[1] = 6
    assert not G["late_prefix"](A4, B4, D4, [0, 1, 2])
    for w in feasible_tours():
        assert not any(G["late_prefix"](A4, B4, D4, w[:k]) for k in range(2, len(w) + 1))


# G6, G7 -------------------------------------------------------------------------------------------

def test_g6_dominance_on_one_key():
    assert G["state_key"]([0, 2, 1]) == [0b111, 1]
    assert G["dominates"]([7, 1, 10, 5], [7, 1, 12, 5])
    assert not G["dominates"]([7, 1, 10, 6], [7, 1, 12, 5])
    assert not G["dominates"]([7, 2, 10, 5], [7, 1, 12, 5])


def test_g7_the_completion_bound_is_valid_for_every_completion():
    D = [[0, 7, 3, 9, 4], [6, 0, 5, 2, 8], [4, 9, 0, 6, 3], [7, 3, 8, 0, 5], [2, 6, 7, 4, 0]]
    for prefix in ([0], [0, 2], [0, 4, 1]):
        rest = [c for c in range(5) if c not in prefix]
        bound = G["completion_bound"](D, prefix, 5)
        for r in itertools.permutations(rest):
            path = [prefix[-1]] + list(r) + [0]
            length = sum(D[path[k]][path[k + 1]] for k in range(len(path) - 1))
            assert bound <= length
    assert G["cannot_beat"](30, 10, 40) and not G["cannot_beat"](29, 10, 40)


def test_g8_goal():
    assert G["goal_reached"](1001, 1000) and not G["goal_reached"](1002, 1000)


# G9, G10, G11 -------------------------------------------------------------------------------------

SQUARE = [[0, 0], [10, 0], [10, 10], [0, 10]]
DSQ = [[0, 10, 14, 10], [10, 0, 10, 14], [14, 10, 0, 10], [10, 14, 10, 0]]


def test_g9_crossing_diagonals_are_an_improvable_pair():
    assert G["segments_cross"](SQUARE, 0, 2, 1, 3)
    assert G["improvable_pair"](DSQ, 0, 1, 2, 3)        # edges {0,2} and {1,3}
    assert not G["segments_cross"](SQUARE, 0, 1, 2, 3)
    assert not G["improvable_pair"](DSQ, 0, 2, 1, 3)    # edges {0,1} and {2,3}: a side pair


def test_g10_rounding_and_residual():
    P = [[0, 0], [3, 4]]
    assert G["rounded_distance"](P, 0, 1, 1) == 5
    assert G["rounded_distance"](P, 0, 1, 2) == 3        # nint(2.5) = 3, as TSPLIB rounds
    assert G["residual"](DSQ, SQUARE, 1) == [0, 6]       # 14.14 rounds to 14
    assert G["residual_within"](DSQ, SQUARE, 1, 0)
    assert not G["residual_within"]([[0, 20], [20, 0]], [[0, 0], [3, 4]], 1, 1)


def test_g11_hull_order():
    P = SQUARE + [[5, 5], [5, 0]]
    assert G["hull_order"](P) == [0, 1, 2, 3]


# G12, G13, G15 -------------------------------------------------------------------------------------

def test_g12_resolution_and_generalization():
    assert G["resolve"]([1, 2], [-1, 3], 1) == [2, 3]
    assert G["resolve"]([1, 2], [-1, -2], 1) is None    # a tautology
    assert G["resolve"]([1, 2], [3], 1) is None
    assert G["anti_unify"]([[1, 2, 3], [1, 5, 3], [1, 2, 3]]) == [1, -1, 3]


def test_g13_support_and_lift():
    tours = [[0, 1, 2, 3], [0, 2, 1, 3], [0, 1, 3, 2]]
    assert G["support"](0, 1, tours) == 2
    assert G["support"](3, 0, tours) == 2                # the closing arc counts
    assert G["lift"](0, 1, tours[:1], tours) == [3, 2]


def test_g15_saturation():
    assert G["saturated"](1, 100, 3, 1, 50)
    assert not G["saturated"](3, 100, 3, 1, 50)
    assert not G["saturated"](1, 100, 0, 1, 50)


# the copies ----------------------------------------------------------------------------------------

def test_every_copy_equals_the_source():
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_general.py"), "--check"],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
