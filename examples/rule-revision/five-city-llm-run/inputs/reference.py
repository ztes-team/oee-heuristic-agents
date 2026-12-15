"""Five-city worked design: exact fixture arithmetic and deterministic proposal synthesis."""

import itertools
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VERTICES = "0ABCDE"
ARC_BY_OFFSET = (0, 2, 8, 4, 9, 5)
DEADLINE = dict(zip("ABCDE", (25, 26, 29, 44, 46)))
FIELDS = ("slack", "incoming", "outgoing")
MOVES = ("LEFT", "RIGHT")
LEARNING = (("T1", "ABECD"), ("T2", "CBEAD"), ("T3", "ABDCE"), ("T4", "CAEBD"))
VALIDATION = (("W1", "ADBCE"), ("W2", "BADCE"))
USE = (("U1", "EBCAD"), ("U2", "CADBE"))
PARENT = {"op": "constant", "move": "LEFT"}
SCOPE = "feasible saved tour, internal least-slack anchor and five-city/window-1 charter"
HINT = {"kind": "suggested_unordered_feature_pair", "fields": ["incoming", "outgoing"]}


def arc(a, b):
    return ARC_BY_OFFSET[(VERTICES.index(b) - VERTICES.index(a)) % len(VERTICES)]


def current_state(tour):
    if sorted(tour) != sorted(DEADLINE):
        raise ValueError("expected each city once")
    route = "0" + tour + "0"
    clock = 0
    city_rows = []
    for pred, city, succ in zip(route, route[1:], route[2:]):
        incoming, outgoing = arc(pred, city), arc(city, succ)
        clock += incoming
        city_rows.append({"id": city, "pred": pred, "succ": succ, "arrival": clock,
                          "deadline": DEADLINE[city], "slack": DEADLINE[city] - clock,
                          "incoming": incoming, "outgoing": outgoing})
    anchor = min(city_rows, key=lambda row: (row["slack"], row["id"]))
    return {"tour": tour, "length": clock + arc(tour[-1], "0"), "anchor": anchor["id"],
            "features": {k: anchor[k] for k in FIELDS}, "city_rows": city_rows}


def evaluated_state(event_id, tour):
    before = current_state(tour)
    i = tour.index(before["anchor"])
    if not (0 < i < len(tour)-1 and all(r["slack"] >= 0 for r in before["city_rows"])):
        raise ValueError("outside declared scope")
    trials = {}
    for move, pos in zip(MOVES, (i-1, i+1)):
        path = list(tour)
        path[pos], path[i] = path[i], path[pos]
        candidate = current_state("".join(path))
        violated = [r["id"] for r in candidate["city_rows"] if r["slack"] < 0]
        good = not violated and candidate["length"] < before["length"]
        trials[move] = {
            "candidate": candidate["tour"], "candidate_length": candidate["length"],
            "feasible": not violated, "violated_windows": violated, "accepted": good,
            "after": candidate["tour"] if good else tour,
            "after_length": candidate["length"] if good else before["length"],
            "gain": before["length"] - candidate["length"] if good else 0,
        }
    return {"id": event_id, "before": before, "trials": trials}


def make_packet(hinted):
    # The evaluation table and cost-generating formula are never proposer inputs.
    evidence = [evaluated_state(eid, tour) for eid, tour in LEARNING]
    return {
        "cutoff": "after T4 and before the validation or use trials",
        "charter": {
            "scope": SCOPE,
            "anchor": "Least deadline minus arrival; break ties by city ID.",
            "features": {"slack": "deadline minus arrival at anchor",
                         "incoming": "cost of the traversed arc into anchor",
                         "outgoing": "cost of the traversed arc from anchor"},
            "moves": "Swap the anchor with its immediately preceding (LEFT) or following (RIGHT) city. One attempted swap per use.",
            "executor": "Keep only a feasible, strictly shorter tour, otherwise restore the input. Cost and times have the same integer unit. Depot 0, departure 0, zero service and waiting, no precedence.",
            "criterion": "Maximize summed checked decrease. Parent promotion also requires a strict gain over the parent on separately supplied validation cases.",
            "grammar": {"constant": {"op": "constant", "move": "LEFT|RIGHT"},
                        "guard": {"op": "if_gt", "lhs": "field", "rhs": "different field",
                                  "then": "RIGHT", "else": "LEFT"},
                        "field_order": list(FIELDS)},
            "tie_order": "Constant LEFT, constant RIGHT, then distinct field pairs lexicographically by positions in field_order. Earlier body wins a score tie.",
            "proposal": "Return one body and identifiers of the evidence used. Scope and warrant (empirical action preference) are fixed. Use only this packet. The proposer cannot modify moves, scores, feasibility or activation, and uses no external tools.",
        },
        "parent": {"id": "P0", "body": dict(PARENT)},
        "current_state": evidence[-1]["before"],
        "events": evidence,
        "hint": HINT if hinted else None,
    }


def canonical_rules():
    return ([{"op": "constant", "move": move} for move in MOVES]
            + [{"op": "if_gt", "lhs": x, "rhs": y, "then": "RIGHT", "else": "LEFT"}
               for x, y in itertools.permutations(FIELDS, 2)])


def rules(packet):
    universe = canonical_rules()
    if packet["hint"] is None:
        return universe
    if packet["hint"] != HINT:
        raise ValueError("unrecognized hint")
    preferred = set(HINT["fields"])
    return universe[:2] + sorted(universe[2:], key=lambda r: {r["lhs"], r["rhs"]} != preferred)


def choose(body, features):
    if body["op"] == "constant":
        return body["move"]
    return body["then"] if features[body["lhs"]] > features[body["rhs"]] else body["else"]


def score_rule(body, events):
    return sum(e["trials"][choose(body, e["before"]["features"])]["gain"] for e in events)


def synthesize(packet):
    universe = canonical_rules()
    candidate_scores = [{"body": rule, "total_gain": score_rule(rule, packet["events"])}
                        for rule in rules(packet)]
    best = min(candidate_scores, key=lambda c: (-c["total_gain"], universe.index(c["body"])))
    return {"body": best["body"], "cited_events": [e["id"] for e in packet["events"]],
            "candidate_scores": candidate_scores, "total_gain": best["total_gain"],
            "first_winner_position": candidate_scores.index(best) + 1}


def write_json(name, value):
    (ROOT / name).write_bytes((json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode())


def main():
    packets = [make_packet(h) for h in [False, True]]
    proposals = [synthesize(p) for p in packets]
    winner = proposals[0]["body"]
    assert winner == proposals[1]["body"] == {
        "op": "if_gt", "lhs": "incoming", "rhs": "outgoing", "then": "RIGHT", "else": "LEFT"}
    assert [x["first_winner_position"] for x in proposals] == [6, 3]
    assert [x["total_gain"] for x in proposals] == [36, 36]
    assert {k for k in packets[0] if packets[0][k] != packets[1][k]} == {"hint"}
    validation = [evaluated_state(e, s) for e, s in VALIDATION]
    uses = [evaluated_state(e, s) for e, s in USE]
    assert [score_rule(r, validation) for r in [PARENT, winner]] == [5, 10]
    results = []
    for e in uses:
        decisions = [choose(r, e["before"]["features"]) for r in [PARENT, winner]]
        results.append({"id": e["id"], "parent": decisions[0], "child": decisions[1],
                        "parent_result": e["trials"][decisions[0]],
                        "child_result": e["trials"][decisions[1]]})
    assert [[r["parent_result"]["after_length"],r["child_result"]["after_length"]]
            for r in results] == [[32,22],[27,32]]
    write_json("packet-without-hint.json", packets[0])
    write_json("packet-with-hint.json", packets[1])
    write_json("evaluator-only.json", {
        "worked_example_status": "Hand-selected input snapshots to illustrate induction, successful transfer and an adverse transfer. No inferential evaluation or sampled language-model output.",
        "vertices_in_cyclic_order": VERTICES, "cost_for_forward_offset_0_through_5": ARC_BY_OFFSET,
        "deadline": DEADLINE, "departure": 0, "service_time": 0, "earliest": 0,
        "validation": validation, "post_activation": uses,
    })
    write_json("reference-trace.json", {
        "status": "Locally calculated deterministic reference; no external LLM has been run.",
        "without_hint": proposals[0], "with_hint": proposals[1],
        "paired_validation_gain": {"P0": 5, "child": 10},
        "reference_activation": {"child": "P1", "parent": "P0", "scope": SCOPE,
                                 "warrant": "empirical", "evidence": ["W1", "W2"]},
        "post_activation": results,
    })


if __name__ == "__main__":
    main()
