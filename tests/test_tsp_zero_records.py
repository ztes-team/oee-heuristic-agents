"""The tsp-zero deposit keeps supplied runs distinct from subsequent native reruns."""
from collections import Counter
import csv
import json
from pathlib import Path
import runpy
import shutil

import pytest

CHECK = runpy.run_path(str(Path(__file__).resolve().parents[1] / "examples/tsp-zero/check_records.py"))
DATA, RUNS, PAR = (CHECK[x] for x in ("DATA", "RUNS", "PAR"))


def test_deposit_and_export(tmp_path):
    merged, sources = CHECK["verify"]()
    out = tmp_path / "combined"
    CHECK["export"](out, merged, sources)
    with (out / "sources.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert Counter((r["set"], r["origin"]) for r in rows) == {
        ("instance", "supplied"): 180, ("family", "supplied"): 93, ("family", "rerun"): 307,
        ("parallel", "supplied"): 73, ("parallel", "rerun"): 7,
    }
    for name in (RUNS, PAR):
        parts = [(DATA / source / name).read_bytes() for source in ("supplied", "rerun")]
        assert (out / name).read_bytes() == b"".join(parts)
        # The order in which multiple workers finish is immaterial to a comparison.
        (out / name).write_bytes(b"".join(reversed(merged[name].splitlines(keepends=True))))
    CHECK["verify"](compare=out)
    with pytest.raises(FileExistsError):
        CHECK["export"](out, merged, sources)


def test_modified_deposit(tmp_path):
    copy = tmp_path / "data"
    shutil.copytree(DATA, copy)
    path = copy / "supplied" / RUNS
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="SHA-256"):
        CHECK["verify"](copy)


def test_reject_doubled_missing_and_misplaced_jobs():
    lines = (DATA / "supplied" / RUNS).read_bytes().splitlines()[:2]
    keys = {CHECK["key"](json.loads(line)) for line in lines}
    with pytest.raises(ValueError, match="duplicate"):
        CHECK["index"](lines + lines[:1], keys)
    with pytest.raises(ValueError, match="missing"):
        CHECK["index"](lines[:1], keys)
    with pytest.raises(ValueError, match="unexpected"):
        CHECK["index"](lines, set())


def test_reject_wrong_provenance_and_curve():
    supplied = (DATA / "supplied" / PAR).read_bytes().splitlines()
    r = next(r for r in map(json.loads, supplied) if r["variant"] == "A4")
    r["provenance"]["G6"]["joint"] += 1
    with pytest.raises(ValueError, match="G6"):
        CHECK["validate"](r, 3415)
    r["curve"][-1][1] += 1
    with pytest.raises(ValueError, match="last tour"):
        CHECK["validate"](r, 3415)
