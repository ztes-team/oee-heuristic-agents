"""Check the archived recount and the four examples without repeating 82 native runs."""
import gzip
import json
from itertools import islice
from math import comb, isclose
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
COOP = ROOT / "examples/tsp-coop"
sys.path.insert(0, str(ROOT))

from protocol import rng  # noqa: E402


def test_saved_ftv38_draws_and_choices():
    expected = {
        ("RR", 1, 458): [10, 10, 10, 10],
        ("RR", 1, 1851): [27, 27, 27, 18],
        ("RR", 28, 40954): [27, 27, 27, 18],
        ("RR", 905, 13194): [11, 11, 11, 11],
    }
    for line in (COOP / "fresh_mask_witnesses.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        key = row["order"], row["seed"], row["opening"]
        decision, constructor = divmod(row["opening"] - 1, 3)
        assert (row["constructor"], row["decision"]) == (constructor, decision + 1)
        draw = rng.draw(row["seed"], "construct", constructor, decision + 1)
        assert str(draw) == row["u64"]
        pair, = row["pairs"]
        for mode in ("old", "new"):
            assert len(pair[mode]) == 4
            for world in pair[mode]:
                eligible = [c for c in row["raw_candidates"] if world["bounds"][str(c)] < row["U"]]
                assert eligible == world["eligible"]
                choice = eligible[rng.uniform_index(draw, len(eligible))] if eligible else None
                assert choice == world["choice"]
        assert [w["choice"] for w in pair["new"]] == expected.pop(key)
    assert not expected


def test_corrected_recount_and_pilot_gate():
    output = subprocess.check_output([sys.executable, "-B", str(COOP / "summarize_recount.py")])
    summary = json.loads(output)
    assert summary == json.loads((COOP / "fresh_mask_summary.json").read_bytes())
    main, pilot = summary["main"], summary["pilot"]
    assert (main["runs"], main["decisions_with_two_fresh"], main["openings"]) == (76, 225808, 3800000)
    assert (main["legacy"]["count"], main["lost"], main["gained"]) == (234, 33, 1)
    assert main["corrected"]["count"] == main["legacy"]["count"] - main["lost"] + main["gained"] == 202
    assert pilot["corrected"]["median_per_run"] == 3 < pilot["gate_threshold"] == 5
    assert pilot["corrected"]["gate_met"] is False


def test_two_fresh_reports_and_choice_share_one_decision_event():
    path = ROOT / "examples/tsp-replay/records/RR-1-2000.jsonl.gz"
    with gzip.open(path, "rb") as source:
        event = json.loads(next(islice(source, 1853, None)))
    coord, row = event["coord"], event["payload"]
    assert (coord["n"], coord["abstraction"], row["n"]) == (1853, "decision", 1851)
    assert row["reports"] == [[18, [[27, 173]]], [25, [[18, 92], [27, 92]]]]
    assert row["fresh"] == [[18, 1851], [25, 1851]]
    assert row["draw"] == rng.draw(1, "construct", 2, 617, 0)
    assert row["choice"] == 18 and row["joint"] is True
    # Keys are the cities whose fresh reports were withheld.
    worlds = {tuple(item[0] for item in mask): (eligible, choice)
              for mask, eligible, choice in row["worlds"]}
    assert worlds == {(18, 25): ([18, 27], 27), (25,): ([18, 27], 27),
                      (18,): ([18, 27], 27), (): ([18], 18)}


def test_secondary_outcomes_use_openings_and_final_length():
    # Recover the endpoint from the recorded improvement curve, independently of
    # first_improvement. A run with no improvement receives its opening budget.
    pairs = {}
    misses = set()
    for line in (COOP / "fresh_mask_runs.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        if not 1 <= row["seed"] <= 38:
            continue
        key = row["order"], row["seed"]
        assert key not in pairs and row["openings"] == 50_000
        if len(row["curve"]) == 1:
            misses.add(key)
            assert row["first_improvement"] is None
            first = row["openings"]
        else:
            first = row["curve"][1][0]
            assert first == row["first_improvement"]
        pairs[key] = first, row["curve"][-1][1]
    assert len(pairs) == 76 and misses == {("RR", 7), ("RR", 25)}
    results = json.loads((COOP / "fresh_mask_summary.json").read_bytes())["main"]["secondary_PR_vs_RR"]
    p_values = []
    for i, (name, counts) in enumerate([("first_improvement", (24, 13, 1)),
                                        ("final_tour", (23, 14, 1))]):
        gaps = [pairs["PR", s][i] - pairs["RR", s][i] for s in range(1, 39)]
        wins = sum(d < 0 for d in gaps)
        losses = sum(d > 0 for d in gaps)
        assert (wins, losses, gaps.count(0)) == counts
        result = results[name]
        assert tuple(result[k] for k in ("wins", "losses", "ties")) == counts
        n = wins + losses
        p = 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n
        assert isclose(p, result["p_sign"])
        p_values.append((p, result["p_holm"]))
    (p1, adj1), (p2, adj2) = sorted(p_values)
    assert isclose(adj1, 2 * p1) and isclose(adj2, max(2 * p1, p2))
    assert round(adj1, 2) == round(adj2, 2) == 0.20
