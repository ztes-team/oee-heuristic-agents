"""Blind proposal comparison for the didactic fixture. Reads a saved receipt; makes no model call."""
import argparse
import json
from pathlib import Path

from reference import PARENT, ROOT, canonical_rules, choose, score_rule


def object_once(items):
    value = dict(items)
    if len(value) != len(items):
        raise ValueError("duplicate JSON key")
    return value


def judge(raw, packet, evaluator):
    evidence = packet["events"]
    valid_ids = {ev["id"] for ev in evidence}
    parent = packet["parent"]["body"]
    assert parent == PARENT
    try:
        receipt = json.loads(raw, object_pairs_hook=object_once)
        if not isinstance(receipt, dict) or set(receipt) != {"body", "cited_events"}:
            raise ValueError("expected exactly body and cited_events")
        body, cites = receipt["body"], receipt["cited_events"]
        if body not in canonical_rules():
            raise ValueError("body is outside the frozen grammar")
        if not isinstance(cites, list) or any(not isinstance(c, str) or c not in valid_ids for c in cites):
            raise ValueError("citations must refer to visible event IDs")
        if len(set(cites)) != len(cites):
            raise ValueError("duplicate evidence citation")
        valid, reason = True, None
    except (ValueError, RecursionError) as exc:
        valid, reason, body, cites = False, str(exc), None, []

    # A proposer never selects its scoring cases by citing a favourable subset.
    parent_train = score_rule(parent, evidence)
    parent_val = score_rule(parent, evaluator["validation"])
    train = score_rule(body, evidence) if valid else None
    val = score_rule(body, evaluator["validation"]) if valid else None
    active = bool(valid and train > parent_train and val > parent_val)
    deployed = body if active else parent
    results = []
    for ev in evaluator["post_activation"]:
        features = ev["before"]["features"]
        baseline, final = choose(parent, features), choose(deployed, features)
        prior = ev["trials"][baseline]
        checked = ev["trials"][final]
        results.append({"id": ev["id"], "parent_move": baseline, "active_move": final,
                        "changed": baseline != final, "parent_after": prior["after"],
                        "after": checked["after"], "parent_length": prior["after_length"],
                        "active_length": checked["after_length"],
                        "incremental_gain": prior["after_length"] - checked["after_length"]})
    hint = packet["hint"]
    agrees = None if hint is None or not valid else (
        body["op"] == "if_gt" and {body["lhs"], body["rhs"]} == set(hint["fields"]))
    return {"valid": valid, "invalid_reason": reason, "body": body, "cited_events": cites,
            "uses_suggested_pair": agrees, "development": {"candidate": train, "parent": parent_train},
            "validation": {"candidate": val, "parent": parent_val}, "activated": active,
            "active_body": deployed, "uses": results,
            "first_changed_example": next((r["id"] for r in results if r["changed"]), None)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path, help="the exact packet given to this proposer")
    parser.add_argument("receipt", type=Path, help="verbatim JSON answer from one slot")
    args = parser.parse_args()
    result = judge(args.receipt.read_bytes().decode("utf8", errors="replace"),
                   json.loads(args.packet.read_bytes()),
                   json.loads((ROOT / "evaluator-only.json").read_bytes()))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
