"""Join sealed decision-side outputs with the separate retrospective evaluator."""
import csv
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
OLD_ORDERS = {"CBDA", "BACD", "CDBA", "DBAC"}


def compare(decision, outcome):
    assert decision["packet"] == outcome["packet"]
    signal, proof = decision["route_signal"], decision["certificate"]
    n, w = outcome["narrow"], outcome["wide"]
    assert signal["retained"] == n["retained"] and proof["retained_wide"] == w["retained"]
    assert proof["bound"] <= n["complete_length"]
    if proof["certified_narrow_lock"]:
        assert not n["compatible_optima"]
        assert w["complete_length"] <= proof["witness_length"] < proof["bound"]
    en, ew = Fraction(n["expected_length"]), Fraction(w["expected_length"])
    action = signal["action"]
    assert (action == "identical") == outcome["equal_sets"]
    winner = outcome["winner"]
    return {
        "matrix": outcome["matrix"], "start": outcome["start"], "retained_narrow": n["retained"],
        "narrow_length": en, "wide_length": ew,
        "winner": winner, "optimum_access": outcome["lock"], "same_sets": outcome["equal_sets"],
        "route_choice": action, "route_choice_correct_on_strict_win": (action == winner) if winner != "tie" else None,
        "bound": proof["bound"], "compatible_input_witness": proof["witness_order"],
        "witness_length": proof["witness_length"], "certified": proof["certified_narrow_lock"],
        "route_choice_length": ew if action == "wide" else en,
        "best_of_two_length": min(en, ew),
        "posthoc_widen_only_on_certificate_length": ew if proof["certified_narrow_lock"] else en,
    }


def confusion(rows, outcome_key, yes):
    result = dict.fromkeys(("TP", "FP", "FN", "TN"), 0)
    for row in rows:
        actual = row["optimum_access"] == "wide_rescues"
        flag = row[outcome_key] == yes
        result[{(True, True): "TP", (True, False): "FP", (False, True): "FN",
                (False, False): "TN"}[flag, actual]] += 1
    return result


def summarize(rows):
    strict = [r for r in rows if r["winner"] != "tie"]
    other = [r for r in strict if r["start"] not in OLD_ORDERS]
    various = [r for r in rows if not r["same_sets"]]
    mean_lengths = {k: mean(r[k] for r in rows) for k in (
        "narrow_length", "wide_length", "route_choice_length", "best_of_two_length",
        "posthoc_widen_only_on_certificate_length")}
    return {
        "feasible": len(rows), "previously_undiscussed_orders": sum(r["start"] not in OLD_ORDERS for r in rows),
        "expected_winners": Counter(r["winner"] for r in rows),
        "optimum_access": Counter(r["optimum_access"] for r in rows),
        "identical_actions": sum(r["same_sets"] for r in rows),
        "strict_route_choice_correct": [sum(r["route_choice_correct_on_strict_win"] for r in strict), len(strict)],
        "new_orders_strict_route_choice_correct": [sum(r["route_choice_correct_on_strict_win"] for r in other), len(other)],
        "unequal_sets_warning_vs_rescuable_lock": confusion(various, "route_choice", "wide"),
        "unequal_sets_certificate_vs_rescuable_lock": confusion(various, "certified", True),
        "certified_starts": [r["start"] for r in rows if r["certified"]],
        "mean_lengths": mean_lengths,
        "mean_regret_route_signal": mean_lengths["route_choice_length"] - mean_lengths["best_of_two_length"],
    }


def main():
    decisions = json.loads((ROOT / "decisions.json").read_bytes())
    outcomes = json.loads((ROOT / "all_starts.json").read_bytes())["starts"]
    key = lambda r: (r["matrix"], r["start"])
    by_key = {key(r): r for r in outcomes}
    assert len(by_key) == len(decisions) == len(outcomes) and set(by_key) == {key(r) for r in decisions}
    rows = [compare(d, by_key[key(d)]) for d in decisions]
    summary = {m: summarize([r for r in rows if r["matrix"] == m]) for m in ("base", "db8")}
    (ROOT / "comparison.json").write_bytes((json.dumps({"summary": summary, "rows": rows},
                                                       default=str, indent=2) + "\n").encode())
    with (ROOT / "comparison.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
