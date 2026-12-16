"""Small live comparisons, replay, and negative controls. No private log is required."""
import gzip
import json
from pathlib import Path
import runpy
import sys

import pytest

LAB = Path(__file__).resolve().parents[1] / "examples" / "tsp-replay"
sys.path.insert(0, str(LAB))
from bridge import canonical, compare, execute, verify
from capture import anomaly, coop, generate, inputs, rng, units
from check_records import coverage, verify_one
from study import ARMS, COOP, SMALL, compare_case, name


@pytest.mark.parametrize("arm", [*ARMS, "RR", "PR"])
def test_native_observer_and_full_replay(arm, tmp_path):
    job = inputs(arm, 1, 40 if arm in ("RR", "PR") else 216)
    source = tmp_path / "native.gz"
    observed = generate(job, source)
    model = units.Model(**job["model"])
    if arm in ("RR", "PR"):
        plain = coop.CoopRun(model, arm, 1, job["budget"], job["start"])
    else:
        plain = anomaly.Run(model, anomaly.ARMS[arm], 1, job["budget"])
    assert plain.run() == observed["summary"]
    events = execute(job)
    assert compare(events, source) == observed["native_sha256"]
    assert not verify(events)
    assert not verify(events, judgments_only=True)


def test_c2_integer_keys_match_native():
    draw = runpy.run_path(str(LAB / "common.py"))["draw"]
    for stream in ("construct", "restart", "sample", "agent"):
        for key in [(0,stream,0,0,0), (905,stream,2,13194,1), (99999999,stream,1,100000,19999)]:
            assert draw(*key) == rng.draw(*key)


@pytest.mark.parametrize("field", ["draw", "choice", "mask", "publication", "ops"])
def test_reject_changed_decision_with_correct_predecessor(field):
    # The last event has no successor whose broken hash link could cause rejection.
    events = json.loads(canonical(list(execute(inputs("RR", 1, 1)))))
    row = events[-1]["payload"]
    if field == "publication":
        row["worlds"][1][0][0][1] += 1
    elif field == "ops":
        row["ops"]["contributions"] += 1
    else:
        row[field] += 1
    for judgment in (False, True):
        assert [n for n, message in verify(events, judgments_only=judgment)] == [3]


def test_partial_judgment_budget_and_native_length(tmp_path):
    job = inputs("Z3", 1, 7, 250)
    events = execute(job)
    row = events[-1]["payload"]
    assert row["ops"] == 7 and row["end"] == "failed"
    assert row["draw"] is None and row["choice"] is None
    with gzip.open(tmp_path / "rows.gz", "wb") as f:
        pass
    with pytest.raises(ValueError, match="ended before decision"):
        compare(events, tmp_path / "rows.gz")
    with gzip.open(tmp_path / "rows.gz", "wb") as f:
        f.write((canonical(row) + b"\n") * 2)
    with pytest.raises(ValueError, match="stopped after 1"):
        compare(events, tmp_path / "rows.gz")


def test_bounded_inputs_and_case_coverage():
    for bad in [("Z3",1,20001), ("RR",1,0), ("P3",0,2), ("PR",1,6,250)]:
        with pytest.raises(ValueError):
            inputs(*bad)
    manifest = json.loads((LAB / "verified.json").read_bytes())
    index = coverage(manifest)
    assert sum(index[name(c)]["decisions"] for c in SMALL) == 128731
    assert sum(index[name(c)]["decisions"] for c in COOP[:-1]) == 58148
    manifest["records"][-1] = manifest["records"][0]
    with pytest.raises(ValueError, match="duplicated"):
        coverage(manifest)


def test_p3_regeneration_and_archive_digest(tmp_path):
    case = COOP[-1]
    manifest = json.loads((LAB / "verified.json").read_bytes())
    expected = coverage(manifest)[name(case)]
    compare_case((case, tmp_path))
    assert verify_one((case, tmp_path, expected)) == ("P3-0-1", 1)
    with pytest.raises(ValueError, match="inconsistent metadata"):
        verify_one((case, tmp_path, dict(expected, record_sha256="0"*64)))
    with gzip.open(tmp_path / (name(case) + ".jsonl.gz"), "ab") as f:
        f.write(b"{}\n")
    with pytest.raises(ValueError, match="archive digest"):
        verify_one((case, tmp_path, expected))


@pytest.mark.parametrize("key", ["P3-0-1", "w250-Z5-1-20000", "w750-Z1-W-2-20000"])
def test_committed_records_match_the_manifest_and_replay(key):
    """Three of the 59 committed records; check_records.py replays all of them."""
    case, = [c for c in COOP + SMALL if name(c) == key]
    expected = coverage(json.loads((LAB / "verified.json").read_bytes()))[key]
    assert verify_one((case, LAB / "records", expected))[0] == key


def test_the_decision_of_docs_one_decision(capsys):
    """docs/one-decision.md quotes this output: the four worlds of opening 1,851 (Table 10)."""
    runpy.run_path(str(LAB / "show_decision.py"), run_name="show")["main"]("RR-1-2000", 1851)
    out = capsys.readouterr().out
    for line in ("neither report        3645      3577   [18, 27]   27",
                 "only 18               3645      3743   [18, 27]   27",
                 "only 25               3691      3623   [18, 27]   27",
                 "both reports          3691      3789   [18]       18",
                 "recorded choice 18; joint change: True",
                 "replay of the record through this event: OK"):
        assert line in out


@pytest.mark.parametrize("key, opening, expected", [
    ("RR-1-2000", 711, 1),     # both reports published at opening 709
    ("PR-1-2000", 345, 3),     # three reporting cities, two publication times
])
def test_show_decision_masks_each_publication(key, opening, expected, capsys):
    show = runpy.run_path(str(LAB / "show_decision.py"), run_name="show")
    show["main"](key, opening)
    out = capsys.readouterr().out
    assert out.count("neither report") == expected
    assert "replay of the record through this event: OK" in out
    if opening == 711:
        assert "fresh reports (city, opening): [[18, 709], [19, 709]]" in out
        assert next(line for line in out.splitlines() if line.startswith("neither report")).split()[2:5] == [
            "1303", "1349", "1385"]
    else:
        for pair in ("[24, 345] and [28, 344]", "[24, 345] and [30, 344]", "[28, 344] and [30, 344]"):
            assert pair in out


def test_display_reproduces_every_eligible_opening_in_the_four_prefixes():
    """Check masks, eligibility, choices and the per-opening joint indicator."""
    compare_pairs = runpy.run_path(str(LAB / "show_decision.py"), run_name="show")["comparison"]
    openings = eligible = pairs = multiple = joint = 0
    for case in COOP:
        if case[0] == "P3":
            continue
        d = inputs(*case)["model"]["D"]
        low = [min(d[i][j] for i in range(len(d)) if i != j) for j in range(len(d))]
        by_mask = {}
        with gzip.open(LAB / "records" / (name(case) + ".jsonl.gz"), "rb") as source:
            for i, line in enumerate(source):
                if i < 3:  # genesis and the two specifications
                    continue
                row = json.loads(line)["payload"]
                published = by_mask.setdefault(row["mask"], {})
                for city, entries in row["reports"]:
                    for c, value in entries:
                        published[c, city] = value, row["n"]
                comparisons = compare_pairs(row, published, d, low)
                openings += 1
                eligible += bool(comparisons)
                pairs += len(comparisons)
                multiple += len(comparisons) > 1
                joint += row["joint"]
    assert (openings, eligible, pairs, multiple, joint) == (58148, 6171, 6234, 18, 11)
