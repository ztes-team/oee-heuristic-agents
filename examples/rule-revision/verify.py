"""Verify the saved four- and five-city study results offline, without changing the checkout."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run([sys.executable, "-B", str(script), *map(str, args)], cwd=script.parent,
                   check=True, stdout=subprocess.DEVNULL)


def compare(saved, recomputed):
    if saved.read_bytes() != recomputed.read_bytes():
        raise ValueError(f"Recomputed data differ from {saved.name}")


def main():
    run(ROOT / "verify_four_city.py")
    print("Four cities: verified frozen inputs and scores for all 20 responses.")
    with tempfile.TemporaryDirectory(prefix="oee-rule-check-") as temp:
        work = Path(temp)
        for folder, scorer, result in [
            ("five-city-llm-run", "score_runs.py", "scores.json"),
            ("five-city-revision", "evaluate.py", "results.json"),
        ]:
            study = ROOT / folder
            run(study / "verify_calls.py")
            output = work / result
            run(study / scorer, "--output", output)
            compare(study / result, output)
            print(f"{folder}: verified the saved calls and reproduced {result}.")

        # The archived gate checker expects the second revision in a sibling directory.
        previous = work / "five-city-revision"
        previous.mkdir()
        (work / "results.json").rename(previous / "results.json")
        counterfactual = work / "five-city-revision-tiebreak"
        counterfactual.mkdir()
        gate = ROOT / counterfactual.name
        shutil.copy2(gate / "replay_gate.py", counterfactual)
        run(counterfactual / "replay_gate.py")
        compare(gate / "gate-results.json", counterfactual / "gate-results.json")
        print("Retrospective criterion: reproduced the activation and all paired test outcomes.")

    prospective = ROOT / "five-city-prospective"
    run(prospective / "study.py", "freeze")
    run(prospective / "audit.py")
    print("Prospective criterion: verified the freeze, validation decisions and 30 paired test outcomes.")


if __name__ == "__main__":
    main()
