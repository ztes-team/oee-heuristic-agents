"""Make both decisions before loading any scored neighbourhood or optimum."""
import itertools
import json
from pathlib import Path
from statistics import median
from types import SimpleNamespace

from all_starts import current_arc_times, visible_packet


ROOT = Path(__file__).resolve().parent


def removal_sets(packet):
    rows = packet["city_rows"]
    anchor = min((r for r in rows if r["eligible"]), key=lambda r: (r["slack"], r["id"]))
    cities = {r["id"] for r in rows}
    n = cities & {anchor["id"], anchor["pred"]}
    w = n | (cities & {anchor["succ"]})
    return ["".join(c for c in packet["tour"] if c in cities and c not in removed)
            for removed in (n, w)]


def route_signal(packet):
    narrow, wide = removal_sets(packet)
    if narrow == wide:
        return {"action": "identical", "retained": narrow}
    x, y = narrow
    arcs = current_arc_times(packet)
    middle = median(a["cost"] for a in arcs)
    link = next((a["cost"] for a in arcs if (a["from"], a["to"]) == (x, y)), None)
    return {"action": "narrow" if link is not None and link <= middle else "wide",
            "retained": narrow, "direct_cost": link, "median": middle}


def precedence_bound(instance, kept):
    cities = sorted(instance.data["cities"])
    precedes = {tuple(p) for p in instance.data["precedence"]}
    precedes.update(zip(kept, kept[1:]))
    for k in cities:
        precedes.update((a, b) for a in cities for b in cities
                        if (a, k) in precedes and (k, b) in precedes)
    assert all(a != b for a, b in precedes)
    depot = instance.depot
    outgoing = {v: [] for v in [depot, *cities]}
    incoming = {v: [] for v in [*cities, depot]}
    for a in outgoing:
        for b in incoming:
            if a == b or (b, a) in precedes:
                continue
            if a == depot and any((k, b) in precedes for k in cities):
                continue
            if b == depot and any((a, k) in precedes for k in cities):
                continue
            if any((a, k) in precedes and (k, b) in precedes for k in cities):
                continue
            cost = instance.cost.get(a+b, instance.data["other_distinct_arc_cost"])
            outgoing[a].append(cost)
            incoming[b].append(cost)
    out_min = {v: min(costs) for v, costs in outgoing.items()}
    in_min = {v: min(costs) for v, costs in incoming.items()}
    return {"precedence_closure": sorted(precedes), "outgoing_minima": out_min,
            "incoming_minima": in_min, "bound": max(sum(out_min.values()), sum(in_min.values()))}


def certificate(packet, instance, witnesses):
    narrow, wide = removal_sets(packet)
    proof = precedence_bound(instance, narrow)
    options = [(w["length"], w["order"]) for w in witnesses
               if "".join(c for c in w["order"] if c in wide) == wide]
    best = min(options, default=None)
    certified = best is not None and best[0] < proof["bound"]
    return {**proof, "retained_wide": wide, "witness_length": best[0] if best else None,
            "witness_order": best[1] if best else None, "certified_narrow_lock": certified}


def feasible(packet):
    route = packet["tour"]
    return (all(r["arrival"] <= r["deadline"] for r in packet["city_rows"]) and
            all(route.index(x) < route.index(y) for x, y in packet["precedence"]))


def main():
    # The fixture adapter exposes input matrices and the three original supplied routes.
    fixture = json.loads((ROOT.parent / "llm-ontology-context-example.json").read_bytes())
    data = fixture["instances"]["development"]
    original_starts = next(e["starts"] for e in fixture["illustrative_events"] if e["id"] == "E01")
    output = []
    for label, change in [("base", {}), ("db8", fixture["instances"]["probe"]["override"])]:
        costs = {**dict.fromkeys(data["arc_cost_one"], 1), **dict.fromkeys(data["arc_cost_two"], 2),
                 **change}
        instance = SimpleNamespace(data=data, cost=costs, depot=data["depot"])
        witnesses = []
        for s in original_starts:
            w = visible_packet(instance, s)
            if feasible(w):
                witnesses.append({"order": s, "length": w["length"]})
        for order in itertools.permutations(sorted(data["cities"])):
            start = "".join(order)
            packet = visible_packet(instance, start)
            if feasible(packet):
                output.append({"matrix": label, "start": start, "packet": packet,
                               "route_signal": route_signal(packet), "input_witnesses": witnesses,
                               "certificate": certificate(packet, instance, witnesses)})
    (ROOT / "decisions.json").write_bytes((json.dumps(output, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
