"""Small native CDCL solver with replayable resolution and orbit inferences.

Clause IDs follow input order, then admission order. A permutation is a vector
[image(1), ..., image(nvars)] of positive variables, extended to signed literals.
The deadline is an absolute time on time.monotonic(). No search randomness is used.
"""
from pathlib import Path
import runpy
import time


KSAT = runpy.run_path(str(Path(__file__).resolve().parents[2] / "ksat" / "lib.py"))


def _image(clause, perm):
    return sorted(perm[lit - 1] if lit > 0 else -perm[-lit - 1] for lit in clause)


def _next_clause_action(table, values):
    """Prefer the first false clause; otherwise propagate from the first unit."""
    first_unit = None
    for clause_id, clause in table.items():
        if KSAT["falsified"](clause, values):
            return clause_id, None
        if first_unit is None:
            literal = KSAT["unit_literal"](clause, values)
            if literal is not None:
                first_unit = clause_id, literal
    return first_unit


def solve(cnf, nvars, perms, deadline=None, max_conflicts=50_000):
    """Return the verdict, trace and counts, applying one direct image per generator to each new lemma."""
    if type(nvars) is not int or nvars < 0 or type(max_conflicts) is not int or max_conflicts < 0:
        raise ValueError("nvars and max_conflicts must be nonnegative integers")
    variables = list(range(1, nvars + 1))
    table = {}
    known = {}
    for clause_id, raw_clause in enumerate(cnf, 1):
        literals = list(raw_clause)
        if any(type(lit) is not int or not 1 <= abs(lit) <= nvars for lit in literals):
            raise ValueError(f"invalid literal in clause {clause_id}")
        clause = sorted(set(literals))
        table[clause_id] = clause
        known.setdefault(tuple(clause), clause_id)
    original = set(known)
    perms = [list(p) for p in perms]
    for perm in perms:
        if any(type(v) is not int for v in perm) or sorted(perm) != variables:
            raise ValueError("invalid variable permutation")
        if {tuple(_image(c, perm)) for c in original} != original:
            raise ValueError("permutation does not preserve the input clause set")

    trail = []
    level = 0
    events = []
    counts = {"decisions": 0, "propagations": 0, "conflicts": 0, "learned": 0, "orbit_clauses": 0}

    def verdict(status, **details):
        events.append({"type": "verdict", "status": status, **details})
        return {"verdict": status, "status": status, **details, **counts, "events": events}

    while True:
        if deadline is not None and time.monotonic() >= deadline:
            return verdict("LIMIT", reason="time")
        values = KSAT["assigned"](trail)
        action = _next_clause_action(table, values)
        if action is None:
            if len(trail) == nvars:
                return verdict("SAT", model=sorted(values, key=abs))
            # Policy v1 uses literal frequency. Even when every clause is already
            # satisfied, record each remaining assignment as a separate decision.
            literal = KSAT["choose"](list(table), table, variables, {"trail": trail}, {})[0]
            level += 1
            trail.append({"literal": literal, "level": level, "reason": "decide"})
            events.append({"type": "decide", "lit": literal})
            counts["decisions"] += 1
            continue

        clause_id, literal = action
        if literal is not None:
            trail.append({"literal": literal, "level": level, "reason": clause_id})
            events.append({"type": "propagate", "lit": literal, "clause": clause_id})
            counts["propagations"] += 1
            continue

        if counts["conflicts"] >= max_conflicts:
            return verdict("LIMIT", reason="conflicts")
        counts["conflicts"] += 1
        events.append({"type": "conflict", "clause": clause_id})
        # An image just admitted can conflict below the most recent decision.
        levels = {step["literal"]: step["level"] for step in trail}
        conflict_level = max((levels[-lit] for lit in table[clause_id]), default=0)
        frame = {"trail": trail, "level": conflict_level, "conflicts": [clause_id]}
        start, chain, clause, target = KSAT["analyze"](table, frame)
        if not KSAT["resolves"](table, start, chain, clause):
            raise RuntimeError("conflict analysis returned an invalid resolution chain")

        key = tuple(clause)
        if key not in known:
            learned_id = len(table) + 1
            known[key] = learned_id
            table[learned_id] = clause
            events.append({"type": "learn", "id": learned_id, "clause": clause, "start": start,
                           "chain": [[abs(step["literal"]), step["clause"]] for step in chain]})
            counts["learned"] += 1
            if clause:
                for perm_id, perm in enumerate(perms, 1):
                    image = _image(clause, perm)
                    image_key = tuple(image)
                    if image_key in known or any(-lit in image_key for lit in image):
                        continue
                    image_id = len(table) + 1
                    known[image_key] = image_id
                    table[image_id] = image
                    events.append({"type": "orbit", "id": image_id, "clause": image,
                                   "source": learned_id, "perm": perm_id})
                    counts["orbit_clauses"] += 1
        if not clause:
            return verdict("UNSAT", empty=known[key])
        if not 0 <= target < conflict_level:
            raise RuntimeError("conflict analysis did not produce an asserting backjump")
        trail = [step for step in trail if step["level"] <= target]
        level = target
        events.append({"type": "backtrack", "to": target})
        if counts["conflicts"] >= max_conflicts:
            return verdict("LIMIT", reason="conflicts")
