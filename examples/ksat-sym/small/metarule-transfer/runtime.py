"""Event chain for induction, transfer and independently checked use of an induced metalanguage."""
import ast
from pathlib import Path
import sys

from ztes.substrate import events

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
PREVIOUS = SMALL / "language-transfer"
sys.path.append(str(PREVIOUS))
import machine as previous

base = previous.base
STAGES = ("grammar", "policy", "vocab", "schema")


def library(roots, forbidden=()):
    """Record only function definitions transitively reachable from the named S1 roots."""
    functions = {}
    for path in (HERE / "grammar.py", HERE / "policy_rules.py", PREVIOUS / "schema_rules.py",
                 SMALL / "schema-transfer" / "record_rules.py"):
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if not isinstance(node, ast.FunctionDef) or node.name in functions:
                raise ValueError(f"Unexpected or duplicate S1 definition in {path}")
            functions[node.name] = (node, "".join(lines[node.lineno - 1:node.end_lineno]))
    pending = list(roots)
    reached = set()
    while pending:
        name = pending.pop()
        if name in reached:
            continue
        reached.add(name)
        node, _ = functions[name]
        children = {part.id for part in ast.walk(node) if isinstance(part, ast.Name) and part.id in functions}
        pending.extend(sorted(children - reached))
    if reached.intersection(forbidden):
        raise ValueError("The target interpreter calls forbidden induction code")
    return "\n\n".join(code.rstrip() for name, (_, code) in functions.items() if name in reached) + "\n"


def prepare_source(supplied_grammar=False, supplied_policy=False):
    """Install the same S1 facility; the two factor switches affect only proposal ontologies."""
    code = library(["fit_grammar", "valid_grammar", "fit_policy", "valid_policy", "select_vocab",
                    "valid_vocab", "fit_schema", "validates_schema"])
    data = "f['clauses'], f['nvars']"
    language = "{'grammar':g, 'policy':p, 'vocab':v}"
    grammar_proposal = None if supplied_grammar else f"fit_grammar({data})"
    policy_proposal = None if supplied_policy else f"fit_policy({data},g) if g is not None else None"
    return previous._install({
        "formula": base.FORMULA,
        "grammar": ([] if supplied_grammar else ["f"], grammar_proposal, ["f"], f"valid_grammar({data},w)"),
        "policy": ([] if supplied_policy else ["f", "g"], policy_proposal, ["f", "g"],
                   f"g is not None and valid_policy({data},g,w)"),
        "vocab": (["f", "g", "p"], f"select_vocab({data},g,p) if p is not None and g is not None else None",
                  ["f", "g", "p"], f"p is not None and g is not None and valid_vocab({data},g,p,w)"),
        "schema": (["f", "g", "p", "v"], f"fit_schema({data},{language}) if v is not None else None",
                   ["f", "g", "p", "v"], f"v is not None and validates_schema({data},{language},w)"),
    }, {"f": base.FORMULA_BINDING, "g": previous._binding("grammar"),
        "p": previous._binding("policy"), "v": previous._binding("vocab")}, code)


def prepare_target():
    code = library(["instantiate_maps", "admissible_maps"], ("fit_grammar", "fit_policy", "select_vocab", "fit_schema"))
    language = "{'grammar':s['grammar'], 'policy':s['policy'], 'vocab':s['vocab']}"
    fields = " and ".join(f"w['{k}'] is not None and len(w['{k}_address']) == 64" for k in STAGES)
    return previous._install({
        "formula": base.FORMULA, "source-knowledge": ([], None, [], fields),
        "instantiate": (["f", "s"],
                        f"instantiate_maps(f['clauses'], f['nvars'], {language}, s['schema']) if s is not None else None",
                        ["f"], "admissible_maps(f['clauses'], f['nvars'], w[0])"),
    }, {"f": base.FORMULA_BINDING, "s": previous._binding("source-knowledge")}, code)


def ingest_source(z0, clauses, nvars):
    previous.ingest_source(z0, clauses, nvars)


def step(z0, name, given=None):
    if name not in STAGES:
        raise ValueError("Unknown source artifact " + name)
    return previous._propose(z0, name, given)


def capture_source(z0):
    record = list(z0.prefix())
    knowledge = {"record": record}
    for name in STAGES:
        knowledge[name] = None
        knowledge[name + "_address"] = None
    for event in previous._actions(record):
        name = event["coord"]["abstraction"]
        if name in STAGES:
            if knowledge[name] is not None:
                raise ValueError("Duplicate " + name)
            knowledge[name] = event["payload"]
            knowledge[name + "_address"] = events.addr(event)
    return knowledge


def source_packet(trained):
    """Pay for checking the chain of four source declarations; only those values cross the boundary."""
    tail = trained["record"][-len(STAGES):]
    if len(tail) != len(STAGES):
        raise ValueError("Incomplete source chain")
    packet = {}
    previous_address = None
    for name, event in zip(STAGES, tail):
        address = events.addr(event)
        if (event["coord"]["kind"] != "exec" or event["coord"]["abstraction"] != name
                or trained[name] != event["payload"] or trained[name + "_address"] != address
                or (previous_address is not None and event["coord"]["prev"] != previous_address)):
            raise ValueError("Invalid source origin for " + name)
        packet[name] = event["payload"]
        packet[name + "_address"] = address
        previous_address = address
    return packet


def apply_target(z0, clauses, nvars, trained):
    packet = source_packet(trained)
    base._execute(z0, "source-knowledge", packet)
    previous.ingest_source(z0, clauses, nvars)
    maps, metrics = base._execute(z0, "instantiate")
    record = list(z0.prefix())
    return {"record": record, "maps": maps, "metrics": metrics,
            "addresses": {k: packet[k + "_address"] for k in STAGES},
            "source_address": packet["schema_address"], "address": events.addr(record[-1])}


def verify_source(trained):
    record = trained["record"]
    base._replay(record)
    actions = previous._actions(record)
    count = len(actions) - 1
    if (not 0 <= count <= len(STAGES)
            or [e["coord"]["abstraction"] for e in actions] != ["formula", *STAGES[:count]]):
        raise ValueError("Unexpected source admission order")
    for i, name in enumerate(STAGES):
        value = actions[i + 1]["payload"] if i < count else None
        address = events.addr(actions[i + 1]) if i < count else None
        if trained[name] != value or trained[name + "_address"] != address:
            raise ValueError("Export differs from checked source for " + name)
    modes = {name + "_supplied": next(e["payload"].get("boundary", False) for e in record
                                      if e["coord"]["kind"] == "spec" and e["coord"]["abstraction"] == name
                                      and e["coord"]["role"] == "ontology")
             for name in ("grammar", "policy")}
    return {"replay_errors": [], "record_events": len(record), **modes,
            "addresses": {k: trained[k + "_address"] for k in STAGES}}


def verify_target(applied, trained):
    record = applied["record"]
    base._replay(record)
    acts = previous._actions(record)
    if [e["coord"]["abstraction"] for e in acts] != ["source-knowledge", "formula", "instantiate"]:
        raise ValueError("Unexpected target admission order")
    source = source_packet(trained)
    addresses = {k: source[k + "_address"] for k in STAGES}
    if (acts[0]["payload"] != source or applied["addresses"] != addresses
            or applied["source_address"] != addresses["schema"]
            or applied["address"] != events.addr(acts[-1]) or acts[-1]["payload"] != [applied["maps"], applied["metrics"]]):
        raise ValueError("Target origin or map batch differs from the record")
    return {"replay_errors": [], "record_events": len(record), "maps": len(applied["maps"]),
            "target_address": applied["address"], "addresses": addresses}


def verify_use(applied, solved):
    if solved["first_direct"] is None:
        if solved["prefix"]:
            raise ValueError("Unexpected direct-use prefix")
        return None
    witness = base.verify_use(applied, solved)
    witness["addresses"] = applied["addresses"]
    return witness
