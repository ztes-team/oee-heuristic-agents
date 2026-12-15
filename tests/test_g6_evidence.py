"""The audited engine preserves the run and retains only the actual G6 sources."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol import tsp_engine, tsp_evidence, tsp_units  # noqa: E402


def example(cls=tsp_evidence.AuditedRun):
    # Both tours cost 9. Waiting for city 2 makes 0-2-1-3 arrive later than 0-1-2-3.
    distances = [[int(i != j) for j in range(5)] for i in range(5)]
    distances[3][4] = 5
    model = tsp_units.Model(distances, [0, 0, 5, 0, 0], [100] * 5, [[1, 3], [2, 3], [3, 4]])
    return cls(model, tsp_engine.ARMS["Z2"], seed=3, budget=1000, opt_walk=[0, 2, 1, 3, 4])


def test_recording_g6_preserves_all_native_results():
    saved = example().run()
    assert saved["result"] == example(tsp_engine.Run).run()
    assert len(saved["result"]["counterexamples"]) == 20
    assert saved["g6"] and saved["g6"][0]["by"] == [0, 1, 2, 3]
    example().verify(json.loads(json.dumps(saved)))


@pytest.mark.parametrize("change", ["later", "same", "wrong_position", "wrong_prefix", "missing", "model"])
def test_g6_rejects_an_unsubstantiated_source(change):
    saved = example().run()
    cut = saved["g6"][0]
    if change in ("later", "same"):
        cut["by_decision"] = cut["decision"] + int(change == "later")
        with pytest.raises(ValueError, match="precede"):
            example().verify(saved)
        return
    if change == "wrong_position":
        cut["by_decision"] = 1
    elif change == "wrong_prefix":
        cut["by"] = [0, 2, 1, 3]
    elif change == "missing":
        saved["g6"].pop()
    else:
        saved["model_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        example().verify(saved)
