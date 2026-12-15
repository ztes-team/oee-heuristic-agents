"""The public summaries support an independent, limited check without main_runs.jsonl."""
import json
from pathlib import Path
import sys

import pytest

AUDIT = Path(__file__).resolve().parents[1] / "examples/tsp-anomaly/h1-audit"
sys.path.insert(0, str(AUDIT))
from check_summaries import check  # noqa: E402


def test_public_dominance_and_coverage():
    recount = json.loads((AUDIT / "H1-recount.json").read_bytes())
    audit = json.loads((AUDIT / "G6-witnesses.json").read_bytes())
    assert check(recount, audit) == (11, 8, 1533, 79)
    row = audit["groups"][0]["coverage"][0]
    row["counterexample_indices"][1] = row["counterexample_indices"][0]
    with pytest.raises(ValueError, match="duplicate reference"):
        check(recount, audit)
