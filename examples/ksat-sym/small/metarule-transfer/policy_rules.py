# The supervision here is clause reconstruction, never a labelled partition.
def policy_feature_names():
    return ["nonempty_rows", "covered_columns", "equal_row_sizes", "equal_column_sizes",
            "all_diagonal", "reciprocal", "some_intermediate_row", "distinct_rows",
            "repeated_rows", "overlaps_equal", "neighbors_have_same_row"]


def policy_features(relation):
    n = len(relation)
    rows = [set(row) for row in relation]
    sizes = [len(row) for row in rows]
    columns = [0] * n
    for row in rows:
        for x in row:
            if not 1 <= x <= n:
                return []
            columns[x - 1] += 1
    distinct = len({(*sorted(row),) for row in rows})
    return [all(s > 0 for s in sizes), all(s > 0 for s in columns),
            len(set(sizes)) == 1, len(set(columns)) == 1,
            all(i + 1 in rows[i] for i in range(n)),
            all(i + 1 in rows[x - 1] for i in range(n) for x in rows[i]),
            any(1 < s < n for s in sizes), distinct > 1, distinct < n,
            all(a == b or a.isdisjoint(b) for a in rows for b in rows),
            all(row == rows[x - 1] for row in rows for x in row)]


def policy_indices(policy):
    if policy is None or set(policy) != {"all"} or not 1 <= len(policy["all"]) <= 3:
        return []
    names = policy_feature_names()
    if any(name not in names for name in policy["all"]):
        return []
    ids = [names.index(name) for name in policy["all"]]
    return ids if ids == sorted(set(ids)) else []


def accepts_policy(relation, policy):
    ids = policy_indices(policy)
    if not relation or not ids:
        return False
    features = policy_features(relation)
    return len(features) == len(policy_feature_names()) and all(features[i] for i in ids)


def policy_probe_rows(clauses, nvars, grammar):
    # Rotate row ownership without changing the set of raw neighborhoods.
    # This and column renaming are distinct from simultaneously renaming both axes.
    empty = [[] for i in range(nvars)]
    identity = [[i + 1] for i in range(nvars)]
    full = [[j + 1 for j in range(nvars)] for i in range(nvars)]
    trials = [empty, identity, full]
    base = gr_base(clauses, nvars)
    seen = set()
    for expr in grammar_terms(grammar):
        raw = gr_eval(base, nvars, expr)
        if not raw:
            continue
        key = (*[(*r,) for r in raw],)
        if key in seen:
            continue
        seen.add(key)
        trials.extend([raw, [[]] + raw[1:], raw[1:] + raw[:1],
                       [sorted(1 + x % nvars for x in r) for r in raw],
                       [[x for x in raw[i] if x != i + 1] for i in range(nvars)],
                       [sorted(set(raw[0]) ^ {min(2, nvars)})] + raw[1:],
                       [[i + 1 for i in range(nvars) if j + 1 in raw[i]] for j in range(nvars)]])
    unique = {}
    for trial in trials:
        key = (*[(*row,) for row in trial],)
        unique[key] = trial
    return [r for r in unique.values()]


def policy_training_table(clauses, nvars, grammar):
    probes = policy_probe_rows(clauses, nvars, grammar)
    material = gr_channels(clauses)
    positive = 0
    feature_masks = [0] * len(policy_feature_names())
    for j in range(len(probes)):
        if gr_support(material, probes[j]):
            positive |= 1 << j
        flags = policy_features(probes[j])
        for i in range(len(flags)):
            if flags[i]:
                feature_masks[i] |= 1 << j
    return [len(probes), positive, feature_masks]


def policy_confusion(table, ids):
    size, positive, masks = table
    accepted = (1 << size) - 1
    for i in ids:
        accepted &= masks[i]
    tp = (accepted & positive).bit_count()
    fp = accepted.bit_count() - tp
    fn = positive.bit_count() - tp
    tn = size - tp - fp - fn
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}


def policy_loss(counts):
    return (counts["tp"] + counts["fn"]) * counts["fp"] + (counts["fp"] + counts["tn"]) * counts["fn"]


def fit_policy(clauses, nvars, grammar):
    if not grammar_terms(grammar):
        return None
    table = policy_training_table(clauses, nvars, grammar)
    names = policy_feature_names()
    best = None
    # Both constants have the same class-balanced loss. Demand strict improvement.
    best_loss = policy_loss(policy_confusion(table, []))
    current = [[]]
    for width in range(1, 4):
        current = [option + [j] for option in current
                   for j in range(option[-1] + 1 if option else 0, len(names))]
        for ids in current:
            loss = policy_loss(policy_confusion(table, ids))
            if loss < best_loss:
                best = ids
                best_loss = loss
    return {"all": [names[i] for i in best]} if best is not None else None


def valid_policy(clauses, nvars, grammar, policy):
    ids = policy_indices(policy)
    if not ids or not grammar_terms(grammar):
        return False
    table = policy_training_table(clauses, nvars, grammar)
    return policy_loss(policy_confusion(table, ids)) < policy_loss(policy_confusion(table, []))


def training_report(clauses, nvars, grammar, policy):
    table = policy_training_table(clauses, nvars, grammar)
    ids = policy_indices(policy)
    return {"distinct_probes": table[0], "positive": table[1].bit_count(),
            "negative": table[0] - table[1].bit_count(), "conjunctions_considered": 231,
            "training_confusion": policy_confusion(table, ids) if ids else None,
            "constant_balanced_loss_numerator": policy_loss(policy_confusion(table, []))}


def policy_blocks(relation):
    # Group by raw row value without computing an equivalence closure. Total
    # coverage is a typing requirement of the downstream schema interpreter.
    if not relation:
        return None
    unique = sorted({(*sorted(set(r)),) for r in relation if r})
    if {v for row in unique for v in row} != {i + 1 for i in range(len(relation))}:
        return None
    return [[v for v in row] for row in unique]


def policy_term_key(expr):
    return (expr[0], (*expr[1],), (*expr[2],))


def select_vocab(clauses, nvars, grammar, policy):
    base = gr_base(clauses, nvars)
    definitions = []
    axes = []
    for expr in grammar_terms(grammar):
        relation = gr_eval(base, nvars, expr)
        if accepts_policy(relation, policy):
            blocks = policy_blocks(relation)
            if blocks is not None and blocks not in axes:
                axes.append(blocks)
                definitions.append(expr)
    return {"definitions": definitions} if definitions else None


def interpret_language(clauses, nvars, language):
    if language is None or set(language) != {"grammar", "policy", "vocab"}:
        return None
    vocab = language["vocab"]
    if vocab is None or set(vocab) != {"definitions"} or not vocab["definitions"]:
        return None
    allowed = {policy_term_key(e) for e in grammar_terms(language["grammar"])}
    base = gr_base(clauses, nvars)
    axes = []
    for expr in vocab["definitions"]:
        if len(expr) != 3 or policy_term_key(expr) not in allowed:
            return None
        relation = gr_eval(base, nvars, expr)
        if not accepts_policy(relation, language["policy"]):
            return None
        blocks = policy_blocks(relation)
        if blocks is None or blocks in axes:
            return None
        axes.append(blocks)
    return axes


def valid_vocab(clauses, nvars, grammar, policy, vocab):
    return interpret_language(clauses, nvars, {"grammar": grammar, "policy": policy, "vocab": vocab}) is not None
