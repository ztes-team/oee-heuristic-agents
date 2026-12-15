"""Offline evaluation of frozen second-generation rules with one attempted swap per start."""
import argparse
from collections import defaultdict
from hashlib import sha256
from itertools import combinations, permutations
import json
from pathlib import Path

from language import canonical, choose, rules, score, synthesize
from reference import DEADLINE, LEARNING, VALIDATION, USE, current_state, evaluated_state

ROOT = Path(__file__).resolve().parent
SPLIT_PREFIX = "ztes-five-city-r2-v1|"


def digest(tour):
    return sha256((SPLIT_PREFIX + tour).encode("ascii")).hexdigest()


def reads_slack(body):
    return any("slack" in atom.split(">") for atom in body.get("tests", []))


def object_once(pairs):
    ans = dict(pairs)
    if len(ans) != len(pairs):
        raise ValueError("duplicate JSON key")
    return ans


def llm_receipt(path, fields, visible_ids):
    raw = path.read_bytes()
    try:
        receipt = json.loads(raw.decode("utf-8"), object_pairs_hook=object_once)
        if not isinstance(receipt, dict) or set(receipt) != {"body", "cited_events"}:
            raise ValueError("expected exactly body and cited_events")
        body = canonical(receipt["body"], fields)
        if body is None:
            raise ValueError("out-of-grammar body")
        citations = receipt["cited_events"]
        if not isinstance(citations, list) or any(not isinstance(cid, str) or cid not in visible_ids
                                                  for cid in citations) or len(citations) != len(set(citations)):
            raise ValueError("citations must be distinct visible event IDs")
    except (UnicodeError, ValueError, TypeError, KeyError, RecursionError) as exc:
        return None, [], str(exc), sha256(raw).hexdigest()
    return body, citations, None, sha256(raw).hexdigest()


def collect_fixture(evidence):
    historical = {tour: event_id for event_id, tour in (*LEARNING, *VALIDATION, *USE)}
    assert len(historical) == 8
    expected = [evaluated_state(event_id, tour) for event_id, tour in (*LEARNING, *USE)]
    if evidence != expected:
        raise ValueError("Training observations differ from the signed-off six starts")
    shown = set()
    for event in evidence:
        shown.add(event["before"]["tour"])
        for trial in event["trials"].values():
            shown.update([trial["candidate"], trial["after"]])
    eligible_starts, outside, infeasible = set(), {}, []
    for permutation in permutations(sorted(DEADLINE)):
        tour = "".join(permutation)
        state = current_state(tour)
        if any(row["slack"] < 0 for row in state["city_rows"]):
            infeasible.append(tour)
        elif state["anchor"] in (tour[0], tour[-1]):
            outside[tour] = {"initial_length": state["length"], "retained_length": state["length"],
                             "anchor": state["anchor"], "attempts_per_policy": 0}
        else:
            eligible_starts.add(tour)
    assert len(eligible_starts) + len(outside) + len(infeasible) == 120
    assert historical.keys() <= eligible_starts
    remaining = sorted(eligible_starts - historical.keys(), key=digest)
    n = (len(remaining) + 3) // 4
    val, test = remaining[:n], remaining[n:]
    groups = {
        "development": [tour for _, tour in (*LEARNING, *USE)],
        "new_feedback": [tour for _, tour in USE],
        "archived_validation": [tour for _, tour in VALIDATION],
        "fresh_validation": val,
        "test": test,
        "all_remaining": remaining,
        "test_no_visible_tour_string": [tour for tour in test if tour not in shown],
    }
    assert len(set(groups["development"]) | set(groups["archived_validation"]) | set(remaining)) == len(eligible_starts)
    eligible = {tour: evaluated_state(historical.get(tour, tour), tour) for tour in sorted(eligible_starts)}
    return eligible, outside, infeasible, groups, shown


def match_outcomes(tours, eligible, child_actions, parent_actions):
    out = {"starts": len(tours), "attempts_per_policy": len(tours), "starting_length_sum": 0,
           "p1_length_sum": 0, "policy_length_sum": 0, "p1_gain": 0, "policy_gain": 0,
           "net_gain_over_p1": 0, "wins": 0, "ties": 0, "losses": 0, "changed_moves": 0,
           "changed_accepted_tours": 0, "win_tours": [], "loss_tours": []}
    for tour in tours:
        event = eligible[tour]
        base_move, move = parent_actions[tour], child_actions[tour]
        base, child = event["trials"][base_move], event["trials"][move]
        delta = base["after_length"] - child["after_length"]
        out["starting_length_sum"] += event["before"]["length"]
        out["p1_length_sum"] += base["after_length"]
        out["policy_length_sum"] += child["after_length"]
        out["p1_gain"] += base["gain"]
        out["policy_gain"] += child["gain"]
        out["net_gain_over_p1"] += delta
        out["changed_moves"] += move != base_move
        out["changed_accepted_tours"] += base["after"] != child["after"]
        if delta > 0:
            out["wins"] += 1
            out["win_tours"].append(tour)
        elif delta < 0:
            out["losses"] += 1
            out["loss_tours"].append(tour)
        else:
            out["ties"] += 1
    assert out["wins"] + out["ties"] + out["losses"] == len(tours)
    assert out["net_gain_over_p1"] == out["policy_gain"] - out["p1_gain"]
    return out


def slack_witnesses(tours, eligible, moves):
    """All realized pairs with identical edge measurements and a move that flips with slack."""
    by_pair = defaultdict(list)
    for tour in tours:
        features = eligible[tour]["before"]["features"]
        by_pair[features["incoming"], features["outgoing"]].append((tour, features["slack"], moves[tour]))
    witnesses = []
    for (incoming, outgoing), records in sorted(by_pair.items()):
        for a, b in combinations(sorted(records), 2):
            if a[1] != b[1] and a[2] != b[2]:
                witnesses.append({"incoming": incoming, "outgoing": outgoing,
                                  "tour_slack_move": [list(a), list(b)]})
    return witnesses


def development_controls(packet, fields):
    events = packet["events"]
    bodies = list(rules(fields))
    old_bodies = [body for body in bodies if body["op"] == "constant" or
                  (body["op"] == "test" and not body["tests"][0].endswith(">0"))]
    assert len(old_bodies) == 8

    def maxima(universe, evidence):
        totals = [score(body, evidence) for body in universe]
        highest = max(totals)
        return {"size": len(universe), "best_gain": highest, "bodies_at_max": [
            body for body, value in zip(universe, totals) if value == highest]}

    t_only = dict(packet, events=events[:4], current_state=events[3]["before"])
    first_four = maxima(bodies, events[:4])
    first_four["synthesis_winner"] = synthesize(t_only)["body"]
    first_four["effect"] = "Same expanded grammar, parent and tie rule, without U1 and U2."
    return {
        "expanded_T_only": first_four,
        "expanded_T_and_U": maxima(bodies, events),
        "expanded_without_slack_T_and_U": maxima([b for b in bodies if not reads_slack(b)], events),
        "original_grammar_T_and_U": maxima(old_bodies, events),
        "feedback_pair": [{"id": e["id"], "tour": e["before"]["tour"],
                           "features_before_decision": e["before"]["features"],
                           "checked_gains": {move: tr["gain"] for move, tr in e["trials"].items()}}
                          for e in events[-2:]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results.json")
    args = parser.parse_args()
    packet = json.loads((ROOT / "packet.json").read_bytes())
    native = json.loads((ROOT / "native-result.json").read_bytes())
    fields = packet["charter"]["grammar"]["field_order"]
    parent = canonical(packet["parent"]["body"], fields)
    if parent is None:
        raise ValueError("The immediate parent must be expressible in the revision grammar")
    ev = packet["events"]
    visible_ids = [row["id"] for row in ev]
    eligible, outside, infeasible, groups, shown = collect_fixture(ev)
    out = {
        "population": {"permutations": 120, "feasible": len(eligible) + len(outside),
                       "in_scope": len(eligible), "previous_starts": 8, "remaining": len(groups["all_remaining"]),
                       "outside_scope_feasible": len(outside), "infeasible": len(infeasible)},
        "scope": "Internal least-slack anchor on a feasible initial tour; otherwise no proposed swap in this charter.",
        "split": {"hash_input_prefix_ascii": SPLIT_PREFIX,
                  "fresh_validation": "First ceil(N/4) of remaining applicable starts sorted by SHA-256",
                  "groups": groups, "before_candidate_or_accepted_tour_strings_visible": sorted(shown)},
        "gate": "Valid rule and strictly greater summed checked decrease than immediate P1 separately on development and fresh validation. Otherwise deploy P1.",
        "test_scope": "The test excludes both current development and fresh validation. All remaining is descriptive and includes fresh validation. Archived W1/W2 are reported separately.",
        "units": "One swap selected per eligible state by each policy, no second choice. The evaluator reconstructs both moves for comparisons. Positive net gain is shorter than P1.",
        "eligible_tours": {}, "outside_scope_starts": outside, "infeasible_starts": infeasible,
        "development_controls": development_controls(packet, fields), "policies": {}, "sources": {},
    }
    for tour, row in eligible.items():
        out["eligible_tours"][tour] = {"id": row["id"], "features": row["before"]["features"],
                                        "initial_length": row["before"]["length"], "anchor": row["before"]["anchor"],
                                        "string_in_visible_evidence": tour in shown, "checked_trials": row["trials"]}
    actions_by_rule = {}
    registered = {}

    def register(body):
        key = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if key in registered:
            return registered[key]
        name = f"R{len(registered)}"
        registered[key] = name
        moves = {tour: choose(body, row["before"]["features"]) for tour, row in eligible.items()}
        parent_moves = actions_by_rule.setdefault("R0", moves)
        actions_by_rule[name] = moves
        paired = {phase: match_outcomes(tours, eligible, moves, parent_moves) for phase, tours in groups.items()}
        assert paired["development"]["policy_gain"] == score(body, ev)
        out["policies"][name] = {
            "body": body, "mentions_slack": reads_slack(body), "move_by_tour": moves, "paired": paired,
            "matched_edge_slack_witnesses": {phase: slack_witnesses(tours, eligible, moves)
                                            for phase, tours in groups.items()},
        }
        return name

    assert register(parent) == "R0"
    zbody = canonical(native["body"], fields)
    if zbody is None:
        raise ValueError("Invalid native rule")
    native_policy = register(zbody)
    receipts = [("ZTES", zbody, native["cited_events"], None, None)]
    for slot in range(1, 6):
        label = f"n{slot:02}"
        receipt = llm_receipt(ROOT / "runs" / label / "answer.txt", fields, visible_ids)
        receipts.append((label, *receipt))
    for label, body, cites, error, answer_sha in receipts:
        candidate = register(body) if body is not None else None
        candidate_out = out["policies"].get(candidate)
        active = bool(candidate_out and all(candidate_out["paired"][phase]["net_gain_over_p1"] > 0
                                             for phase in ("development", "fresh_validation")))
        deployed = candidate if active else "R0"
        out["sources"][label] = {
            "valid": candidate is not None, "invalid_reason": error, "claimed_events": cites,
            "all_visible_events_cited": set(cites) == set(visible_ids),
            "receipt_sha256": answer_sha, "candidate_policy": candidate, "activated": active,
            "deployed_policy": deployed, "same_candidate_as_ztes": body == zbody,
            "same_as_ztes_on_remaining_moves": (None if candidate is None else all(
                actions_by_rule[candidate][t] == actions_by_rule[native_policy][t]
                for t in groups["all_remaining"])),
        }
    args.output.write_text(json.dumps(out, indent=2, ensure_ascii=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"population": out["population"], "sources": out["sources"],
                      "distinct_policies": {k: {"body": v["body"], "results": {phase: s["net_gain_over_p1"] for phase, s in v["paired"].items()}}
                                            for k, v in out["policies"].items()}}, indent=2))


if __name__ == "__main__":
    main()
