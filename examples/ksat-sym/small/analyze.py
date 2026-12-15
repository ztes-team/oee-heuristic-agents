"""Describe the frozen study from its saved inputs, events, and independent checks."""
import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
GROUP_LIMIT = 10_000


def read(path):
    return json.loads(path.read_bytes())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clause_action(clauses, trail, nvars, omit=None):
    """Inspect the recorded state once, with optional removal of one clause."""
    true = {literal for literal, _ in trail}
    first_unit = None
    for cid, clause in clauses.items():
        if cid == omit or any(lit in true for lit in clause):
            continue
        open_literals = [lit for lit in clause if -lit not in true]
        if not open_literals:
            return {"type": "conflict", "clause": cid}
        if len(open_literals) == 1 and first_unit is None:
            first_unit = {"type": "propagate", "clause": cid, "lit": open_literals[0]}
    if first_unit is not None:
        return first_unit
    return {"type": "complete assignment" if len(trail) == nvars else "decision available"}


def state_before(formula, events, index):
    clauses = {i: sorted(set(c)) for i, c in enumerate(formula, 1)}
    trail = []
    level = 0
    for event in events[:index-1]:
        kind = event["type"]
        if kind in ("decide", "propagate"):
            level += int(kind == "decide")
            trail.append((event["lit"], level))
        elif kind == "backtrack":
            level = event["to"]
            trail = [(lit, depth) for lit, depth in trail if depth <= level]
        elif kind in ("learn", "orbit"):
            clauses[event["id"]] = event["clause"]
    return clauses, trail


def proof_path(events, empty, target):
    """Return one path from the selected image to the final empty clause."""
    if empty is None:
        return []
    parents = {}
    for event in events:
        if event["type"] == "learn":
            parents[event["id"]] = [event["start"], *(cid for _, cid in event["chain"])]
        elif event["type"] == "orbit":
            parents[event["id"]] = [event["source"]]
    queue = deque([empty])
    child = {empty: None}
    while queue:
        cid = queue.popleft()
        if cid == target:
            path = [cid]
            while child[cid] is not None:
                cid = child[cid]
                path.append(cid)
            return path
        for parent in parents.get(cid, ()):
            if parent not in child:
                child[parent] = cid
                queue.append(parent)
    return []


def describe_use(record, payload, use):
    events = record["events"]
    cid = use["orbit_clause_id"]
    index = use["event_index"]
    clauses, trail = state_before(payload["clauses"], events, index)
    true = {lit for lit, _ in trail}
    result = dict(use)
    result["preceding_trail"] = [{"literal": lit, "level": depth} for lit, depth in trail]
    result["preceding_image_truth"] = [
        [lit, "true" if lit in true else "false" if -lit in true else "unassigned"]
        for lit in use["image"]]
    path = proof_path(events, record["check"]["final_clause_id"], cid)
    require(bool(path) == (cid in record["check"]["final_dag_orbit_ids"]),
            "selected clause ancestry differs from independent verification")
    result["path_to_empty_clause"] = path
    if use["use"] == "trail":
        require(cid in clauses, "applied clause is absent before its use")
        full = clause_action(clauses, trail, payload["nvars"])
        require(all(use["event"].get(k) == v for k, v in full.items()),
                f"full next action differs at event {index}")
        after = clause_action(clauses, trail, payload["nvars"], omit=cid)
        result["same_trail_intervention"] = {
            "omitted_clause": cid, "full_action": full, "action_without_selected_clause": after}
    return result


def use_label(use):
    if use is None:
        return None
    return {"solver_event": use["event_index"], "clause": use["orbit_clause_id"],
            "event_type": use["event_type"], "role": use["use"]}


def subgroup(generators, nvars, limit=GROUP_LIMIT):
    """Enumerate compositions of the admitted vectors only, starting at identity."""
    identity = tuple(range(1, nvars + 1))
    queue = deque([identity])
    elements = {identity}
    while queue:
        current = queue.popleft()
        for vector in generators:
            image = tuple(vector[i - 1] for i in current)
            if image in elements:
                continue
            if len(elements) == limit:
                return elements, {"order": None, "lower_bound": limit + 1, "capped": True}
            elements.add(image)
            queue.append(image)
    return elements, {"order": len(elements), "lower_bound": len(elements), "capped": False}


def compare_groups(by_input, inputs):
    results = {}
    for path, arms in by_input.items():
        require(set(arms) == {"B", "R", "G"}, f"incomplete matched triple for {path}")
        nvars = inputs[path]["payload"]["nvars"]
        r, r_info = subgroup(arms["R"], nvars)
        g, g_info = subgroup(arms["G"], nvars)
        complete = not (r_info["capped"] or g_info["capped"])
        results[path] = {"R": r_info, "G": g_info, "equal": r == g if complete else None}
    return results


def summarize_record(record, payload):
    name = record["id"]
    events = record["events"]
    kinds = Counter(event["type"] for event in events)
    check = record["check"]
    require(check["verified"] and check["status"] == record["status"], name + ": verdict")
    require(check["events_checked"] == len(events), name + ": checked event count")
    require(check["permutations_checked"] == len(record["admissions"]), name + ": admissions")
    for kind, counter in (("decide", "decisions"), ("propagate", "propagations"),
                          ("conflict", "conflicts"), ("learn", "learned"), ("orbit", "orbit_clauses")):
        require(kinds[kind] == record[counter], name + ": " + counter)
    orbits = {e["id"] for e in events if e["type"] == "orbit"}
    direct = [e for e in events if e["type"] in ("propagate", "conflict") and e["clause"] in orbits]
    direct_counts = Counter(e["type"] for e in direct)
    ids = sorted({e["clause"] for e in direct})
    require(ids == check["trail_orbit_clause_ids"], name + ": directly used clause IDs")
    require(direct_counts["propagate"] == check["orbit_propagations"] and
            direct_counts["conflict"] == check["orbit_conflicts"], name + ": direct event counts")
    proof_ids = check["final_dag_orbit_ids"]
    require(len(proof_ids) == check["final_dag_orbits"] and set(proof_ids) <= orbits,
            name + ": proof orbit IDs")
    first = check["first_orbit_use"]
    result = {
        "id": name, "arm": record["arm"], "input": record["input"], "status": record["status"],
        "limit_reason": record.get("reason"), "permutations": len(record["admissions"]),
        "new_orbit_clauses": len(orbits), "conflicts": kinds["conflict"],
        "decisions": kinds["decide"], "propagations": kinds["propagate"], "learned": kinds["learn"],
        "orbit_reason_propagations": direct_counts["propagate"], "orbit_conflicts": direct_counts["conflict"],
        "direct_use_events": len(direct),
        "unique_direct_orbit_ids": ids, "final_proof_orbit_ids": proof_ids,
        "final_proof_nodes": check["final_dag_nodes"], "events_checked": len(events),
        "final_clause": check["final_clause_id"], "first_use": use_label(first),
        "first_direct_use": use_label(check["first_direct_use"]),
        "first_ancestral_use": use_label(check["first_orbit_ancestry_use"]),
        "recognizer": record["recognizer"], "first_admission": next(iter(record["admissions"]), None),
        "wall_seconds": {key: record[key] for key in
                         ("setup_wall_s", "admission_wall_s", "solver_wall_s", "check_wall_s")},
    }
    if record["status"] == "SAT":
        model = record["model"]
        satisfied = sum(bool(set(model).intersection(c)) for c in payload["clauses"])
        require(satisfied == len(payload["clauses"]), name + ": original SAT model")
        result.update(model=model, model_satisfies_clauses=satisfied)
    return result


def load_summary(records_dir):
    manifest_path = HERE / "FREEZE.json"
    manifest = read(manifest_path)
    freeze_hash = sha256(manifest_path)
    inputs, runs, controls, group_inputs = {}, [], {}, {}
    example = None
    for name in manifest["job_order"]:
        record = read(records_dir / (name + ".json"))
        require(record["id"] == name and record["freeze_sha256"] == freeze_hash, name + ": freeze")
        inp = record["input"]
        path = HERE / inp
        if inp not in inputs:
            key = path.relative_to(HERE.parents[2]).as_posix()
            digest = sha256(path)
            require(manifest["sha256"][key] == digest, name + ": input differs from freeze")
            inputs[inp] = {"sha256": digest, "payload": read(path)}
        require(record["input_sha256"] == inputs[inp]["sha256"], name + ": input differs from run")
        payload = inputs[inp]["payload"]
        if record["arm"] == "FORGED":
            require(record["status"] == "REJECTED" and record["refusal"] and
                    record["independent_refusal"] and len(record["proposed"]) == 1 and
                    not record["admissions"] and not record["events"], name + ": rejection")
            controls["forged"] = {key: record[key] for key in (
                "id", "input", "status", "proposed", "refusal", "independent_refusal")}
            controls["forged"].update(admitted_permutations=0, solver_events=0, new_orbit_clauses=0)
            continue
        run = summarize_record(record, payload)
        if name.startswith("square-"):
            controls["square"] = run
            continue
        runs.append(run)
        group_inputs.setdefault(inp, {})[run["arm"]] = [a["permutation"] for a in record["admissions"]]
        if example is None and run["arm"] == "R" and run["first_use"] is not None:
            first = record["check"]["first_orbit_use"]
            example = {"run": name, "input": inp, "first_use": describe_use(record, payload, first)}
            direct = record["check"]["first_direct_use"]
            if direct and direct != first:
                example["first_direct_use"] = describe_use(record, payload, direct)
    return {"freeze_sha256": freeze_hash, "inputs": inputs, "runs": runs,
            "controls": controls, "worked_example": example,
            "subgroup_limit": GROUP_LIMIT, "subgroups": compare_groups(group_inputs, inputs)}


def cell(use):
    return "—" if use is None else f"{use['solver_event']} (C{use['clause']})"


def action(action_event):
    kind = action_event["type"]
    if kind == "propagate":
        return f"propagate {action_event['lit']} using C{action_event['clause']}"
    if kind == "conflict":
        return f"record a conflict on C{action_event['clause']}"
    return kind


def worked_text(example):
    if example is None:
        return ["No R run had a qualifying orbit-clause use."]
    use = example["first_use"]
    source = use["source_proof"]
    proof = f"C{source['start']}"
    for pivot, cid in source["chain"]:
        proof += f", then C{cid} on pivot {pivot}"
    lines = [
        f"The first qualifying R run in the frozen order was **{example['run']}**. "
        f"At solver event {use['source_event_index']} it derived C{use['source_clause_id']} "
        f"with literals `{use['source']}` from {proof}. Permutation P{use['perm_id']} "
        f"has images `{use['permutation']}` in variable-index order. Applying it produced "
        f"C{use['orbit_clause_id']} with literals `{use['image']}` at event {use['orbit_event_index']}.",
        "",
        f"Event {use['event_index']} used the image as a {use['use']} "
        f"({use['event_type']}). Immediately beforehand its signed literals had values "
        + ", ".join(f"{lit} {truth}" for lit, truth in use["preceding_image_truth"]) + ".",
    ]
    if use["path_to_empty_clause"]:
        lines.append("Its path to the final empty clause includes "
                     + " → ".join(f"C{i}" for i in use["path_to_empty_clause"]) + ".")
    elif use["use"] == "trail":
        lines.append("The independently checked final proof contains no occurrence of this image.")
    direct = example.get("first_direct_use", use)
    if "same_trail_intervention" in direct:
        worlds = direct["same_trail_intervention"]
        lines += ["", f"On the recorded trail before event {direct['event_index']}, the full scan "
                  f"would {action(worlds['full_action'])}. Removing C{worlds['omitted_clause']} "
                  f"alone gives the next action “{action(worlds['action_without_selected_clause'])}”. "
                  "This comparison covers that single scan with all earlier assignments held fixed."]
    return lines


def markdown(summary):
    out = ["# Symmetry discovery and use in anonymous SAT inputs", "",
           "Each main input was run with ordinary learning (B), blind recognition (R), and supplied "
           "generators (G). The checks cover the saved native traces. Solver event indices start at one. "
           "Direct use means propagation with the image as its reason, or a conflict on that image. "
           "Proof use means the image occurs in the ancestry of the final empty clause.", "",
           "| Run | Verdict | Permutations | New images | All conflicts | Orbit propagations | Orbit conflicts | Distinct directly used | In final proof | First use |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in summary["runs"]:
        out.append(f"| {r['id']} | {r['status']} | {r['permutations']} | {r['new_orbit_clauses']} | "
                   f"{r['conflicts']} | {r['orbit_reason_propagations']} | {r['orbit_conflicts']} | "
                   f"{len(r['unique_direct_orbit_ids'])} | {len(r['final_proof_orbit_ids'])} | {cell(r['first_use'])} |")
    out += ["", "## Recognition work", "",
            "Search nodes and incidence visits are cumulative deterministic counts. "
            "The setup time includes interpreter startup and communication. Validation and solving were timed separately.",
            "", "| R run | Search nodes to first witness / total | Incidence visits | Complete maps checked | Stop | Setup / validation / solver (s) |",
            "|---|---:|---:|---:|---|---:|"]
    for r in summary["runs"]:
        if r["arm"] == "R":
            m, t = r["recognizer"], r["wall_seconds"]
            costs = m["witness_costs"]
            first = costs[0]["search_nodes"] if costs else "—"
            out.append(f"| {r['id']} | {first} / {m['search_nodes']} | {m['incidence_visits']} | "
                       f"{m['complete_maps_checked']} | {m['stop_reason']} | "
                       f"{t['setup_wall_s']:.4f} / {t['admission_wall_s']:.4f} / {t['solver_wall_s']:.4f} |")
    out += ["", "## Groups generated by the admitted permutations", "",
            "Each order counts distinct compositions, including the identity. The comparison uses "
            "only the admitted vectors for that input. Equal subgroups can yield different solver traces "
            "because the solver applies individual admitted vectors directly.",
            "", "| Input | Order R | Order G | Equal as sets |", "|---|---:|---:|---|"]
    for path, group in summary["subgroups"].items():
        orders = [str(group[a]["order"]) if not group[a]["capped"]
                  else f"≥ {group[a]['lower_bound']} (cap)" for a in ("R", "G")]
        equality = {True: "yes", False: "no", None: "undetermined at cap"}[group["equal"]]
        out.append(f"| `{path}` | {orders[0]} | {orders[1]} | {equality} |")
    out += ["", f"Enumeration retains at most {summary['subgroup_limit']:,} elements per arm.",
            "", "## Worked example", "", *worked_text(summary["worked_example"]), "", "## Controls", ""]
    square, forged = summary["controls"]["square"], summary["controls"]["forged"]
    if square["status"] == "SAT":
        out.append(f"The square input ({square['id']}) returned the signed model `{square['model']}`. "
                   f"It satisfies all {square['model_satisfies_clauses']} original clauses.")
    else:
        out.append(f"The square input ({square['id']}) returned **{square['status']}**.")
    out += ["", f"The admission criterion refused the forged permutation `{forged['proposed'][0]}` "
            f"with “{forged['refusal']}”. The independent checker reported “{forged['independent_refusal']}”. "
            "Zero permutations and zero orbit clauses were admitted.", "", "## Exact inputs", "",
            "Each path names a frozen input. The accompanying JSON contains its complete signed clauses.",
            "", "| Input | Variables | Clauses | SHA-256 |", "|---|---:|---:|---|"]
    for path, item in summary["inputs"].items():
        data = item["payload"]
        out.append(f"| `{path}` | {data['nvars']} | {len(data['clauses'])} | `{item['sha256']}` |")
    out += ["", f"Freeze manifest SHA-256 `{summary['freeze_sha256']}`.", ""]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", "--results", dest="records", type=Path, default=HERE / "results")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    summary = load_summary(args.records)
    report = markdown(summary)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    (args.out / "RESULTS.md").write_text(report, encoding="utf8")


if __name__ == "__main__":
    main()
