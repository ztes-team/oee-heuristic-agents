"""Score ten archived response texts, strictly as returned, against the frozen five-city design."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
CONDITIONS = ("without-hint", "with-hint")


def load_json(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rule_name(body):
    if body is None:
        return "invalid"
    if body["op"] == "constant":
        return body["move"]
    return f'{body["lhs"]} > {body["rhs"]}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=HERE / "inputs")
    parser.add_argument("--runs", type=Path, default=HERE / "runs")
    parser.add_argument("--output", type=Path, default=HERE / "scores.json")
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.design.resolve()))
    from judge_proposal import judge
    from reference import PARENT, choose, evaluated_state, make_packet

    paths = {(condition, slot): args.runs / f"{condition}-{slot:02}" / "answer.txt"
             for condition in CONDITIONS for slot in range(1, 6)}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        parser.exit(1, "Incomplete run; missing receipts:\n" + "\n".join(missing) + "\n")
    frozen = load_json(HERE / "FREEZE.json")["sha256"]
    for name, expected in frozen.items():
        if name.startswith("inputs/"):
            data = (args.design / Path(name).name).read_bytes()
            if digest(data) != expected:
                raise ValueError(f"Frozen input differs: {name}")
    evaluator = load_json(args.design / "evaluator-only.json")
    native = load_json(args.design / "native-summary.json")
    results = {
        "scope": "Ten calls on one prepared five-city instance; tour comparisons use a single attempted swap per state.",
        "units": "Development and validation are summed decreases from each original tour. Use delta is final parent length minus deployed length. Positive favors the deployed rule.",
        "sources": {name: digest((args.design / name).read_bytes()) for name in (
            "native-summary.json", "reference.py", "judge_proposal.py", "evaluator-only.json")},
        "conditions": {},
    }

    for condition in CONDITIONS:
        packet_path = args.design / f"packet-{condition}.json"
        packet = load_json(packet_path)
        assert packet == make_packet(condition == "with-hint")
        groups = {"development": packet["events"], "validation": evaluator["validation"],
                  "post_activation": evaluator["post_activation"]}
        all_events = [event for events in groups.values() for event in events]
        assert all(evaluated_state(e["id"], e["before"]["tour"]) == e for e in all_events)
        baseline = native[condition]
        assert not baseline["full_replay_errors"]
        native_proposal = baseline["proposal"]
        ztes_receipt = {k: native_proposal[k] for k in ("body", "cited_events")}
        ztes = judge(json.dumps(ztes_receipt), packet, evaluator)
        assert ztes["activated"] and ztes["development"]["candidate"] == native_proposal["total_gain"]
        assert ztes["validation"]["candidate"] == baseline["validation"]["child"]
        assert [use["active_length"] for use in ztes["uses"]] == [
            use["active"]["after_length"] for use in baseline["uses"]]
        ztes_body = ztes["body"]
        records = []
        for slot in range(1, 6):
            path = paths[(condition, slot)]
            raw = path.read_bytes()
            lab = judge(raw.decode("utf-8", errors="replace"), packet, evaluator)
            record = {"slot": slot, "receipt": f"runs/{condition}-{slot:02}/answer.txt",
                      "receipt_sha256": digest(raw), **lab}
            record["same_body_as_ztes"] = lab["body"] == ztes_body
            record["all_visible_events_cited"] = set(lab["cited_events"]) == {e["id"] for e in packet["events"]}
            routes = []
            for phase, events in groups.items():
                for e in events:
                    state = e["before"]
                    actions = {"parent": choose(PARENT, state["features"]),
                               "ztes": choose(ztes_body, state["features"]),
                               "proposed": choose(lab["body"], state["features"]) if lab["valid"] else None}
                    if phase == "post_activation":
                        actions["deployed"] = choose(lab["active_body"], state["features"])
                    row = {"phase": phase, "id": e["id"], "start": state["tour"],
                           "initial_length": state["length"]}
                    for source, action in actions.items():
                        row[source] = ({"move": action, **e["trials"][action]} if action else None)
                    routes.append(row)
            record["same_proposed_actions_as_ztes_on_eight_states"] = lab["valid"] and all(
                row["proposed"]["move"] == row["ztes"]["move"] for row in routes)
            record["same_deployed_actions_as_ztes_on_use_states"] = all(
                row["deployed"]["move"] == row["ztes"]["move"] for row in routes if "deployed" in row)
            record["net_use_gain_over_parent"] = sum(u["incremental_gain"] for u in lab["uses"])
            record["net_use_gain_over_ztes"] = sum(row["ztes"]["after_length"] - row["deployed"]["after_length"]
                                                    for row in routes if "deployed" in row)
            record["routes"] = routes
            records.append(record)
        summary = {
            "n_calls": len(records),
            "counts": {key: sum(r[key] for r in records) for key in (
                "valid", "activated", "same_body_as_ztes", "same_proposed_actions_as_ztes_on_eight_states",
                "same_deployed_actions_as_ztes_on_use_states", "all_visible_events_cited")},
            "proposed_bodies": dict(Counter(rule_name(r["body"]) for r in records)),
            "net_use_gain_over_parent_by_slot": [r["net_use_gain_over_parent"] for r in records],
            "net_use_gain_over_ztes_by_slot": [r["net_use_gain_over_ztes"] for r in records],
        }
        results["conditions"][condition] = {
            "packet_sha256": digest(packet_path.read_bytes()), "ztes_trace_tip": baseline["final_event_sha256"],
            "ztes_bodies_scored": len(native_proposal["candidate_scores"]), "ztes": ztes,
            "summary": summary, "llm": records,
        }
    args.output.write_bytes((json.dumps(results, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(json.dumps({key: val["summary"] for key, val in results["conditions"].items()}, indent=2))


if __name__ == "__main__":
    main()
