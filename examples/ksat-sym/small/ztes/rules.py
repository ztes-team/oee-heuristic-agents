# Pure functions recorded in the ZTES witness specifications.


def image_of(clause, perm):
    return sorted(perm[x - 1] if x > 0 else -perm[-x - 1] for x in clause)


def valid_map(formula, n, count, w):
    p = w["images"]
    if w["id"] != count + 1 or sorted(p) != [x for x in range(1, n + 1)]:
        return False
    if all(p[i] == i + 1 for i in range(n)):
        return False
    return all(any(set(image_of(c, p)) == set(other) for other in formula) for c in formula)


def trail_before(steps):
    trail = []
    level = 0
    for e in steps:
        if e["type"] == "decide":
            level += 1
            trail.append([e["lit"], level])
        elif e["type"] == "propagate":
            trail.append([e["lit"], level])
        elif e["type"] == "backtrack":
            level = e["to"]
            trail = [x for x in trail if x[1] <= level]
    return trail, level


def clause_table(formula, steps):
    table = {i + 1: [x for x in formula[i]] for i in range(len(formula))}
    for e in steps:
        if e["type"] in ("learn", "orbit"):
            table[e["id"]] = [x for x in e["clause"]]
    return table


def forced(clause, assigned):
    if any(x in assigned for x in clause):
        return None
    left = set(x for x in clause if -x not in assigned)
    return sorted(left)[0] if len(left) == 1 else None


def valid_step(formula, n, steps, maps, e):
    table = clause_table(formula, steps)
    trail, level = trail_before(steps)
    assigned = {x[0] for x in trail}
    action = e["type"]
    if action == "decide":
        x = e["lit"]
        return (1 <= abs(x) <= n and x not in assigned and -x not in assigned
                and all(any(-q not in assigned for q in clause) and forced(clause, assigned) is None
                        for clause in table.values()))
    if action == "propagate":
        cid = e["clause"]
        return cid in table and forced(table[cid], assigned) == e["lit"]
    if action == "conflict":
        cid = e["clause"]
        return cid in table and all(-x in assigned for x in table[cid])
    if action == "backtrack":
        return 0 <= e["to"] < level
    if action not in ("learn", "orbit") or e["id"] != len(table) + 1:
        return False
    clause = set(e["clause"])
    if len(clause) != len(e["clause"]) or any(-x in clause for x in clause):
        return False
    if action == "orbit":
        pid = e["perm"]
        if e["source"] not in table or not (1 <= pid <= len(maps)):
            return False
        return clause == set(image_of(table[e["source"]], maps[pid - 1]["images"]))
    if not steps or steps[-1]["type"] != "conflict" or steps[-1]["clause"] != e["start"]:
        return False
    current = set(table[e["start"]])
    for pivot, cid in e["chain"]:
        if cid not in table or pivot <= 0:
            return False
        parent = set(table[cid])
        if pivot in current and -pivot in parent:
            current = (current - {pivot}) | (parent - {-pivot})
        elif -pivot in current and pivot in parent:
            current = (current - {-pivot}) | (parent - {pivot})
        else:
            return False
        if any(-x in current for x in current):
            return False
    return clause == current


def use_witness(steps, target):
    if len(steps) != target + 1:
        return None
    used = steps[target]
    if used["type"] not in ("propagate", "conflict"):
        return None
    orbit = [e for e in steps[:target] if e["type"] == "orbit" and e["id"] == used["clause"]]
    if len(orbit) != 1:
        return None
    e = orbit[0]
    trail, level = trail_before(steps[:target])
    return {"native_event_index": target, "kind": used["type"], "literal": used.get("lit", 0),
            "orbit_id": e["id"], "source_id": e["source"], "perm_id": e["perm"],
            "clause": [x for x in e["clause"]], "decision_level": level,
            "trail": [x[0] for x in trail]}


def valid_use(steps, target, w):
    expected = use_witness(steps, target)
    if expected is None or any(w[k] != v for k, v in expected.items() if k not in ("clause", "trail")):
        return False
    if [x for x in w["clause"]] != expected["clause"] or [x for x in w["trail"]] != expected["trail"]:
        return False
    assigned = set(w["trail"])
    if w["kind"] == "conflict":
        return all(-lit in assigned for lit in w["clause"])
    return forced(w["clause"], assigned) == w["literal"]
