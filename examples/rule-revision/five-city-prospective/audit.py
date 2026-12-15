"""Independent arithmetic check; this module imports no experimental code."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CITIES = "0ABCDE"


def read(name):
    return json.loads((ROOT / name).read_bytes())


def inspect_tour(tour, matrix, deadlines):
    assert len(tour) == 5 and sorted(tour) == list("ABCDE")
    route = [CITIES.index(c) for c in ("0" + tour + "0")]
    costs = [matrix[a][b] for a, b in zip(route, route[1:])]
    slack = {city: deadlines[city] - sum(costs[:i + 1]) for i, city in enumerate(tour)}
    anchor = min(tour, key=lambda city: (slack[city], city))
    return sum(costs), slack, tour.index(anchor), costs


def independently_apply(tour, policy, instance):
    matrix, deadlines = instance["matrix"], instance["deadlines"]
    start, slack, index, costs = inspect_tour(tour, matrix, deadlines)
    assert min(slack.values()) >= 0 and 0 < index < len(tour) - 1
    go_right = costs[index] > costs[index + 1] and (policy == "P1" or slack[tour[index]] > 0)
    other = index + (1 if go_right else -1)
    swapped = list(tour)
    swapped[index], swapped[other] = swapped[other], swapped[index]
    candidate = "".join(swapped)
    end, margins, _, _ = inspect_tour(candidate, matrix, deadlines)
    late = [city for city in candidate if margins[city] < 0]
    improve = not late and end < start
    return {"move": "RIGHT" if go_right else "LEFT", "candidate": candidate,
            "late": late, "accepted": improve, "after": candidate if improve else tour,
            "length": end if improve else start, "gain": start - end if improve else 0,
            "initial": start}


def independent_scores(tours, instance):
    scores = {}
    details = {}
    for rule in ("P1", "P2"):
        outcomes = {t: independently_apply(t, rule, instance) for t in tours}
        scores[rule] = {
            "starts": len(outcomes),
            "gain": sum(v["gain"] for v in outcomes.values()),
            "deadline_attempts": sum(bool(v["late"]) for v in outcomes.values()),
            "accepted": sum(v["accepted"] for v in outcomes.values()),
            "initial_length": sum(v["initial"] for v in outcomes.values()),
            "final_length": sum(v["length"] for v in outcomes.values()),
        }
        assert scores[rule]["gain"] == scores[rule]["initial_length"] - scores[rule]["final_length"]
        details[rule] = outcomes
    return scores, details


def independent_decision(development, validation):
    gains = (validation["P1"]["gain"], validation["P2"]["gain"])
    misses = (validation["P1"]["deadline_attempts"], validation["P2"]["deadline_attempts"])
    dev_ok = development["P2"]["gain"] > development["P1"]["gain"]
    standard = "P2" if dev_ok and gains[1] > gains[0] else "P1"
    secondary = standard
    if dev_ok and gains[1] == gains[0] and misses[1] < misses[0]:
        secondary = "P2"
    return standard, secondary


def audit():
    instance = read("instance.json")
    split = read("split.json")
    blocks = [split[key] for key in ("development", "validation", "test")]
    assert [len(b) for b in blocks] == [6, 10, 30]
    assert len({tour for b in blocks for tour in b}) == 46
    development, d_details = independent_scores(blocks[0], instance)
    validation, v_details = independent_scores(blocks[1], instance)
    strict, tiebreak = independent_decision(development, validation)
    decision = read("decision.json")
    assert decision["gates"]["strict"] == strict and decision["gates"]["tiebreak"] == tiebreak
    assert decision["gates"]["development_passed"] == (development["P2"]["gain"] > development["P1"]["gain"])
    assert decision["gates"]["validation_gain_tie"] == (validation["P2"]["gain"] == validation["P1"]["gain"])
    for phase, expected in (("development", development), ("validation", validation)):
        for policy, values in expected.items():
            assert all(decision[phase][policy][k] == v for k, v in values.items())
    test, details = independent_scores(blocks[2], instance)
    for split_details in [d_details, v_details, details]:
        assert any(v["move"] != split_details["P2"][tour]["move"] for tour, v in split_details["P1"].items())
    published = read("test.json")
    for section, key, correct in [("active", "strict", strict), ("active", "tiebreak", tiebreak),
                                  ("policies", "P1", "P1"), ("policies", "P2", "P2")]:
        assert all(published[section][key][k] == v for k, v in test[correct].items())
    paired_results = {}
    for section, baseline, alternative in [("paired_active", strict, tiebreak), ("paired_candidates", "P1", "P2")]:
        changes = [details[baseline][tour]["length"] - details[alternative][tour]["length"] for tour in blocks[2]]
        paired = {"net_gain": sum(changes), "wins": sum(d > 0 for d in changes),
                  "ties": changes.count(0), "losses": sum(d < 0 for d in changes)}
        assert test[alternative]["gain"] - test[baseline]["gain"] == paired["net_gain"]
        assert all(published[section][k] == v for k, v in paired.items())
        paired_results[section] = paired
    return {"development": development, "validation": validation, "strict": strict,
            "tiebreak": tiebreak, "test_both_policies": test, **paired_results}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
