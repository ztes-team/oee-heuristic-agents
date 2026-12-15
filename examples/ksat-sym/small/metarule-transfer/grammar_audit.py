"""Independent offline checks of production generalization and the raw extensional semantics."""
def expr_key(expr):
    return (expr[0], tuple(expr[1]), tuple(expr[2]))


def ext_key(relation):
    if relation is None:
        return None
    return tuple(tuple(sorted(set(row))) for row in relation)


def is_proper(relation):
    """Check nontrivial reflexive, symmetric, transitive relations by the axioms."""
    if relation is None:
        return False
    rows = [set(row) for row in relation]
    space = set(range(1, len(rows) + 1))
    if any(not row <= space or i not in row for i, row in enumerate(rows, 1)):
        return False
    for i, row in enumerate(rows, 1):
        for j in row:
            if i not in rows[j - 1] or not rows[j - 1] <= row:
                return False
    return any(len(x) > 1 for x in rows) and any(x != space for x in rows)


def diagnostics(fns, clauses, nvars, trained):
    grammar, policy, vocab = (trained.get(name) for name in ("grammar", "policy", "vocab"))
    _, seed_counts = fns["gr_discovery"](clauses, nvars)
    seed = fns["gr_seeds"]()
    base = fns["gr_base"](clauses, nvars)
    eval_term = lambda e: fns["gr_eval"](base, nvars, e)
    raw_seed = {ext_key(eval_term(e)) for e in seed}
    in_seed = {expr_key(e) for e in seed}
    generated = fns["grammar_terms"](grammar)
    selected = (vocab or {}).get("definitions", [])
    selected_ids = {expr_key(e) for e in selected}
    aliases = {}
    term_reports = []
    accepted_count = 0
    proper_count = 0
    new_count = 0
    for e in generated:
        rows = eval_term(e)
        key = ext_key(rows)
        if key not in aliases:
            aliases[key] = len(aliases) + 1
        accepted = fns["accepts_policy"](rows, policy) if policy is not None else None
        proper = is_proper(rows)
        unseen = expr_key(e) not in in_seed
        accepted_count += int(accepted is True)
        proper_count += int(proper)
        new_count += int(unseen)
        term_reports.append({"expression": e, "extension_number": aliases[key],
                             "outside_seed_syntax": unseen, "outside_seed_extensions": key not in raw_seed,
                             "accepted_by_policy": accepted, "proper_partition_relation": proper,
                             "selected_definition": expr_key(e) in selected_ids})
    selected_proper = sum(is_proper(eval_term(e)) for e in selected)
    return {"fresh_fit_seed_diagnostics": seed_counts, "generated_terms": len(generated),
            "new_syntactic_terms": new_count, "generated_distinct_extensions": len(aliases),
            "new_distinct_extensions_vs_seed": len(aliases.keys() - raw_seed),
            "generated_with_proper_relation": proper_count,
            "selected_definitions": len(selected), "selected_with_proper_relation": selected_proper,
            "policy_accepted_terms": accepted_count if policy is not None else None,
            "unconditional_acceptance_terms": len(generated), "terms": term_reports}


def fixtures(fns):
    cases = {
        "single_channel": ([[1, 2], [3, 4]], 4),
        "two_channels": ([[1, 2], [3, 4], [-1, -3], [-2, -4]], 4),
        "open_chains": ([[1, 2], [2, 3], [4, 5], [5, 6]], 6),
    }
    out = {}
    for name, (cnf, nvars) in cases.items():
        grammar = fns["fit_grammar"](cnf, nvars)
        test = diagnostics(fns, cnf, nvars, {"grammar": grammar})
        out[name] = {"clauses": cnf, "variable_count": nvars, "grammar": grammar, "diagnostics": test}
    single = out["single_channel"]["diagnostics"]
    double = out["two_channels"]["diagnostics"]
    if (single["generated_terms"], double["generated_terms"], double["new_syntactic_terms"],
            double["new_distinct_extensions_vs_seed"], out["open_chains"]["grammar"]) != (3, 6, 2, 0, None):
        raise ValueError("Independent grammar fixtures no longer distinguish these productions")
    cnf, nvars = cases["two_channels"]
    original = fns["algebra_eval"](cnf, nvars, ["path", [1, 1], []])
    reassigned = original[1:] + original[:1]
    collision = {"clauses": cnf, "nvars": nvars, "proper_relation": original,
                 "rows_rotated": reassigned, "source_support_before": fns["source_support"](cnf, nvars, original),
                 "source_support_after": fns["source_support"](cnf, nvars, reassigned),
                 "proper_before": is_proper(original), "proper_after": is_proper(reassigned),
                 "missing_diagonal_after": [i for i, row in enumerate(reassigned, 1) if i not in row]}
    if not (collision["source_support_before"] and collision["source_support_after"]
            and collision["proper_before"] and not collision["proper_after"] and collision["missing_diagonal_after"]):
        raise ValueError("The intended ambiguity in the source learning signal is missing")
    out["same_utility_different_partition_status"] = collision
    return out
