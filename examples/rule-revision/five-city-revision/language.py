"""Shared finite rule language; synthesis sees only the supplied packet."""


def atoms(fields):
    return [a + ">" + b for a in fields for b in fields + ["0"] if a != b]


def rules(fields):
    tests = atoms(fields)
    bodies = [{"op": "constant", "move": move} for move in ["LEFT", "RIGHT"]]
    bodies += [{"op": "test", "tests": [term]} for term in tests]
    for operator in ["all", "any"]:
        for i in range(len(tests)):
            for j in range(i + 1, len(tests)):
                bodies.append({"op": operator, "tests": [tests[i], tests[j]]})
    return bodies


def test_value(atom, features):
    lhs, rhs = atom.split(">")
    return features[lhs] > (0 if rhs == "0" else features[rhs])


def choose(body, features):
    if body["op"] == "constant":
        return body["move"]
    outcomes = [test_value(term, features) for term in body["tests"]]
    go_right = any(outcomes) if body["op"] == "any" else all(outcomes)
    return "RIGHT" if go_right else "LEFT"


def score(body, events):
    return sum(e["trials"][choose(body, e["before"]["features"])]["gain"] for e in events)


def synthesize(packet):
    candidates = rules(packet["charter"]["grammar"]["field_order"])
    totals = [score(body, packet["events"]) for body in candidates]
    best = max(totals)
    return {"body": candidates[totals.index(best)], "cited_events": [e["id"] for e in packet["events"]],
            "total_gain": best, "parent_gain": score(packet["parent"]["body"], packet["events"]),
            "candidate_count": len(candidates), "tied_best": totals.count(best)}


def canonical(body, fields):
    """Commuting the two tests is permitted. All other syntax must match the charter."""
    if not isinstance(body, dict):
        return None
    legal = rules(fields)
    if body in legal:
        return body
    if set(body) == {"op", "tests"} and body["op"] in ("all", "any") and isinstance(body["tests"], list):
        reverse = {"op": body["op"], "tests": list(reversed(body["tests"]))}
        if reverse in legal:
            return reverse
    return None
