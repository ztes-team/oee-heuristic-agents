"""S1 induction of an executable relation vocabulary, followed by schema fitting and transfer.

Set PYTHONPATH to the parent of the original pinned ZTES package. Source and target
receive separate specifications and independent stores. The target's S1 library
contains only routines reachable from the interpreter, instantiator and map checker.
The native solver consumes the admitted maps; its supplied prefix is rechecked
offline by the same recorded-witness procedure as in the earlier study.
"""
import ast
from pathlib import Path
import sys

from ztes.substrate import events
from ztes.substrate.store import MemoryStore

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "schema-transfer"
if str(PREVIOUS) not in sys.path:
    sys.path.append(str(PREVIOUS))
import runtime_ztes as base


def _library(roots, forbidden=()):
    """Include reachable S1 function definitions in reference-file order, including helpers."""
    functions = {}
    for path in (HERE / "meta_rules.py", HERE / "schema_rules.py", PREVIOUS / "record_rules.py"):
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if not isinstance(node, ast.FunctionDef):
                raise ValueError(f"Only top-level functions belong in the S1 rule source: {path}")
            if node.name in functions:
                raise ValueError("Duplicate S1 function " + node.name)
            functions[node.name] = (node, "".join(lines[node.lineno - 1:node.end_lineno]))
    pending = list(roots)
    kept = set()
    while pending:
        name = pending.pop()
        if name not in kept:
            kept.add(name)
            node, _ = functions[name]
            dependencies = {a.id for a in ast.walk(node) if isinstance(a, ast.Name) and a.id in functions}
            pending.extend(sorted(dependencies - kept))
    if kept.intersection(forbidden):
        raise ValueError("Target installation would include an induction routine")
    return "\n\n".join(source.rstrip() for name, (_, source) in functions.items() if name in kept) + "\n"


def _install(definitions, bindings, library):
    specs = base._specs(definitions, bindings, library)
    z0 = specs.run(MemoryStore(), log=base._quiet, plan=[{"phase": 1}, {"phase": 2}])
    if len(z0.prefix()) != 1 + 2 * len(definitions):
        raise RuntimeError("ZTES refused at least one system specification")
    return z0


def _binding(name):
    return {"from": name, "select": "last", "type": "json", "default": None}


def prepare_source(supplied=False):
    # Keep the source facility the same in both arms. Only the mode of the
    # language proposal differs. Both proposals must pass the same criterion.
    library = _library(["build_language", "valid_language", "fit_schema", "validates_schema"])
    discover = None if supplied else "build_language(f['clauses'], f['nvars'])"
    return _install({
        "formula": base.FORMULA,
        "language": ([] if supplied else ["f"], discover, ["f"], "valid_language(f['clauses'], f['nvars'], w)"),
        "schema": (["f", "lang"], "fit_schema(f['clauses'], f['nvars'], lang) if lang is not None else None",
                   ["f", "lang"], "lang is not None and validates_schema(f['clauses'], f['nvars'], lang, w)"),
    }, {"f": base.FORMULA_BINDING, "lang": _binding("language")}, library)


def prepare_target():
    # The denylist is checked transitively. Targets can execute portable programs
    # but cannot silently re-fit a missing schema or re-discover a missing language.
    library = _library(["instantiate_maps", "admissible_maps"], ("build_language", "fit_schema"))
    return _install({
        "formula": base.FORMULA,
        "source-knowledge": ([], None, [], "len(w['schema_address']) == 64 and len(w['language_address']) == 64"
                             " and w['schema'] is not None and w['language'] is not None"),
        "instantiate": (["f", "source"],
                        "instantiate_maps(f['clauses'], f['nvars'], source['language'], source['schema']) if source is not None else None",
                        ["f"], "admissible_maps(f['clauses'], f['nvars'], w[0])"),
    }, {"f": base.FORMULA_BINDING, "source": _binding("source-knowledge")}, library)


def ingest_source(z0, clauses, nvars):
    base._execute(z0, "formula", {"clauses": clauses, "nvars": nvars})


def _propose(z0, name, value=None):
    status, proposal = z0.execute(name, value)
    if status == "admitted":
        return {"value": proposal, "address": events.addr(z0.prefix()[-1]), "status": status}
    if status in ("Not Yet", "false"):
        return {"value": None, "address": None, "status": status}
    raise ValueError(f"Missing ZTES specification for {name}: {status}")


def induce_language(z0, given=None):
    return _propose(z0, "language", given)


def induce_schema(z0):
    return _propose(z0, "schema")


def capture_source(z0):
    record = list(z0.prefix())
    exported = {"record": record, "language": None, "schema": None, "language_address": None, "schema_address": None}
    for event in record:
        name = event["coord"].get("abstraction")
        if event["coord"]["kind"] == "exec" and name in ("language", "schema"):
            if exported[name] is not None:
                raise ValueError("Duplicate admission for " + name)
            exported[name] = event["payload"]
            exported[name + "_address"] = events.addr(event)
    return exported


def _source_pair(trained):
    # Inspect only the two admitted knowledge events and their exported payloads.
    # No source clause or variable is installed on, or read by, the target machine.
    pair = trained["record"][-2:]
    if len(pair) != 2:
        raise ValueError("Missing source knowledge")
    packet = {}
    for event, name in zip(pair, ("language", "schema")):
        address = events.addr(event)
        if (event["coord"].get("abstraction") != name or event["coord"]["kind"] != "exec"
                or trained[name + "_address"] != address or trained[name] != event["payload"]):
            raise ValueError("Source knowledge mismatch for " + name)
        packet[name] = event["payload"]
        packet[name + "_address"] = address
    if pair[1]["coord"]["prev"] != packet["language_address"]:
        raise ValueError("Schema and language came from different source prefixes")
    return packet


def apply_target(z0, clauses, nvars, trained):
    packet = _source_pair(trained)
    base._execute(z0, "source-knowledge", packet)
    base._execute(z0, "formula", {"clauses": clauses, "nvars": nvars})
    maps, metrics = base._execute(z0, "instantiate")
    record = list(z0.prefix())
    return {"record": record, "maps": maps, "metrics": metrics, "address": events.addr(record[-1]),
            "source_address": packet["schema_address"], "language_address": packet["language_address"]}


def _actions(record):
    return [event for event in record if event["coord"]["kind"] == "exec"]


def verify_source(trained):
    record = trained["record"]
    base._replay(record)
    actions = _actions(record)
    expected = ["formula"]
    for name in ("language", "schema"):
        if trained[name] is not None:
            expected.append(name)
        elif trained[name + "_address"] is not None:
            raise ValueError("An unadmitted payload carries an address")
    if trained["schema"] is not None and trained["language"] is None:
        raise ValueError("A source schema has no source language")
    if [e["coord"]["abstraction"] for e in actions] != expected:
        raise ValueError("Unexpected source execution order")
    for e in actions[1:]:
        name = e["coord"]["abstraction"]
        if trained[name] != e["payload"] or trained[name + "_address"] != events.addr(e):
            raise ValueError("Source record disagrees with exported " + name)
    mode = next(e["payload"].get("boundary", False) for e in record if e["coord"]["kind"] == "spec"
                and e["coord"]["abstraction"] == "language" and e["coord"]["role"] == "ontology")
    return {"record_events": len(record), "replay_errors": [], "schema_address": trained["schema_address"],
            "language_address": trained["language_address"], "language_supplied": mode}


def verify_target(transferred, trained):
    record = transferred["record"]
    base._replay(record)
    actions = _actions(record)
    if [e["coord"]["abstraction"] for e in actions] != ["source-knowledge", "formula", "instantiate"]:
        raise ValueError("Unexpected target execution order")
    source = _source_pair(trained)
    if (actions[0]["payload"] != source or transferred["language_address"] != source["language_address"]
            or transferred["source_address"] != source["schema_address"]
            or transferred["address"] != events.addr(actions[-1])
            or actions[-1]["payload"] != [transferred["maps"], transferred["metrics"]]):
        raise ValueError("Target record disagrees with its origin or exported maps")
    return {"record_events": len(record), "replay_errors": [], "maps": len(transferred["maps"]),
            "target_address": transferred["address"], "source_address": source["schema_address"],
            "language_address": source["language_address"]}


def verify_use(transferred, solved):
    checked = base.verify_use(transferred, solved)
    checked["language_address"] = transferred["language_address"]
    return checked

