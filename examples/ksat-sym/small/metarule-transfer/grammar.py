# Finite S1 representation: [operator, left sign word, right sign word].
# Words alternate variable-to-clause incidence and its transpose.
def gr_incidence(clauses, nvars):
    if nvars < 1:
        return None
    forward = {1: [set() for i in range(nvars)], -1: [set() for i in range(nvars)]}
    reverse = {1: [], -1: []}
    for cid in range(len(clauses)):
        links = {1: set(), -1: set()}
        for literal in clauses[cid]:
            v = abs(literal) - 1
            if not 0 <= v < nvars:
                return None
            sign = 1 if literal > 0 else -1
            links[sign].add(v)
            forward[sign][v].add(cid)
        for sign in [1, -1]:
            reverse[sign].append(links[sign])
    return [forward, reverse]


def gr_compose(left, right):
    result = []
    for row in left:
        reach = set()
        for v in row:
            reach.update(right[v])
        result.append(reach)
    return result


def gr_base(clauses, nvars):
    raw = gr_incidence(clauses, nvars)
    if raw is None:
        return None
    return {(a, b): gr_compose(raw[0][a], raw[1][b]) for a in [1, -1] for b in [1, -1]}


def gr_word(base, nvars, word):
    if not word:
        return [{i} for i in range(nvars)]
    if len(word) % 2 or len(word) > 12 or any(s not in (1, -1) for s in word):
        return None
    result = base[(word[0], word[1])]
    for i in range(2, len(word), 2):
        result = gr_compose(result, base[(word[i], word[i + 1])])
    return result


def gr_eval(base, nvars, expr):
    if base is None or len(expr) != 3:
        return None
    op, first, second = expr
    left = gr_word(base, nvars, first)
    if left is None:
        return None
    if op == "path":
        if second:
            return None
        rows = left
    else:
        right = gr_word(base, nvars, second)
        if right is None or op not in ("union", "intersection"):
            return None
        if op == "union":
            rows = [left[i] | right[i] for i in range(nvars)]
        else:
            rows = [left[i] & right[i] for i in range(nvars)]
    return [[v + 1 for v in sorted(row)] for row in rows]


def algebra_eval(clauses, nvars, expr):
    return gr_eval(gr_base(clauses, nvars), nvars, expr)


def gr_channels(clauses):
    channels = {1: set(), -1: set()}
    for clause in clauses:
        if not clause:
            continue
        if min(clause) > 0:
            sign = 1
        elif max(clause) < 0:
            sign = -1
        else:
            continue
        channels[sign].add((*sorted({abs(v) for v in clause}),))
    material = []
    for sign in (1, -1):
        edges = channels[sign]
        if not edges:
            continue
        k = min(len(e) for e in edges)
        if all(len(e) == k for e in edges):
            material.append([k, [set(e) for e in sorted(edges)]])
    return material


def gr_support(material, relation):
    if relation is None:
        return False
    # A row family may overlap or repeat. No equivalence test, connectivity
    # closure or intended assignment of a variable to its own row is used.
    rows = [set(r) for r in sorted({(*sorted(set(row)),) for row in relation if row})]
    for k, edges in material:
        covered = set()
        exact = True
        for row in rows:
            if len(row) < k:
                continue
            total = 1
            for j in range(1, k + 1):
                total = total * (len(row) - j + 1) // j
            if total > len(edges):
                exact = False
                break
            hits = {i for i in range(len(edges)) if edges[i] <= row}
            if len(hits) != total:
                exact = False
                break
            covered.update(hits)
        if exact and len(covered) == len(edges):
            return True
    return False


def source_support(clauses, nvars, relation):
    if relation is None or len(relation) != nvars:
        return False
    return gr_support(gr_channels(clauses), relation)


def gr_seeds():
    signs = [1, -1]
    pairs = [[a, b] for a in signs for b in signs]
    words = [[]] + pairs
    expr = [["path", w, []] for w in words]
    expr.extend([["path", a + b, []] for a in pairs for b in pairs])
    for i in range(len(words)):
        for j in range(i + 1, len(words)):
            for op in ["union", "intersection"]:
                expr.append([op, words[i], words[j]])
    return expr


def gr_pattern(examples, repeat):
    # Anti-unify literals occupying the same slot of programs of one shape.
    # Identical varying columns share a parameter; constants remain constants.
    op, left, right = examples[0]
    vectors = [e[1] + e[2] for e in examples]
    slots = []
    variables = []
    for pos in range(len(left) + len(right)):
        column = [v[pos] for v in vectors]
        if all(s == column[0] for s in column):
            slots.append(column[0])
        else:
            if column not in variables:
                variables.append(column)
            slots.append(2 + variables.index(column))
    return {"skeleton": [op, slots[:len(left)], slots[len(left):]],
            "parameters": len(variables), "iterate": repeat}


def gr_expand(prod):
    if set(prod) != {"skeleton", "parameters", "iterate"} or len(prod["skeleton"]) != 3:
        return []
    op, left, right = prod["skeleton"]
    count = prod["parameters"]
    if count not in range(5) or len(left) not in (0, 2, 4) or len(right) not in (0, 2):
        return []
    slots = [*left, *right]
    if any(s not in (1, -1) and s not in range(2, 2 + count) for s in slots):
        return []
    if not all(s in slots for s in range(2, 2 + count)):
        return []
    if op not in ("path", "union", "intersection") or (op == "path" and right):
        return []
    if prod["iterate"] and (op != "path" or len(left) != 2):
        return []
    bindings = [[]]
    for j in range(count):
        bindings = [env + [sign] for env in bindings for sign in (1, -1)]
    programs = []
    for copies in range(1, 4 if prod["iterate"] else 2):
        for env in bindings:
            term = [s if s in (-1, 1) else env[s - 2] for s in slots]
            programs.append([op, term[:len(left)] * copies, term[len(left):]])
    return programs


def grammar_terms(grammar):
    if grammar is None or set(grammar) != {"productions"} or not grammar["productions"]:
        return []
    result = []
    for prod in grammar["productions"]:
        terms = gr_expand(prod)
        if not terms:
            return []
        for e in terms:
            if e not in result:
                result.append(e)
    return result


def gr_discovery(clauses, nvars):
    material = gr_channels(clauses)
    base = gr_base(clauses, nvars)
    if base is None or not material:
        return [None, {"seed_programs": 0, "supported": 0, "distinct_supported_relations": 0}]
    raw = gr_seeds()
    supported = 0
    relations = {}
    representatives = []
    for expr in raw:
        relation = gr_eval(base, nvars, expr)
        key = (*[(*r,) for r in relation],)
        if key not in relations:
            ok = gr_support(material, relation)
            relations[key] = ok
            if ok:
                representatives.append([expr, relation])
        if relations[key]:
            supported += 1
    shapes = {}
    for expr, relation in representatives:
        op, left, right = expr
        repeat = False
        if op == "path" and len(left) == 2:
            # A supported base and an identical, supported first composition
            # license an iterative production. Its third unfolding is novel.
            twice = gr_eval(base, nvars, [op, left + left, []])
            repeat = twice == relation
        shape = (op, len(left), len(right), repeat)
        shapes.setdefault(shape, []).append(expr)
    prods = [gr_pattern(examples, shape[3]) for shape, examples in shapes.items()]
    grammar = {"productions": prods} if prods else None
    return [grammar, {"seed_programs": len(raw), "supported": supported,
                      "distinct_supported_relations": len(representatives)}]


def fit_grammar(clauses, nvars):
    return gr_discovery(clauses, nvars)[0]


def valid_grammar(clauses, nvars, grammar):
    if not grammar_terms(grammar):
        return False
    base = gr_base(clauses, nvars)
    material = gr_channels(clauses)
    if base is None:
        return False
    for production in grammar["productions"]:
        expressions = gr_expand(production)
        if not any(gr_support(material, gr_eval(base, nvars, e)) for e in expressions):
            return False
    return True
