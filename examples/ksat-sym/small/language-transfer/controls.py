"""Offline diagnostics and ablations; no discovery work here enters the online meter."""
from copy import deepcopy
from pathlib import Path
import sys

from ztes.model.language import SAFE, library


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from checker import check_run
from solver import solve


def rule_functions():
    code = "\n".join((HERE / f).read_text(encoding="utf-8")
                     for f in ("meta_rules.py", "schema_rules.py"))
    return library(code, SAFE)


def source_diagnostics(clauses, nvars, learned):
    funcs = rule_functions()
    recomputed, stats = funcs["search_language"](clauses, nvars)
    if learned != recomputed:
        raise ValueError("Source record and full candidate search disagree")
    base = funcs["meta_base"](clauses, nvars)
    blocks = funcs["interpret_language"](clauses, nvars, learned) or []
    aliases = [[] for _ in blocks]
    if base is not None:
        for expr in funcs["meta_programs"]():
            relation = funcs["meta_eval"](expr, base, nvars)
            extension = funcs["meta_equivalence"](relation)
            if extension is not None:
                aliases[blocks.index(extension)].append(expr)
    selected = [group[0] for group in aliases]
    if selected != (learned["definitions"] if learned else []) or sum(map(len, aliases)) != stats["equivalences"]:
        raise ValueError("Alias groups disagree with the selected vocabulary")
    return {**stats, "matches_recorded_language": True, "definitions": selected, "source_aliases": aliases}


def controls(clauses, nvars, language, schema):
    funcs = rule_functions()

    def instantiate(formula, vocab, rule):
        maps, metrics = funcs["instantiate_maps"](formula, nvars, vocab, rule)
        return {"emitted_maps": len(maps), "stop_reason": metrics["stop_reason"]}

    no_language = instantiate(clauses, None, schema)
    no_schema = instantiate(clauses, language, None)
    if no_language["emitted_maps"] or no_schema["emitted_maps"]:
        raise ValueError("A rule or vocabulary was used after it had been withheld")
    removed = []
    definitions = language["definitions"] if language else []
    for k, expr in enumerate(definitions):
        clipped = {"definitions": definitions[:k] + definitions[k+1:]}
        same_rule = deepcopy(schema)
        # Macro names are positional. Keep every surviving binding unchanged
        # and make references to the withheld name unbound (out of range).
        if same_rule is not None:
            for channel in same_rule["channels"]:
                index = channel["macro"]
                if index == k:
                    channel["macro"] = len(clipped["definitions"])
                elif index > k:
                    channel["macro"] = index - 1
        removed.append({"index": k, "definition": expr, **instantiate(clauses, clipped, same_rule)})
    position = next((i for i, c in enumerate(clauses) if len(c) == 2 and max(c) < 0), None)
    damaged = None
    if position is not None:
        formula = clauses[:position] + clauses[position+1:]
        damaged = {"removed_input_clause": position + 1, "literals": list(clauses[position]),
                   **instantiate(formula, language, schema)}
    trace = solve(clauses, nvars, [])
    checked = check_run(clauses, nvars, [], trace["events"])
    if checked["first_direct_use"] is not None or trace["orbit_clauses"]:
        raise ValueError("The no-map solver produced a symmetry image")
    return {"no_language": no_language, "no_schema": no_schema, "removed_macros": removed,
            "damaged_target": damaged, "no_orbit_solver": {"status": checked["status"],
            "events_checked": checked["events_checked"], "orbit_clauses": trace["orbit_clauses"],
            "first_direct_use": checked["first_direct_use"]}}


def synthetic_fixtures():
    funcs = rule_functions()
    fixtures = [
        ("long_walk", [[1, 2], [2, 3], [4, 5], [5, 6]], 6,
         [["walk", [1, 1, 1, 1]]], [[[1, 2, 3], [4, 5, 6]]]),
        ("mixed_union", [[-1, 2], [-2, 1], [-3, 4], [-4, 3]], 4,
         [["union", ["id"], ["walk", [1, -1]]]], [[[1, 2], [3, 4]]]),
        ("no_proper_partition", [[1, 2, 3, 4]], 4, [], None),
    ]
    evidence = {}
    for name, cnf, nvars, definitions, blocks in fixtures:
        lang, counts = funcs["search_language"](cnf, nvars)
        actual = funcs["interpret_language"](cnf, nvars, lang)
        if (lang["definitions"] if lang else []) != definitions or actual != blocks or counts["candidates"] != 40:
            raise ValueError("Unexpected engineering control: " + name)
        evidence[name] = {"clauses": cnf, "nvars": nvars, "language": lang, "blocks": actual, "search": counts}
    return evidence
