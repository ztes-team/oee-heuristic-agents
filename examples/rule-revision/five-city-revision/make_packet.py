"""Prepare the common proposer packet from the previously archived five-city records."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def main():
    src = ROOT.parent / "five-city-llm-run" / "inputs"
    first = json.loads((src / "packet-without-hint.json").read_bytes())
    checks = json.loads((src / "evaluator-only.json").read_bytes())
    native = json.loads((src / "native-summary.json").read_bytes())
    old = native["without-hint"]["proposal"]["body"]
    assert old == {"op": "if_gt", "lhs": "incoming", "rhs": "outgoing", "then": "RIGHT", "else": "LEFT"}
    additions = checks["post_activation"]
    assert [(x["id"], x["before"]["tour"]) for x in additions] == [("U1", "EBCAD"), ("U2", "CADBE")]
    first["events"].extend(additions)
    first["cutoff"] = "after the four original development observations and the two newly disclosed use observations"
    first["parent"] = {"id": "P1", "body": {"op": "test", "tests": [old["lhs"] + ">" + old["rhs"]]}}
    first["current_state"] = first["events"][-1]["before"]
    charter = first["charter"]
    charter["grammar"] = {
        "field_order": charter["grammar"]["field_order"],
        "atomic_test": "Exact string X>Y (different named fields), or X>0 (any named field). No spaces. Only strict greater-than.",
        "constant": {"op":"constant", "move":"LEFT|RIGHT"},
        "one_test": {"op":"test", "tests":["one atomic test"]},
        "two_tests": {"op":"all|any", "tests":["one atomic test","a different atomic test"]},
        "meaning": "A true guard selects RIGHT, otherwise LEFT. all requires both tests; any requires at least one. The order of two tests does not change their meaning."
    }
    charter["tie_order"] = ("For equal development gain choose the first body in this order: constants LEFT then RIGHT, "
                           "single tests, two-test all, two-test any. List atoms by left field in field_order; within each, "
                           "list other fields in field_order, then 0. Enumerate unordered pairs by increasing atom indices.")
    charter["proposal"] = ("Return exactly one object with keys body and cited_events, an array of distinct visible event IDs. "
                          "Use only this packet. Scope, actions, acceptance and promotion are fixed; external tools are unavailable.")
    assert first["hint"] is None
    target = ROOT / "packet.json"
    content = (json.dumps(first, ensure_ascii=False, indent=2) + "\n").encode()
    if target.exists() and target.read_bytes() != content:
        raise ValueError("Existing packet differs")
    target.write_bytes(content)


if __name__ == "__main__":
    main()
