"""Offline transfer controls and synthetic checks of the induction language."""
from itertools import combinations
from pathlib import Path
import sys

from induction import apply_schema, learn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from checker import check_run
from solver import solve
from study import admit


def schema_structure(schema):
    """Accept only layout, signs and subset arities, with no instance data fields."""
    if type(schema) is not dict or set(schema) != {"layout", "channels"}:
        raise ValueError("Unexpected fields in portable schema")
    layout = schema["layout"]
    expected_lengths = {"one-partition": 1, "shared-partition": 2, "product": 2}
    channels = schema["channels"]
    if layout not in expected_lengths or type(channels) is not list or len(channels) != expected_lengths[layout]:
        raise ValueError("Invalid layout or number of channels")
    for channel in channels:
        if type(channel) is not dict or set(channel) != {"sign", "subset"}:
            raise ValueError("Unexpected fields in channel")
        sign, arity = channel["sign"], channel["subset"]
        if type(sign) is not int or sign not in (-1, 1):
            raise ValueError("Unsupported channel sign")
        if arity != "whole" and not (type(arity) is int and arity >= 1):
            raise ValueError("Expected a subset arity or the whole component")
    signs = [channel["sign"] for channel in channels]
    if signs != sorted(set(signs), reverse=True):
        raise ValueError("Duplicate or unsorted channel signs")
    return {"layout": layout, "channels": channels, "only_portable_fields": True}


def controls(learned, cnf, nvars):
    """Check target damage and a solver with no transferred schema, outside pricing."""
    description = schema_structure(learned)
    index = next(i for i, clause in enumerate(cnf) if len(clause) == 2 and max(clause) < 0)
    damaged = cnf[:index] + cnf[index + 1:]
    maps, info = apply_schema(damaged, nvars, learned)
    if maps or info["stop_reason"] != "schema_mismatch":
        raise ValueError("Incomplete binary component accepted by the transferred schema")

    withheld, no_rule = apply_schema(cnf, nvars, None)
    if withheld or no_rule["stop_reason"] != "schema_mismatch":
        raise ValueError("The executor produced a map without a schema")
    trace = solve(cnf, nvars, withheld)
    proof = check_run(cnf, nvars, withheld, trace["events"])
    if proof["status"] != "UNSAT" or proof["first_direct_use"] is not None or trace["orbit_clauses"] != 0:
        raise ValueError("The no-rule control did not produce the expected orbit-free refutation")
    return {
        "schema_structure": description,
        "damaged_formula": {"removed_input_clause_id": index + 1, "removed_clause": list(cnf[index]),
                            "emitted_maps": len(maps), "stop_reason": info["stop_reason"]},
        "withheld_schema": {"emitted_maps": len(withheld), "stop_reason": no_rule["stop_reason"],
                            "status": proof["status"], "events_checked": proof["events_checked"],
                            "empty_clause_id": proof["final_clause_id"], "orbit_clauses": trace["orbit_clauses"],
                            "first_direct": proof["first_direct_use"]},
    }


def _triples(count, width):
    return [list(triple) for i in range(count)
            for triple in combinations(range(i * width + 1, (i + 1) * width + 1), 3)]


def _transposed_grid(rows, cols):
    # Each negative clause is a whole row. Positive clauses are all pairs
    # within a column. Modular reversal is a bijection at every grid size.
    nvars = rows * cols
    grid = [[(2 - (i * cols + j)) % nvars + 1 for j in range(cols)] for i in range(rows)]
    positives = [list(pair) for col in zip(*grid) for pair in combinations(col, 2)]
    negatives = [[-v for v in row] for row in grid]
    return (negatives + positives)[::-1]


def grammar_sanity():
    """Independent engineering fixtures. Neither comes from the four study inputs."""
    cases = [
        ("positive_triples", _triples(2, 4), 8, _triples(3, 5), 15,
         {"layout": "one-partition", "channels": [{"sign": 1, "subset": 3}]}),
        ("reversed_polarities", _transposed_grid(3, 5), 15, _transposed_grid(4, 3), 12,
         {"layout": "product", "channels": [{"sign": 1, "subset": 2}, {"sign": -1, "subset": "whole"}]}),
    ]
    findings = {}
    for name, source, source_size, target, target_size, expected in cases:
        rule = learn(source, source_size)
        if rule != expected:
            raise ValueError("Unexpected learnt synthetic rule: " + name)
        schema_structure(rule)
        maps, _ = apply_schema(target, target_size, rule)
        accepted = admit(target, target_size, maps)
        if not maps or len({tuple(p) for p in maps}) != len(maps):
            raise ValueError("Synthetic transfer lacks distinct verified maps: " + name)
        findings[name] = {"schema": rule, "source_variables": source_size, "target_variables": target_size,
                          "distinct_maps_independently_checked": len(accepted)}
    opposite = {"layout": "product", "channels": [{"sign": 1, "subset": "whole"}, {"sign": -1, "subset": 2}]}
    maps, info = apply_schema(_transposed_grid(4, 3), 12, opposite)
    if maps or info["stop_reason"] != "schema_mismatch":
        raise ValueError("The wrong assignment of subset rules to signs was accepted")
    findings["reversed_polarities"]["wrong_sign_assignment_rejected"] = True
    return findings


if __name__ == "__main__":
    import json
    print(json.dumps(grammar_sanity(), indent=2))
