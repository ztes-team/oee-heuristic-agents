# S1 relational metalanguage. Rows of a variable relation are zero-based;
# the externally interpreted blocks carry the input's one-based variable IDs.
def meta_incidence(clauses, nvars):
    if nvars < 1:
        return None
    forward = {1: [set() for i in range(nvars)], -1: [set() for i in range(nvars)]}
    reverse = {1: [], -1: []}
    for clause in clauses:
        links = {1: set(), -1: set()}
        cid = len(reverse[1])
        for literal in clause:
            var = abs(literal) - 1
            if var < 0 or var >= nvars:
                return None
            sign = 1 if literal > 0 else -1
            links[sign].add(var)
            forward[sign][var].add(cid)
        for sign in [1, -1]:
            reverse[sign].append(links[sign])
    return [forward, reverse]


def meta_compose(left, right):
    result = []
    for row in left:
        reached = set()
        for intermediate in row:
            reached.update(right[intermediate])
        result.append(reached)
    return result


def meta_base(clauses, nvars):
    incidence = meta_incidence(clauses, nvars)
    if incidence is None:
        return None
    forward, reverse = incidence
    return {(first, last): meta_compose(forward[first], reverse[last])
            for first in [1, -1] for last in [1, -1]}


def meta_atomic(expr, base, nvars):
    if len(expr) == 1 and expr[0] == "id":
        return [{i} for i in range(nvars)]
    if len(expr) != 2 or expr[0] != "walk":
        return None
    word = expr[1]
    if len(word) not in (2, 4) or any(sign not in (1, -1) for sign in word):
        return None
    first = base[(word[0], word[1])]
    if len(word) == 2:
        return first
    return meta_compose(first, base[(word[2], word[3])])


def meta_eval(expr, base, nvars):
    if len(expr) != 3:
        return meta_atomic(expr, base, nvars)
    if expr[0] not in ("union", "intersection"):
        return None
    # Binary terms have two distinct leaves, each an identity or a two-edge walk.
    leaves = []
    for term in expr[1:]:
        if len(term) == 2 and term[0] == "walk" and len(term[1]) == 2:
            leaves.append(("walk", *term[1]))
        elif len(term) == 1 and term[0] == "id":
            leaves.append(("id",))
        else:
            return None
    if leaves[0] == leaves[1]:
        return None
    left = meta_atomic(expr[1], base, nvars)
    right = meta_atomic(expr[2], base, nvars)
    if left is None or right is None:
        return None
    if expr[0] == "union":
        return [left[i] | right[i] for i in range(nvars)]
    return [left[i] & right[i] for i in range(nvars)]


def meta_equivalence(relation):
    # A reflexive relation is an equivalence iff related elements have equal rows.
    if relation is None:
        return None
    used = set()
    blocks = []
    for var in range(len(relation)):
        row = relation[var]
        if var not in row or any(relation[other] != row for other in row):
            return None
        if var not in used:
            blocks.append([i+1 for i in sorted(row)])
            used.update(row)
    if len(blocks) < 2 or len(blocks) == len(relation):
        return None
    return blocks


def meta_programs():
    short = [["walk", [a, b]] for a in [1, -1] for b in [1, -1]]
    programs = short[:]
    for left in short:
        for right in short:
            programs.append(["walk", left[1] + right[1]])
    leaves = [["id"]] + short
    for i in range(len(leaves)):
        for j in range(i + 1, len(leaves)):
            for operator in ["union", "intersection"]:
                programs.append([operator, leaves[i], leaves[j]])
    return programs


def search_language(clauses, nvars):
    base = meta_base(clauses, nvars)
    definitions = []
    extensions = []
    stats = {"candidates": 0, "equivalences": 0, "distinct_macros": 0}
    if base is not None:
        for expr in meta_programs():
            stats["candidates"] += 1
            blocks = meta_equivalence(meta_eval(expr, base, nvars))
            if blocks is not None:
                stats["equivalences"] += 1
                if blocks not in extensions:
                    definitions.append(expr)
                    extensions.append(blocks)
    stats["distinct_macros"] = len(definitions)
    return [{"definitions": definitions} if definitions else None, stats]


def build_language(clauses, nvars):
    return search_language(clauses, nvars)[0]


def interpret_language(clauses, nvars, language):
    if language is None or set(language) != {"definitions"} or not language["definitions"]:
        return None
    base = meta_base(clauses, nvars)
    if base is None:
        return None
    result = []
    for expr in language["definitions"]:
        groups = meta_equivalence(meta_eval(expr, base, nvars))
        if groups is None or groups in result:
            return None
        result.append(groups)
    return result


def valid_language(clauses, nvars, language):
    return interpret_language(clauses, nvars, language) is not None
