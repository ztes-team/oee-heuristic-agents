"""Run the two deterministic worked-example conditions on the real local ZTES kernel.

Set ZTES_SOURCE to a compatible checkout or place ztes-replay-lab beside this folder.
The kernel executes recorded specification bodies. The host supplies checked input
observations and the schedule, then verifies the resulting chains without a model.
"""
import hashlib
import inspect
import json
import os
import sys
from pathlib import Path

import reference as ref

ROOT = Path(__file__).resolve().parent
KERNEL = Path(os.environ.get("ZTES_SOURCE", ROOT.parent / "ztes-replay-lab")).resolve()
sys.path.insert(0, str(KERNEL))
from ztes.model.validation import problems
from ztes.service import AbstractionService
from ztes.substrate import events, lookups, replay
from ztes.substrate.store import MemoryStore
from ztes.substrate.z0 import ADMITTED, Z0


ROW = {"record": {"id":"text", "pred":"text", "succ":"text", "arrival":"integer",
                  "deadline":"integer", "slack":"integer", "incoming":"integer", "outgoing":"integer"}}
FIELDS = {"record": {k:"integer" for k in ("slack", "incoming", "outgoing")}}
BEFORE = {"record": {"tour":"text", "length":"integer", "anchor":"text",
                     "features":FIELDS, "city_rows":{"list":ROW}}}
TRIAL = {"record": {"candidate":"text", "candidate_length":"integer", "feasible":"boolean",
                    "violated_windows":{"list":"text"}, "accepted":"boolean", "after":"text",
                    "after_length":"integer", "gain":"integer"}}
OBSERVATION = {"record": {"id":"text", "before":BEFORE}}
PAIRED = {"record": {**OBSERVATION["record"], "trials":{"record":{"LEFT":TRIAL,"RIGHT":TRIAL}}}}
MOVE = {"record": {"state":"text", "move":"text"}}


# Below are pure functions of their arguments. The invoked subset is copied as
# source into each native specification, so that full replay can re-execute it.
def edge(u, v, m):
    labels = m["vertices"]
    return m["cost"][(labels.index(v) - labels.index(u)) % len(labels)]


def before(tour, m):
    rows = []
    route = "0" + tour + "0"
    total = 0
    for i in range(1, len(route)-1):
        a, b, c = route[i-1], route[i], route[i+1]
        inc, out = edge(a, b, m), edge(b, c, m)
        total += inc
        deadline = m["deadlines"][b]
        rows.append({"id": b, "pred": a, "succ": c, "arrival": total, "deadline": deadline,
                     "slack": deadline-total, "incoming": inc, "outgoing": out})
    anchor = min((r["slack"], r["id"]) for r in rows)[1]
    features = {k: r[k] for r in rows for k in ["slack", "incoming", "outgoing"] if r["id"] == anchor}
    return {"tour": tour, "length": total+edge(tour[-1], "0", m),
            "anchor": anchor, "features": features, "city_rows": rows}


def trial(s, move, m):
    tour = s["tour"]
    i = tour.index(s["anchor"])
    j = i - 1 if move == "LEFT" else i + 1
    path = [c for c in tour]
    path[i], path[j] = path[j], path[i]
    candidate = before("".join(path), m)
    bad = [r["id"] for r in candidate["city_rows"] if r["slack"] < 0]
    good = not bad and candidate["length"] < s["length"]
    after = candidate if good else s
    return {"candidate": candidate["tour"], "candidate_length": candidate["length"],
            "feasible": not bad, "violated_windows": bad, "accepted": good,
            "after": after["tour"], "after_length": after["length"], "gain": s["length"]-after["length"]}


def check_state(o, m):
    if not o or not o.get("before"):
        return False
    s = o["before"]
    route = s.get("tour", "")
    if sorted(route) != sorted(m["deadlines"]):
        return False
    expected = before(route, m)
    return (s == expected and route[0] != s["anchor"] and route[-1] != s["anchor"]
            and all(r["slack"] >= 0 for r in s["city_rows"]))


def check_paired(o, m):
    if not check_state(o, m):
        return False
    return o.get("trials") == {move: trial(o["before"], move, m) for move in ["LEFT", "RIGHT"]}


def choose(rule, features):
    if rule["op"] == "constant":
        return rule["move"]
    return rule["then"] if features[rule["lhs"]] > features[rule["rhs"]] else rule["else"]


def score(rule, rows):
    return sum(row["trials"][choose(rule, row["before"]["features"])]["gain"] for row in rows)


def primitives(fields):
    return ([{"op": "constant", "move": move} for move in ["LEFT", "RIGHT"]]
            + [{"op": "if_gt", "lhs": a, "rhs": b, "then": "RIGHT", "else": "LEFT"}
               for a in fields for b in fields if a != b])


def synthesize(p):
    canonical = primitives(p["charter"]["grammar"]["field_order"])
    order = canonical
    if p["hint"] is not None:
        pair = set(p["hint"]["fields"])
        first = [r for r in canonical[2:] if {r["lhs"], r["rhs"]} == pair]
        order = canonical[:2] + first + [r for r in canonical[2:] if r not in first]
    scored = [{"body": r, "total_gain": score(r, p["events"])} for r in order]
    index = min((-scored[i]["total_gain"], canonical.index(scored[i]["body"]), i)
                for i in range(len(scored)))[2]
    return {"body": scored[index]["body"], "total_gain": scored[index]["total_gain"],
            "candidate_scores": scored, "cited_events": [e["id"] for e in p["events"]],
            "first_winner_position": index+1}


def version_spec(template, body):
    compiled = template.copy()
    compiled["constants"] = {"RULE": body}
    return compiled


def validate_authority(proposal, packet, validation, change, template):
    if not proposal or not packet or not validation or len(validation) != 2:
        return False
    rule = proposal["body"]
    parent = packet["parent"]["body"]
    return (rule in primitives(packet["charter"]["grammar"]["field_order"])
            and score(rule, packet["events"]) > score(parent, packet["events"])
            and score(rule, validation) > score(parent, validation)
            and change["evidence"] == [r["id"] for r in validation]
            and change["specs"] == [version_spec(template, rule)])


def library(*fns):
    return "\n\n".join(inspect.getsource(fn).strip() for fn in fns)


def binding(name, source, select="last"):
    return {name: {"from": source, "select": select, **({"default": {}} if select == "last" else {})}}


def spec(name, role, body, context=None, constants=None, lib="", output="json", version=1):
    s = {"abstraction": name, "role": role, "version": version, "inputs": {"context": context or {}}}
    if role == "criterion":
        s.update(returns="boolean", total=True)
        s["inputs"]["candidate"] = {"name": "candidate", "type": output}
    else:
        s.update(partial=True, returns=output, criterion="pending")
    if body is None:
        s["boundary"] = True
    else:
        s["body"] = {"result": body}
    if constants:
        s["constants"] = constants
    if lib:
        s["library"] = lib
    return s


def run(hinted):
    names = ("development", "packet", "synth", "validation", "judge", "activate", "state", "repair", "outcome")
    store = MemoryStore()
    z = Z0(store, {x: AbstractionService(store, x) for x in names})
    model = {"M": {"vertices": ref.VERTICES, "cost": list(ref.ARC_BY_OFFSET), "deadlines": ref.DEADLINE}}
    state_lib = library(edge, before, trial, check_state, check_paired)
    learn_lib = library(choose, score, primitives, synthesize)
    comparison = library(choose, score, primitives, version_spec, validate_authority)
    schema = ref.make_packet(hinted)
    context = binding("rows", "development", "all")
    packet = binding("p", "packet")
    proposal = binding("q", "synth")
    val = binding("v", "validation", "all")
    state = binding("s", "state")
    move = binding("r", "repair")
    carries = {"record": {"evidence": {"list": "text"}, "specs": {"list": "specification"}}}

    def install(crit, ontology):
        assert not problems(crit), problems(crit)
        assert z.admit_criterion(crit) == ADMITTED
        ontology["criterion"] = events.addr(crit)
        assert not problems(ontology), problems(ontology)
        assert z.admit_ontology(ontology) == ADMITTED
        return ontology

    def do(name, occurrence=None):
        status, value = z.execute(name, occurrence=occurrence)
        assert status == ADMITTED, (name, status, value)
        return value

    def install_observations(name, ids):
        previous = binding("seen", name, "all")
        install(spec(name, "criterion", "len(seen)<len(IDS) and candidate.get('id')==IDS[len(seen)] and check_paired(candidate,M)",
                     previous, {**model, "IDS": ids}, state_lib, output=PAIRED),
                spec(name, "ontology", None, output=PAIRED))

    install_observations("development", [k for k, _ in ref.LEARNING])
    install_observations("validation", [k for k, _ in ref.VALIDATION])
    fixed = {k:v for k,v in schema.items() if k not in ("events", "current_state")}
    packet_body = "{**FIXED, 'events':rows, 'current_state':rows[-1]['before']}"
    install(spec("packet", "criterion", "len(rows)==4 and candidate=="+packet_body, context, {"FIXED":fixed}),
            spec("packet", "ontology", packet_body+" if len(rows)==4 else None", context, {"FIXED":fixed}))
    install(spec("synth", "criterion", "p and candidate['body'] in primitives(p['charter']['grammar']['field_order']) and candidate['total_gain']==score(candidate['body'],p['events']) and candidate['cited_events']==[e['id'] for e in p['events']] if p else False",
                 packet, lib=library(choose, score, primitives)),
            spec("synth", "ontology", "synthesize(p) if p else None", packet, lib=learn_lib))
    # The paired validation trials first enter the prefix after the proposal.
    vc = {**val, **packet, **proposal}
    verdict = "{'parent':score(p['parent']['body'],v), 'child':score(q['body'],v), 'evidence':[e['id'] for e in v]}"
    install(spec("judge", "criterion", "candidate=="+verdict+" if len(v)==2 and q and p else False", vc,
                 lib=library(choose, score)),
            spec("judge", "ontology", verdict+" if len(v)==2 and q and p else None", vc, lib=library(choose, score)))
    install(spec("state", "criterion", "check_state(candidate,M)", constants=model, lib=state_lib,
                 output=OBSERVATION), spec("state", "ontology", None, output=OBSERVATION))
    action_expression = "{'state':s['id'],'move':choose(RULE,s['before']['features'])} if s else None"
    baseline = install(spec("repair", "criterion",
                           "candidate['state']==s['id'] and candidate['move'] in ['LEFT','RIGHT'] if s else False",
                           state, output=MOVE),
                       spec("repair", "ontology", action_expression, state, {"RULE":ref.PARENT},
                            library(choose), output=MOVE))
    template = {**baseline, "version":2, "constants":{}}
    ac = {**vc, **binding("j", "judge")}
    install(spec("activate", "criterion", "j.get('child',0)>j.get('parent',0) and validate_authority(q,p,v,candidate,TEMPLATE)",
                 ac, {"TEMPLATE":template}, comparison, output=carries),
            spec("activate", "ontology", "{'evidence':j['evidence'],'specs':[version_spec(TEMPLATE,q['body'])]} if j and j['child']>j['parent'] else None",
                 ac, {"TEMPLATE":template}, library(version_spec), output=carries))
    oc = {**state, **move}
    result_expr = "{'id':s['id'],'parent':trial(s['before'],PARENT_MOVE,M),'active':trial(s['before'],r['move'],M),'move':r['move']}"
    install(spec("outcome", "criterion", "candidate=="+result_expr+" if s and r.get('state')==s['id'] else False",
                 oc, {**model,"PARENT_MOVE":"LEFT"}, state_lib),
            spec("outcome", "ontology", result_expr+" if s and r.get('state')==s['id'] else None",
                 oc, {**model,"PARENT_MOVE":"LEFT"}, state_lib))
    for key, tour in ref.LEARNING:
        do("development", ref.evaluated_state(key, tour))
    assert do("packet") == schema
    learned = do("synth")
    assert learned == ref.synthesize(schema)
    for key, tour in ref.VALIDATION:
        do("validation", ref.evaluated_state(key, tour))
    verdict_result = do("judge")
    do("activate")
    uses = []
    for key, tour in ref.USE:
        do("state", {"id":key,"before":ref.current_state(tour)})
        do("repair")
        uses.append(do("outcome"))
    record = list(z.prefix())
    assert not replay.verify(record)
    active = lookups.active(z.prefix(), "repair", "ontology")
    assert lookups.load(z.prefix(), active)["constants"]["RULE"] == learned["body"]
    assert lookups.active(z.prefix(), "repair", "criterion") == baseline["criterion"]
    return record, {"full_replay_errors":[], "events":len(record), "final_event_sha256":events.addr(record[-1]),
                    "proposal":learned, "validation":verdict_result, "repair_ontology_v1":events.addr(baseline),
                    "repair_ontology_v2":active, "unchanged_repair_criterion":baseline["criterion"],
                    "uses":uses, "execution_coordinates":[{**e["coord"],"address":events.addr(e)}
                         for e in record if e["coord"]["kind"]=="exec"]}


def main():
    report = {}
    for h, label in [(False,"without-hint"), (True,"with-hint")]:
        record, report[label] = run(h)
        (ROOT / ("native-"+label+".jsonl")).write_bytes(
            b"".join((json.dumps(e,sort_keys=True,separators=(",",":"))+"\n").encode() for e in record))
    sources = sorted((KERNEL / "ztes").rglob("*.py"))
    values = {p.relative_to(KERNEL).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    report["kernel_python_sources_sha256"] = hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()
    (ROOT / "native-summary.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print([(label, v["events"], v["validation"]) for label,v in report.items() if isinstance(v,dict)])


if __name__ == "__main__":
    main()
