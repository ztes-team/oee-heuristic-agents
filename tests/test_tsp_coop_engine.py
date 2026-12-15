"""Tests of the engine of tsp-coop: both orders run with every certificate valid, every replayed
decision reproduces the actual one, runs are deterministic, and the four worlds of the engine give
the reconstruction P3 (27, 27, 27, 18) from its state."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from protocol import tsp_coop as coop                      # noqa: E402
from protocol import tsp_coop_engine as ce                  # noqa: E402
from protocol import tsp_units as units                    # noqa: E402
import test_tsp_coop_p3 as p3                               # noqa: E402

FAM = json.loads((ROOT / "examples" / "tsp-zero" / "family.json").read_text(encoding="utf8"))
START = [x for x in FAM["instances"] if x["half_width"] == 250][0]["reference"]["walk"]


def test_both_orders_run_with_valid_certificates_and_reproduce_every_replay():
    m = p3.model750()
    for order in ("RR", "PR"):
        res = ce.CoopRun(m, order, seed=1, budget=3000, start_tour=START).run()
        assert res["start"] == 4825
        assert res["invalid"] == 0, res["first_invalid"]
        assert res["reproduced"] == res["replays"]
        assert res["openings"] == 3000
        assert res["best"] <= 4825
        assert res["ops"]["contributions"] > 0


def test_runs_are_deterministic():
    m = p3.model750()
    a = ce.CoopRun(m, "PR", 4, 1500, START).run()
    b = ce.CoopRun(m, "PR", 4, 1500, START).run()
    assert a == b


def test_the_four_worlds_give_p3():
    m, prefix, length, t, (U, tour), memo = p3.setup()
    run = ce.CoopRun(m, "RR", 1, 10, start_tour=tour)
    run.memo = memo
    run.openings = 5
    run.last_close[1] = 4
    opened, _ = p3.open_candidates(m, prefix, length, t, (U, tour), memo)
    for j in (10, 22):
        for c, e in coop.report(m, prefix, opened, j).items():
            run.cache[run.key(prefix, c, j)] = [e, 5, 1]
    fresh = run.fresh_reports(prefix, opened, 1)
    first, second = (10, 5), (22, 5)
    assert fresh == {first, second}
    r = 9 * (1 << 64) // 10
    got = [run.world(prefix, length, opened, masked, r)[0]
           for masked in ((first, second), (second,), (first,), ())]
    assert got == [27, 27, 27, 18]


def test_mask_preserves_other_publications_from_the_same_city():
    m, prefix, length, t, incumbent, memo = p3.setup()
    run = ce.CoopRun(m, "RR", 1, 10, start_tour=incumbent[1])
    opened, _ = p3.open_candidates(m, prefix, length, t, incumbent, memo)
    for j in (10, 22):
        for c, e in coop.report(m, prefix, opened, j).items():
            # City 10 had already tightened candidate 27 before it reported on the others.
            publication = 3 if (j, c) == (10, 27) else 5
            run.cache[run.key(prefix, c, j)] = [e, publication, 1]
    first, second = (10, 5), (22, 5)
    r = 9 * (1 << 64) // 10
    run.last_close[1] = 4
    assert run.fresh_reports(prefix, opened, 1) == {first, second}
    worlds = [run.world(prefix, length, opened, masked, r)[0]
              for masked in ((first, second), (second,), (first,), ())]
    assert worlds == [27, 27, 22, 18]
    # A constructor with an earlier cut can see both publications from city 10 as fresh.
    # Masking its later publication must still preserve the earlier one.
    run.last_close[1] = 2
    assert run.fresh_reports(prefix, opened, 1) == {(10, 3), first, second}
    assert run.world(prefix, length, opened, (first,), r)[0] == 22
    assert run.world(prefix, length, opened, ((10, 3), first), r)[0] == 27


def test_pilot_rr_905_keeps_the_old_contribution_at_opening_291():
    m, _, _, _, (_, tour), _ = p3.setup()
    run = ce.CoopRun(m, "RR", 905, 291, start_tour=tour)
    for turn in range(290):
        run.step(turn % ce.K)
    k = 290 % ce.K
    prefix, length, t = run.state[k]
    before = run.judge_before_g7(prefix, length, t)
    assert run.last_close[k] == 288
    old = run.cache[run.key(prefix, 25, 10)]
    assert (old[1], old[0] - m.min_in[10]) == (140, 96)
    run.step(k)
    assert run.openings == 291
    assert run.state[k] is None
    r = ce.rng.draw(run.seed, "construct", k, run.decisions[k])
    first, second = (10, 291), (25, 291)
    worlds = [run.world(prefix, length, before, masked, r)[0]
              for masked in ((first, second), (second,), (first,), ())]
    assert worlds == [2, None, None, None]
