"""The saved costs of the complete proofs of ksat-sym hold on any platform (verify_proofs.py).

measure.py --check, which recounts the executed instructions, needs the frozen interpreter; this
test checks the archives, the 24 proofs, the saved fields and the sums built on them.
"""
import runpy
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "examples" / "ksat-sym" / "small" / "complete-proof" / "verify_proofs.py"


def test_the_complete_proofs_and_their_saved_costs_hold(capsys):
    runpy.run_path(str(SCRIPT), run_name="__main__")
    assert "Verified 24 archived proofs" in capsys.readouterr().out
