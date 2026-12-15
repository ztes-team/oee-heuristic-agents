"""Run the discovery and transfer ontologies in the pinned ZTES reference runtime.

Set PYTHONPATH to the parent of the pinned ztes package (see ../ztes_witness.py).
Prepare one fresh machine per trial. Its specifications contain no input CNF.
Only the learned rule and the address of its admission cross the training boundary.
The target solver is native. verify_use later extends the target record with its
supplied action prefix and re-derives the direct-use witness in ZTES.
"""
from pathlib import Path
import sys

from ztes.substrate import events, lookups
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read
from ztes.substrate.z0 import Z0
from ztes.system.system import System

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
sys.path.insert(0, str(SMALL))
from ztes_witness import PACKAGE_HASH, PIN, package_digest


def check_package():
    if package_digest() != PACKAGE_HASH:
        raise RuntimeError(f"ZTES sources differ from {PIN}")


def _quiet(*args):
    pass


def _specs(definitions, bindings, library):
    specs = {}
    for name, (inputs, proposal, criterion, test) in definitions.items():
        ontology = {"inputs": {"context": inputs}, "returns": "json"}
        if proposal is None:
            ontology["boundary"] = True
        else:
            ontology["body"] = {"result": proposal}
        specs[name + "/ontology.v1"] = ontology
        specs[name + "/criterion.v1"] = {
            "inputs": {"context": criterion, "candidate": {"name": "w", "type": "json"}},
            "body": {"result": test},
        }
    return System.from_dict({"system": "schema-transfer", "abstractions": list(definitions),
                             "library": library, "specifications": specs, "bindings": bindings})


FORMULA = ([], None, [], "w['nvars'] >= 1 and len(w['clauses']) > 0 and "
           "all(1 <= abs(x) <= w['nvars'] for c in w['clauses'] for x in c)")
FORMULA_BINDING = {"from": "formula", "select": "last", "type": "json",
                   "default": {"clauses": [], "nvars": 0}}


def _installed(definitions, bindings):
    library = (HERE / "induction.py").read_text(encoding="utf-8") + "\n" + (
        HERE / "record_rules.py").read_text(encoding="utf-8")
    system = _specs(definitions, bindings, library)
    store = MemoryStore()
    # Recording the specifications already performs the required root checks.
    z0 = system.run(store, log=_quiet, plan=[{"phase": 1}, {"phase": 2}])
    if len(z0.prefix()) != 1 + 2 * len(definitions):
        raise RuntimeError("One or more specifications failed ZTES root admission")
    return z0


def prepare_training():
    return _installed({
        "formula": FORMULA,
        "discover": (["f"], "learn(f['clauses'], f['nvars'])",
                     ["f"], "fits(f['clauses'], f['nvars'], w)"),
    }, {"f": FORMULA_BINDING})


def prepare_transfer():
    return _installed({
        "formula": FORMULA,
        "transferred-rule": ([], None, [], "len(w['source_address']) == 64 and w['schema'] is not None"),
        "instantiate": (["f", "parent"], "apply_schema(f['clauses'], f['nvars'], parent['schema'])",
                        ["f"], "admissible_maps(f['clauses'], f['nvars'], w[0])"),
    }, {"f": FORMULA_BINDING, "parent": {"from": "transferred-rule", "select": "last", "type": "json"}})


def _execute(z0, name, value=None):
    result, payload = z0.execute(name, value)
    if result != "admitted":
        raise ValueError(f"ZTES did not admit {name}: {result}")
    return payload


def run_training(z0, clauses, nvars):
    _execute(z0, "formula", {"clauses": clauses, "nvars": nvars})
    result, schema = z0.execute("discover")
    if result not in ("admitted", "Not Yet"):
        raise ValueError(f"Discovery failed admission: {result}")
    record = list(z0.prefix())
    return {"record": record, "schema": schema,
            "address": events.addr(record[-1]) if result == "admitted" else None}


def run_transfer(z0, clauses, nvars, trained):
    source = trained["record"][-1]
    if (source["coord"].get("abstraction") != "discover" or source["coord"]["kind"] != "exec"
            or events.addr(source) != trained["address"] or source["payload"] != trained["schema"]):
        raise ValueError("Missing or inconsistent source schema admission")
    _execute(z0, "transferred-rule", {"source_address": trained["address"], "schema": source["payload"]})
    _execute(z0, "formula", {"clauses": clauses, "nvars": nvars})
    maps, metrics = _execute(z0, "instantiate")
    record = list(z0.prefix())
    return {"record": record, "maps": maps, "metrics": metrics, "source_address": trained["address"],
            "address": events.addr(record[-1])}


def _replay(record):
    problems = verify(record)
    if problems:
        raise ValueError(f"ZTES verification replay failed: {problems}")


def _payload(record, name):
    hits = [e["payload"] for e in record if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == name]
    if len(hits) != 1:
        raise ValueError(f"Expected one {name} admission, got {len(hits)}")
    return hits[0]


def verify_training(trained):
    record = trained["record"]
    _replay(record)
    rule = _payload(record, "discover")
    if events.addr(record[-1]) != trained["address"] or rule != trained["schema"]:
        raise ValueError("Training record disagrees with the exported schema")
    return {"replay_errors": [], "source_address": trained["address"], "record_events": len(record)}


def verify_transfer(transferred, trained):
    record = transferred["record"]
    _replay(record)
    source = trained["record"][-1]
    origin = {"source_address": events.addr(source), "schema": _payload(trained["record"], "discover")}
    if (_payload(record, "transferred-rule") != origin or origin["source_address"] != trained["address"]
            or transferred["source_address"] != origin["source_address"]
            or _payload(record, "instantiate") != [transferred["maps"], transferred["metrics"]]
            or transferred["address"] != events.addr(record[-1])):
        raise ValueError("Target record disagrees with the source or its checked permutations")
    return {"replay_errors": [], "maps": len(transferred["maps"]), "record_events": len(record),
            "target_address": transferred["address"], "source_address": origin["source_address"]}


def verify_use(transferred, solved):
    """Append an offline witness to the target's actual record and replay the resulting chain."""
    prefix = solved["prefix"]
    if not prefix or prefix != solved["events"][:len(prefix)]:
        raise ValueError("A matching, directly used native prefix is required")
    original = transferred["record"]
    store = MemoryStore()
    for i, entry in enumerate(original):
        if not store.put_if_absent(i, entry):
            raise ValueError("Duplicate ZTES position")
    library = (SMALL / "ztes" / "rules.py").read_text(encoding="utf-8") + "\n" + (
        HERE / "witness_rules.py").read_text(encoding="utf-8")
    definitions = {
        "native-prefix": ([], None, [], "len(w) > 0"),
        "direct-use": (["f", "batch", "trail"], "checked_first_use(f, batch[0], trail)",
                       ["trail"], "len(trail) > 0 and valid_use(trail, len(trail)-1, w)"),
    }
    system = _specs(definitions, {"f": FORMULA_BINDING, "batch": {"from": "instantiate", "select": "last"},
                                 "trail": {"from": "native-prefix", "select": "last", "default": []}}, library)
    # Install only the new witness specifications onto the existing target prefix.
    z0 = Z0(store, system.services(store))
    for role in ("criterion", "ontology"):
        for name in definitions:
            spec = dict(system.specs[f"{name}/{role}.v1"])
            if role == "criterion":
                result = z0.admit_criterion(spec)
            else:
                spec["criterion"] = lookups.active(z0.prefix(), name, "criterion")
                result = z0.admit_ontology(spec)
            if result != "admitted":
                raise ValueError(f"Witness {name}/{role} failed root admission")
    _execute(z0, "native-prefix", prefix)
    witness = _execute(z0, "direct-use")
    record = list(read(store))
    _replay(record)
    first = solved["first_direct"]
    if (witness["native_event_index"] + 1 != first["event_index"] or witness["perm_id"] != first["perm_id"]
            or witness["orbit_id"] != prefix[-1]["clause"]):
        raise ValueError("Native first-use checker and ZTES witness disagree")
    return {"record": record, "use": witness, "target_address": transferred["address"],
            "source_address": transferred["source_address"], "replay_errors": [], "record_events": len(record)}
