"""Independent checker for small resolution traces with global symmetry images.

Clause IDs and permutation IDs are one-based. Event indices in the report are
also one-based. A checked permutation must preserve the original formula.
"""

from collections import Counter
from dataclasses import dataclass


def _int(value, name):
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def _literal(value, nvars):
    _int(value, "literal")
    if not 1 <= abs(value) <= nvars:
        raise ValueError(f"literal {value} outside variables 1..{nvars}")
    return value


def _clause(values, nvars):
    if not isinstance(values, (list, tuple, set, frozenset)):
        raise ValueError("expected a sequence of signed literals")
    return frozenset(_literal(lit, nvars) for lit in values)


def _ordered(clause):
    return sorted(clause, key=lambda lit: (abs(lit), lit))


def _image(clause, permutation):
    return frozenset(permutation[abs(lit) - 1] * (1 if lit > 0 else -1)
                     for lit in clause)


def _check_permutations(originals, permutations, nvars):
    formula = set(originals)
    variables = list(range(1, nvars + 1))
    for pid, perm in enumerate(permutations, 1):
        if (not isinstance(perm, (tuple, list)) or len(perm) != nvars
                or any(type(x) is not int for x in perm) or sorted(perm) != variables):
            raise ValueError(f"permutation {pid}: expected a positive bijection on 1..{nvars}, got {perm!r}")
        if list(perm) == variables:
            raise ValueError(f"permutation {pid}: identity; a nonidentity witness is required")
        for cid, clause in enumerate(originals, 1):
            mapped = _image(clause, perm)
            if mapped not in formula:
                raise ValueError(f"permutation {pid}: original clause {cid} {_ordered(clause)} "
                                 f"maps to {_ordered(mapped)}, absent from the original formula")
        # A bijection of variables is injective on clauses. Containment of the
        # image of this finite clause set therefore proves equality.


def _resolve(left, right, pivot, nvars):
    _int(pivot, "resolution pivot")
    if not 1 <= pivot <= nvars:
        raise ValueError(f"pivot {pivot} outside variables 1..{nvars}")
    if pivot in left and -pivot in right:
        return (left - {pivot}) | (right - {-pivot})
    if -pivot in left and pivot in right:
        return (left - {-pivot}) | (right - {pivot})
    raise ValueError(f"no complementary pivot {pivot} in {_ordered(left)} and {_ordered(right)}")


@dataclass
class _Node:
    clause: frozenset
    kind: str
    index: int
    parents: tuple = ()
    permutation: int = 0


def _known(nodes, cid):
    _int(cid, "clause ID")
    if cid not in nodes:
        raise ValueError(f"unknown or forward clause ID {cid}")
    return nodes[cid]


def _field(event, *names):
    for name in names:
        if name in event:
            return event[name]
    raise ValueError(f"missing event field {names[0]!r}")


def _proof_ancestors(nodes, root):
    seen = set()
    pending = [root] if root is not None else []
    while pending:
        cid = pending.pop()
        if cid not in seen:
            seen.add(cid)
            pending.extend(nodes[cid].parents)
    return seen


def check_run(cnf, nvars, perms, events):
    """Validate the trace, return evidence of use, or raise at the first error."""
    _int(nvars, "number of variables")
    if nvars < 0:
        raise ValueError("negative number of variables")
    originals = [_clause(c, nvars) for c in cnf]
    permutations = list(perms)
    _check_permutations(originals, permutations, nvars)
    nodes = {i: _Node(c, "original", 0) for i, c in enumerate(originals, 1)}
    existing = set(originals)
    events = list(events)
    trail = []
    assigned = {}  # variable -> signed true literal
    level = 0
    status = None
    root = None
    first_direct = None
    direct_counts = Counter()
    direct_ids = set()

    def orbit_record(cid):
        node = nodes[cid]
        source = node.parents[0]
        source_node = nodes[source]
        return {"orbit_clause_id": cid, "orbit_event_index": node.index,
                "image": _ordered(node.clause), "source_clause_id": source,
                "source": _ordered(nodes[source].clause), "perm_id": node.permutation,
                "permutation": list(permutations[node.permutation - 1]),
                "source_event_index": source_node.index,
                "source_proof": events[source_node.index - 1]}

    def use(index, cid, kind, how):
        return {**orbit_record(cid), "event_index": index, "event_type": kind,
                "use": how, "event": events[index - 1]}

    for index, event in enumerate(events, 1):
        kind = "unknown"
        try:
            if not isinstance(event, dict):
                raise ValueError("event must be a mapping")
            kind = _field(event, "type", "kind", "op", "event")
            if status is not None:
                raise ValueError("event follows a final verdict")
            if kind == "decide" or kind == "propagate":
                lit = _literal(event["lit"], nvars)
                if abs(lit) in assigned:
                    raise ValueError(f"variable {abs(lit)} is already assigned")
                if kind == "decide":
                    level += 1
                else:
                    cid = event["clause"]
                    reason = _known(nodes, cid)
                    if lit not in reason.clause or any(
                            assigned.get(abs(x)) != -x for x in reason.clause if x != lit):
                        raise ValueError(f"clause {cid} is not unit on {lit} before propagation")
                    if reason.kind == "orbit":
                        direct_counts[kind] += 1
                        direct_ids.add(cid)
                        if first_direct is None:
                            first_direct = use(index, cid, kind, "trail")
                assigned[abs(lit)] = lit
                trail.append((lit, level))
            elif kind == "conflict":
                cid = event["clause"]
                reason = _known(nodes, cid)
                if any(assigned.get(abs(lit)) != -lit for lit in reason.clause):
                    raise ValueError(f"conflict clause {cid} is not false on the preceding trail")
                if reason.kind == "orbit":
                    direct_counts[kind] += 1
                    direct_ids.add(cid)
                    if first_direct is None:
                        first_direct = use(index, cid, kind, "trail")
            elif kind in ("learn", "orbit"):
                cid = _int(event["id"], "new clause ID")
                if cid <= 0 or cid in nodes:
                    raise ValueError(f"invalid or reused clause ID {cid}")
                conclusion = _clause(event["clause"], nvars)
                if kind == "learn":
                    start = event["start"]
                    result = _known(nodes, start).clause
                    parents = [start]
                    for pivot, reason_id in event["chain"]:
                        result = _resolve(result, _known(nodes, reason_id).clause, pivot, nvars)
                        parents.append(reason_id)
                    node = _Node(conclusion, kind, index, tuple(parents))
                else:
                    source = event["source"]
                    source_node = _known(nodes, source)
                    if source_node.kind != "learn" or not source_node.clause:
                        raise ValueError(f"orbit source {source} must be a nonempty ordinary lemma")
                    pid = _int(event["perm"], "permutation ID")
                    if not 1 <= pid <= len(permutations):
                        raise ValueError(f"unknown permutation {pid}")
                    result = _image(source_node.clause, permutations[pid - 1])
                    if result in existing or any(-lit in result for lit in result):
                        raise ValueError(f"orbit image for clause {cid} is already present or tautological")
                    node = _Node(conclusion, kind, index, (source,), pid)
                if conclusion != result:
                    raise ValueError(f"clause {cid}: expected {_ordered(result)}, supplied {_ordered(conclusion)}")
                nodes[cid] = node
                existing.add(conclusion)
            elif kind == "backtrack":
                target = _int(event["to"], "retained decision level")
                if not 0 <= target <= level:
                    raise ValueError(f"cannot backtrack from level {level} to {target}")
                while trail and trail[-1][1] > target:
                    lit, _ = trail.pop()
                    del assigned[abs(lit)]
                level = target
            elif kind == "verdict":
                status = event["status"]
                if status == "SAT":
                    raw = event["model"]
                    model = _clause(raw, nvars)
                    if len(raw) != nvars or {abs(x) for x in model} != set(range(1, nvars + 1)):
                        raise ValueError("expected exactly one signed value for every model variable")
                    for cid, clause in enumerate(originals, 1):
                        if model.isdisjoint(clause):
                            raise ValueError(f"SAT model falsifies original clause {cid}: {_ordered(clause)}")
                elif status == "UNSAT":
                    root = _field(event, "clause", "empty", "proof", "empty_id")
                    if _known(nodes, root).clause:
                        raise ValueError(f"UNSAT witness {root} is not empty")
                elif status != "LIMIT":
                    raise ValueError(f"unknown verdict {status!r}")
            else:
                raise ValueError(f"unknown event type {kind!r}")
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"event {index} ({kind}): {exc}") from exc
    if status is None:
        raise ValueError("missing final verdict")

    ancestry = _proof_ancestors(nodes, root)
    counts = Counter(nodes[c].kind for c in ancestry)
    ancestry_orbits = sorted(c for c in ancestry if nodes[c].kind == "orbit")
    first_ancestry = None
    for child in sorted(ancestry, key=lambda c: nodes[c].index):
        node = nodes[child]
        for parent in node.parents:
            if nodes[parent].kind == "orbit":
                first_ancestry = use(node.index, parent, node.kind, "final-proof premise")
                first_ancestry["consumer_clause_id"] = child
                break
        if first_ancestry is not None:
            break
    if first_ancestry is None and root is not None and nodes[root].kind == "orbit":
        first_ancestry = use(len(events), root, "verdict", "final-proof root")
    used = [u for u in (first_direct, first_ancestry) if u is not None]
    first_use = min(used, key=lambda u: u["event_index"]) if used else None
    return {"verified": True, "status": status, "events_checked": len(events),
            "permutations_checked": len(permutations), "final_clause_id": root,
            "first_orbit_use": first_use, "first_orbit_trail_use": first_direct,
            "first_direct_use": first_direct,
            "first_orbit_ancestry_use": first_ancestry,
            "proof_orbits": [orbit_record(cid) for cid in ancestry_orbits],
            "orbit_propagations": direct_counts["propagate"],
            "orbit_conflicts": direct_counts["conflict"],
            "trail_orbit_clause_ids": sorted(direct_ids),
            "final_dag_nodes": len(ancestry), "final_dag_originals": counts["original"],
            "final_dag_learned": counts["learn"], "final_dag_orbits": counts["orbit"],
            "final_dag_orbit_ids": ancestry_orbits}
