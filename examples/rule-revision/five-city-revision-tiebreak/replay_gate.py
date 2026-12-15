"""Offline sensitivity analysis of the validation gate on the existing five-city record."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RECORD = ROOT.parent / "five-city-revision" / "results.json"
EXPECTED_RECORD = "3ac2401740e216b39c6cd5f799c8ccc9cf18b4c15bb2d0956404339542aed7e9"


def observe(record, group, policy):
    rows = {}
    actions = record["policies"][policy]["move_by_tour"]
    for tour in record["split"]["groups"][group]:
        before = record["eligible_tours"][tour]
        move = actions[tour]
        trial = before["checked_trials"][move]
        rows[tour] = {"move": move, **trial}
        assert trial["gain"] == before["initial_length"] - trial["after_length"]
        assert trial["feasible"] == (len(trial["violated_windows"]) == 0)
    return {
        "starts": len(rows),
        "summed_gain": sum(r["gain"] for r in rows.values()),
        "attempts_with_missed_deadlines": sum(bool(r["violated_windows"]) for r in rows.values()),
        "summed_final_length": sum(r["after_length"] for r in rows.values()),
        "accepted_swaps": sum(r["accepted"] for r in rows.values()),
        "tour_outcomes": rows,
    }


def validation_rank(metrics):
    return metrics["summed_gain"], -metrics["attempts_with_missed_deadlines"]


def main():
    raw = RECORD.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED_RECORD:
        raise ValueError("Source differs from the archived second revision")
    record = json.loads(raw)
    sources = record["sources"]
    parent, = {s["deployed_policy"] for s in sources.values()}
    child, = {s["candidate_policy"] for s in sources.values()}
    assert all(s["valid"] and not s["activated"] for s in sources.values())
    groups = record["split"]["groups"]
    assert len(set(groups["development"] + groups["fresh_validation"] + groups["test"])) == 6 + 10 + 30
    development = {p: observe(record, "development", p) for p in [parent, child]}
    validation = {p: observe(record, "fresh_validation", p) for p in [parent, child]}
    passed_development = development[child]["summed_gain"] > development[parent]["summed_gain"]
    strictly_shorter = validation[child]["summed_gain"] > validation[parent]["summed_gain"]
    strict_winner = child if passed_development and strictly_shorter else parent
    improved_rank = validation_rank(validation[child]) > validation_rank(validation[parent])
    new_winner = child if passed_development and improved_rank else parent
    assert all(s["deployed_policy"] == strict_winner for s in sources.values())

    # Both decisions are fixed before the test rows are read.
    old_test = observe(record, "test", strict_winner)
    new_test = observe(record, "test", new_winner)
    changed_actions = []
    differences = []
    for route, after in new_test["tour_outcomes"].items():
        before = old_test["tour_outcomes"][route]
        differences.append(before["after_length"] - after["after_length"])
        if before["move"] != after["move"]:
            changed_actions.append(route)

    report = {
        "status": "Post-hoc comparison on a known instance. Same recorded proposals, starts and one swap per start.",
        "input_sha256": EXPECTED_RECORD,
        "policy_names": {parent: "P1 (parent)", child: "P2 (candidate)"},
        "rules": {p: record["policies"][p]["body"] for p in [parent, child]},
        "sources_of_same_candidate": list(sources),
        "criterion": "Require strict development gain. Maximize validation gain; break ties by fewer attempted swaps "
                     "that miss one or more deadlines. On equality of both measures keep the parent.",
        "development": development, "validation": validation,
        "strict_gate_active": strict_winner, "tiebreak_gate_active": new_winner,
        "test_under_strict_gate": old_test, "test_under_tiebreak_gate": new_test,
        "paired_test": {"additional_gain": sum(differences), "wins": sum(d > 0 for d in differences),
                        "ties": differences.count(0), "losses": sum(d < 0 for d in differences),
                        "tours_with_changed_moves": changed_actions}
    }
    output = ROOT / "gate-results.json"
    output.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
    print(json.dumps({"strict": strict_winner, "tiebreak": new_winner, "test": report["paired_test"]}))


if __name__ == "__main__":
    main()
