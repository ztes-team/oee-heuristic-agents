"""The saved costs of the complete proofs of ksat-sym hold on any platform (verify_proofs.py).

measure.py --check, which recounts the executed instructions, needs the frozen interpreter; this
test checks the archives, the 24 proofs, the saved fields and the sums built on them.
"""
import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "examples" / "ksat-sym" / "small" / "complete-proof" / "verify_proofs.py"


def test_the_complete_proofs_and_their_saved_costs_hold(capsys):
    runpy.run_path(str(SCRIPT), run_name="__main__")
    assert "Verified 24 archived proofs" in capsys.readouterr().out


@pytest.mark.parametrize("change,problem", [
    ("duplicate", "pairs"),
    ("missing", "pairs"),
    ("group", "groups"),
    ("no_groups", "groups"),
    ("percent", "median_paired_percent_extra"),
    ("interpreter", "interpreter"),
])
def test_incomplete_or_changed_comparison_is_rejected(change, problem):
    data = json.loads(SCRIPT.with_name("results.json").read_bytes())
    pairs, groups = data["pairs"], data["groups"]
    if change == "duplicate":
        # Preserve both the list length and the medians of h3 -> h4.
        pairs[4], pairs[2] = pairs[1], pairs[5]
    elif change == "missing":
        pairs.pop()
    elif change == "group":
        groups[1] = groups[0]
    elif change == "no_groups":
        groups.clear()
    elif change == "interpreter":
        data["python"] = "unknown"
    else:
        groups[0]["median_paired_percent_extra"] += 5
    with pytest.raises(ValueError, match=problem):
        runpy.run_path(str(SCRIPT))["verify"](data)


def test_optimized_verifier_rejects_wrong_digest(tmp_path):
    data = json.loads(SCRIPT.with_name("results.json").read_bytes())
    data["pairs"][0]["given_both"]["proof_sha256"] = "0" * 64
    path = tmp_path / "wrong.json"
    path.write_text(json.dumps(data), encoding="utf8")
    program = ("import json, runpy, sys; from pathlib import Path; "
               "runpy.run_path(sys.argv[1])['verify'](json.loads(Path(sys.argv[2]).read_bytes()))")
    result = subprocess.run([sys.executable, "-O", "-c", program, str(SCRIPT), str(path)],
                            text=True, capture_output=True)
    assert result.returncode != 0 and "proof_sha256" in result.stderr
