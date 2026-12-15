"""Check the archived recount and the four examples without repeating 82 native runs."""
import json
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
