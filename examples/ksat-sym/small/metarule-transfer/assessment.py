"""Independent finite semantic audit and verification of every held-out endpoint."""
from collections import Counter
import hashlib
import json

from ztes.model.language import SAFE, library
from study_meta import ARMS, CASES, HERE, STAGES, canonical, read, load_frozen_input
from meter import verify_trace
import runtime
import grammar_audit


def partitions(values):
    if not values:
        yield []
        return
    head, *tail = values
    for p in partitions(tail):
        yield [[head], *p]
        for i in range(len(p)):
            yield p[:i] + [[head, *p[i]]] + p[i+1:]


def proper_masks(n):
    """Independent reference enumerates set partitions; never called by induction."""
    masks = set()
    for part in partitions(list(range(n))):
        if not 1 < len(part) < n:
            continue
        masks.add(sum(1 << (i*n+j) for block in part for i in block for j in block))
    return masks


def all_relations(accepts, policy):
    book = {}
    first_error = {}
    total = 0
    for n in (1, 2, 3, 4):
        correct = proper_masks(n)
        counts = {name: 0 for name in ("tp", "tn", "fp", "fn")}
        rows = [[j+1 for j in range(n) if k & (1<<j)] for k in range(1<<n)]
        for mask in range(1 << (n*n)):
            matrix = [rows[(mask >> (n*i)) & ((1<<n)-1)] for i in range(n)]
            pred = bool(accepts(matrix, policy))
            actual = mask in correct
            key = ("tp" if actual else "fp") if pred else ("fn" if actual else "tn")
            counts[key] += 1
            if key in ("fp", "fn") and key not in first_error:
                first_error[key] = {"n": n, "rows_one_based": matrix}
        book[str(n)] = counts
        total += sum(counts.values())
    return {"relations_tested": total, "by_size": book, "first_counterexample": first_error}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def payload(record, name):
    return [e["payload"] for e in record if e["coord"]["kind"]=="exec" and e["coord"]["abstraction"]==name]


def rules():
    # Use the real S1 namespace, but expose offline probes without recording their work as online work.
    code = "\n".join((HERE / name).read_text(encoding="utf-8") for name in ("grammar.py","policy_rules.py"))
    return library(code, SAFE)


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def analyze(folder):
    fns = rules()
    summary = {"unit":"executed CPython 3.12 instructions", "sources":{}, "targets":{}, "folds":{}, "paired":{},
               "semantic_audits":{}, "engineering_fixtures":grammar_audit.fixtures(fns)}
    signatures = {}
    for arm, modes in ARMS.items():
        loc = folder / arm
        for s in CASES:
            row = read(loc / (s+"-source.json"))
            trained = read(loc / (s+"-training.json.gz"))
            formula, sha = load_frozen_input(CASES[s])
            require(runtime.verify_source(trained) == row["verified"], "source replay")
            require(row["input_sha256"] == sha and payload(trained["record"],"formula")==[formula], "source input")
            require(all(trained[k]==row["objects"][k] for k in STAGES), "source objects")
            w = row["work"]
            require(w["source_online"] == sum(w[k] for k in (*STAGES,"source_export","source_ingest"))
                    and w["source_cold"] == w["source_setup"] + w["source_online"], "source cost")
            key = arm+":"+s
            summary["sources"][key] = row
            if arm == "learn_both":
                row["grammar_audit"] = grammar_audit.diagnostics(fns, formula["clauses"],formula["nvars"],trained)
                if trained["policy"] is not None:
                    ph = digest(trained["policy"])
                    if ph not in summary["semantic_audits"]:
                        summary["semantic_audits"][ph] = all_relations(fns["accepts_policy"],trained["policy"])
                    row["policy_id"] = ph
                    row["training_report"] = fns["training_report"](formula["clauses"],formula["nvars"],trained["grammar"],trained["policy"])
            else:
                require(row["objects"]==summary["sources"]["learn_both:"+s]["objects"],"mismatched supplied programs")
            hits = []
            for t in CASES:
                if t==s:
                    continue
                pair=s+"_to_"+t
                sub=arm+":"+pair
                dst=read(loc / (pair+".json"))
                formula2,sha2=load_frozen_input(CASES[t])
                require((dst["source"],dst["target"],dst["target_sha256"])==(s,t,sha2),"held-out target")
                summary["targets"][sub]=dst
                if trained["schema"] is None:
                    require(dst["status"]=="no_source_schema" and dst["work"]["pair_cold"] is None,"source censor")
                    continue
                tr=read(loc / (pair+"-target.json.gz"))
                trace=read(loc / (pair+"-solver.json.gz"))
                witness=read(loc / (pair+"-witness.json.gz"))
                require(runtime.verify_target(tr,trained)==dst["verified"] and payload(tr["record"],"formula")==[formula2],"target origin or replay")
                maps=tr["maps"]
                require(maps==[a["permutation"] for a in trace["admissions"]],"solver map batch")
                proof,first=verify_trace(formula2,maps,trace["events"])
                require(trace["check"]==proof and first==dst["first_direct"]==trace["first_direct"],"proof, stop or counterfactual")
                require(runtime.verify_use(tr,trace)==witness,"extended first-use ZTES replay")
                signatures[sub]=digest([maps,trace["events"]])
                if arm=="learn_both":
                    dst["frozen_grammar_on_target"] = grammar_audit.diagnostics(fns,formula2["clauses"],formula2["nvars"],trained)
                if first is None:
                    require(dst["work"]["pair_cold"] is None,"censored first use")
                    continue
                costs=dst["work"]
                require(trace["prefix"][-1]==first["event"] and len(trace["prefix"])==first["event_index"],"action")
                require(costs["solver_to_first_direct"]==trace["solver_event_offsets"][first["event_index"]-1],"meter boundary")
                online=costs["application"] + costs["admission"] + costs["solver_to_first_direct"]
                require(costs["target_online"]==online and costs["pair_online"]==w["source_online"]+online and
                        costs["pair_cold"]==w["source_cold"]+costs["target_setup"]+online,"target costs")
                hits.append(costs)
            summary["folds"][key]={"reached":len(hits),
                "one_source_three_cold":w["source_cold"]+sum(h["target_cold"] for h in hits) if len(hits)==3 else None,
                "one_source_three_online":w["source_online"]+sum(h["target_online"] for h in hits) if len(hits)==3 else None}
    for s in CASES:
        for t in CASES:
            if t==s:
                continue
            pair=s+"_to_"+t
            rows=[summary["targets"][a+":"+pair] for a in ARMS]
            costs=[r["work"] for r in rows]
            match = all(r["status"]=="used" for r in rows)
            entry={"same_maps_and_trace_across_arms":len({signatures.get(a+":"+pair) for a in ARMS})==1 if match else None,
                   "all_arms_reached":match}
            if match:
                for k in ("grammar","policy","pair_online","pair_cold"):
                    both, known_g, known_p, known_both = [x[k] for x in costs]
                    entry[k]={"grammar_extra_with_learned_policy":both-known_g,
                        "policy_extra_with_learned_grammar":both-known_p, "both_extra":both-known_both,
                        "interaction":both-known_g-known_p+known_both}
                prev=read(HERE.parent/"language-transfer"/"results"/"discover"/(pair+"-solver.json.gz"))
                entry["same_maps_and_trace_as_previous_study"]=digest([[a["permutation"] for a in prev["admissions"]],prev["events"]])==signatures["learn_both:"+pair]
            summary["paired"][pair]=entry
    return summary
