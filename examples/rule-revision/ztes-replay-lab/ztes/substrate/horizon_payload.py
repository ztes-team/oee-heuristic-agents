"""Versioned payload for the local experiment. Genesis retains its v166 encoding."""
from bisect import bisect_left

from . import events, lookups
from ..model.view import value


def pack(event, horizon, criterion):
    event["coord"]["payload_format"] = "horizon-v1"
    event["payload"] = {"value": event["payload"], "horizon": horizon, "criterion": criterion}


def spec_horizon(C, s):
    previous = lookups.active(C, s["abstraction"], s["role"])
    refs = {"previous": previous}
    if s["role"] == "ontology":
        refs["criterion"] = s["criterion"]
    return refs


def pack_spec(C, event):
    pack(event, spec_horizon(C, value(event)), events.addr(C[0]))


def pack_exec(C, event, trace):
    horizon, requirements = {}, {}
    for role in ("ontology", "criterion"):
        spec = lookups.load(C, event["coord"][role])
        expected = {} if spec.get("boundary") and role == "ontology" else spec["inputs"]["context"]
        if trace[role].keys() != expected.keys():
            raise ValueError("experimental capture requires in-process model projections")
        refs = {}
        for name, resolve in trace[role].items():
            pos = resolve()
            refs[name] = None if pos is None else events.addr(C[pos])
        horizon[role] = refs
        if spec.get("requires") and not (role == "ontology" and spec.get("boundary")):
            requirements[role] = {}
            for source in spec["requires"]:
                positions, _ = C.index.exec.get(source, ((), ()))
                end = bisect_left(positions, len(C))
                requirements[role][source] = events.addr(C[positions[end - 1]]) if end else None
    pack(event, horizon, event["coord"]["criterion"])
    if requirements:
        event["payload"]["requires"] = requirements
