"""Replay the four archived first-use records with the installed ZTES.

Regenerating these records with ztes_witness.py requires the separate frozen environment.
"""
import gzip
import hashlib
import json
from pathlib import Path

import pytest

from ztes.substrate.replay import verify

RESULTS = Path(__file__).resolve().parents[1] / "examples/ksat-sym/small/results"


@pytest.mark.parametrize("case,step,count,kind", [
    ("h3-s1-R", 36, 56, "conflict"),
    ("h3-s2-R", 45, 65, "propagate"),
    ("h4-s1-R", 39, 59, "conflict"),
    ("h4-s2-R", 35, 55, "propagate"),
])
def test_archived_first_use(case, step, count, kind):
    stem = f"{case}-event{step}"
    report = json.loads((RESULTS / "ztes" / f"{stem}-verification.json").read_bytes())
    data = gzip.decompress((RESULTS / "ztes" / f"{stem}-record.json.gz").read_bytes())
    native = (RESULTS / f"{case}.json").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(native).hexdigest() == report["native_result_sha256"]
    assert json.loads(native)["input_sha256"] == report["cnf_sha256"]
    assert hashlib.sha256(data).hexdigest() == report["record_canonical_sha256"]
    record = json.loads(data)
    assert len(record) == report["record_events"] == count
    calls = [e["coord"]["abstraction"] for e in record if e["coord"]["kind"] == "exec"]
    assert calls.count("symmetry") == report["maps_admitted"] == 12
    assert calls.count("step") == report["native_steps_admitted"] == step
    assert calls[-1] == "use" and calls.count("use") == 1
    assert record[-1]["payload"] == report["use"]
    assert (report["native_run"], report["use"]["native_event_index"], report["use"]["kind"]) == (
        case, step - 1, kind)
    assert verify(record) == []
    assert verify(record, judgments_only=True) == []
