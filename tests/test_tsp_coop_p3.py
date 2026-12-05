"""The regression test of tsp-coop, §4: the decision at city 11 (P3), recomputed with this
repository's own units, checker, contributions and draws, against the reconstruction fixture."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from protocol import rng                                   # noqa: E402
from protocol import tsp_checker as chk                    # noqa: E402
from protocol import tsp_coop as coop                      # noqa: E402
from protocol import tsp_units as units                    # noqa: E402

FIX = json.loads((ROOT / "examples" / "tsp-coop" / "fixtures" / "p3_state.json").read_text(encoding="utf-8-sig"))


def model750():
    D = json.loads((ROOT / "examples" / "vns-tw" / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    fam = json.loads((ROOT / "examples" / "tsp-zero" / "family.json").read_text(encoding="utf8"))
    inst = [x for x in fam["instances"] if x["half_width"] == 750][0]
    return units.Model(D, inst["A"], inst["B"], fam["PAIRS"])


def setup():
    m = model750()
    st = FIX["state"]
    prefix = st["prefix"]
    ok, length, t, _ = chk._walk(m.data(), prefix)
    assert ok and (length, t, prefix[-1]) == (st["length"], st["time"], st["last"]) == (3319, 3601, 11)
    tour = st["earlier_feasible_tours"][1]["walk"]
    ok, lt, tt, _ = chk._walk(m.data(), tour)
    U = lt + m.D[tour[-1]][0]
    assert ok and chk._respects_precedence(m.data(), tour) and U == 3786
    assert max(tt + m.D[tour[-1]][0], m.A[0]) <= m.B[0]
    memo = {}
    for walk in (tour, prefix):
        for k in range(2, len(walk) + 1):
            p = walk[:k]
            _, lp, tp, _ = chk._walk(m.data(), p)
            units.remember(memo, p, lp, tp)
    return m, prefix, length, t, (U, tour), memo


def open_candidates(m, prefix, length, t, inc, memo):
    opened, vetoes = [], {}
    for c in sorted(set(range(m.N)) - set(prefix)):
        certs = units.certificates(m, prefix, length, t, c, memo, inc, mode="all")
        assert chk.first_invalid(m.data(), certs) is None
        vetoes[c] = sorted({x["unit"] for x in certs})
        if not certs:
            opened.append(c)
    return opened, vetoes


def bound(m, prefix, length, c, reports):
    l2 = length + m.D[prefix[-1]][c]
    return l2 + sum(e for _, e in coop.terms(m, prefix, c, reports))


def choice(m, prefix, length, opened, reports, U, r):
    eligible = [c for c in opened if bound(m, prefix, length, c, reports) < U]
    return eligible, (eligible[rng.choose(r, [1] * len(eligible))] if eligible else None)


def test_the_state_and_the_open_candidates():
    m, prefix, length, t, inc, memo = setup()
    opened, vetoes = open_candidates(m, prefix, length, t, inc, memo)
    assert opened == [2, 18, 22, 27]
    for rec in FIX["opening"]:
        assert set(vetoes[rec["city"]]) == set(rec["baseline_vetoes"]), rec["city"]
        if rec["city"] in opened:
            assert bound(m, prefix, length, rec["city"], []) == rec["baseline_bound"]


def test_four_worlds_and_the_two_controls():
    m, prefix, length, t, (U, tour), memo = setup()
    opened, _ = open_candidates(m, prefix, length, t, (U, tour), memo)
    r10 = coop.as_keys(10, coop.report(m, prefix, opened, 10))
    r22 = coop.as_keys(22, coop.report(m, prefix, opened, 22))
    assert len(r10) == 4 and len(r22) == 3
    assert coop.contribution(m, prefix, 27, 10) == 132 and m.min_in[10] == 48
    assert coop.contribution(m, prefix, 27, 22) == 36 and m.min_in[22] == 17
    r = int(FIX["draw"]["primary"]["r_uint64_decimal"])
    assert r == 9 * rng.SPAN // 10
    hashed = rng.draw(*FIX["draw"]["sha256_compatibility"]["key"])
    assert hashed == int(FIX["draw"]["sha256_compatibility"]["r_uint64_decimal"]) == 0xe6670cb0b6b81f35
    worlds = [[], [r10], [r22], [r10, r22]]
    for word in (r, hashed):
        got = [choice(m, prefix, length, opened, w, U, word)[1] for w in worlds]
        assert got == [27, 27, 27, 18]
    assert [bound(m, prefix, length, 27, w) for w in worlds] == [3699, 3783, 3718, 3802]
    assert bound(m, prefix, length, 18, [r10, r22]) == 3783
    # the exclusion of 27 by both reports is a valid certificate of G7 for the independent checker
    l2, t2 = units.extend(m, length, t, prefix[-1], 27)
    cert = {"unit": "G7", "prefix": prefix, "ext": 27,
            "evidence": {"U": U, "U_tour": tour, "terms": coop.terms(m, prefix, 27, [r10, r22])}}
    assert chk.check(m.data(), cert) == (True, "")
    # control 1: only the two terms for candidate 27, not the whole reports
    only27 = [{k: v for k, v in r10.items() if k[0] == 27}, {k: v for k, v in r22.items() if k[0] == 27}]
    assert choice(m, prefix, length, opened, only27, U, r) == ([2, 18, 22], 22)
    # control 2: the earlier incumbent of 4,825 instead of the active 3,786
    assert [choice(m, prefix, length, opened, w, 4825, r)[1] for w in worlds] == [27, 27, 27, 27]
