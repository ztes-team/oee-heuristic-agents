"""[R2] Deterministic verification replay from the record alone.     Paper: §4.2.6, Theorem B, Theorem C′

The replay uses only C: no service, no state of Z₀, no clock. For every event at position n it
re-derives the event from the prefix Cⁿ with the model (ztes.model) and reports the first check
that fails, named by the S1 condition it protects. By Theorem C′, a judgment-relevant violation
of S1 at an admitted event shows up here, at that event.

Two modes. The full replay (the default) re-derives every candidate with the ontology active at
its event and then re-judges it with the criterion: it checks the judgment and also that the
candidate follows from the record. With judgments_only the recorded candidate is judged again as
it stands, and the ontology is not evaluated (except for a boundary event, whose occurrence is
checked against its type): the position, the hash link, the specifications, the active versions
and every judgment are checked, which is what R2 requires, and the cost of the ontologies (the
search of a heuristic, for example) is not paid again. What this mode does not check is that a
candidate is the one its ontology gives on its prefix: a candidate computed from inputs that are
not in the record (S1.2), and admissible, passes. Of the eight defects of Table 5 (ztes defects)
it finds seven; the third, a colony whose draws were never recorded, only the full replay finds.

An execution event that carries specifications (governance.py) is checked as every execution
event, and in both modes also as specification events are: τ_root must admit what it carries, in
order, and its coordinate must list exactly that.
"""
from ..model import SpecError, judge, realize, types
from ..model.view import Index, Record, value
from ..model.horizon_refs import projection
from .horizon_payload import spec_horizon
from . import events, lookups
from .governance import carry, refusal


# What each check protects (Table 5): the requirement that is lost when it fails.
LOST = (("S1.1 position", "R1"), ("S1.5 hash link", "R2"), ("genesis", "R1"),
        ("S1.3 specification address", "R2"), ("S1.3 specification not admissible", "R1"),
        ("S1.3 ontology version not active", "R1"), ("S1.3 criterion version not active", "R1"),
        ("S1.4 boundary", "R2"), ("S1.2/S1.4 realization", "R2"), ("S1.2 criterion is false", "R2"))


def lost(reason):
    """The requirement a failed check stands for: "R1" (governance) or "R2" (replay)."""
    for start, requirement in LOST:
        if reason.startswith(start):
            return requirement
    return "R2"                                                 # a specification that cannot be loaded or evaluated


def check(P, e, judgments_only=False, *, previous_hash=None):
    """Verify one event e against its prefix P = Cⁿ. Raises AssertionError on failure.
    judgments_only: judge the recorded candidate without re-deriving it (see the module docstring).
    """
    c = e["coord"]
    assert c["n"] == len(P), "S1.1 position in the shared order"
    assert c["prev"] == (events.link(P) if previous_hash is None else previous_hash), "S1.5 hash link to the preceding event"

    if c["kind"] == "genesis":
        assert len(P) == 0, "genesis must be the first event"

    elif c["kind"] == "spec":                                          # phases 1 and 2
        assert c["addr"] == events.addr(value(e)), "S1.3 specification address"
        why = refusal(P, value(e))
        assert why is None, f"S1.3 specification not admissible under τ_root: {why}"

    elif c["kind"] == "exec":                                          # phase 3
        a = c["abstraction"]
        assert c["ontology"] == lookups.active(P, a, "ontology"), "S1.3 ontology version not active in Cⁿ"
        assert c["criterion"] == lookups.active(P, a, "criterion"), "S1.3 criterion version not active in Cⁿ"
        o = lookups.load(P, c["ontology"])
        if o.get("boundary"):                                          # §5.2: the occurrence is the evidence
            w = realize(P, o, types.decode(o["returns"], value(e)))
            assert w == value(e), "S1.4 boundary occurrence does not have its declared type"
        elif judgments_only:
            w = value(e)                                           # the recorded candidate, as it stands
        else:
            w = realize(P, o)                                          # replay of 3a [ω]
            if w is not None:
                w = carry(P, o, w)[0]                                  # with its carried ontologies bound
            assert w is not None and w == value(e), f"S1.2/S1.4 realization gives {w}, record has {value(e)}"
        assert judge(P, lookups.load(P, c["criterion"]), w), "S1.2 criterion is false on replay"   # 3b [τ]
        _, carries, why = carry(P, o, value(e), bind=False)       # what it carries, as recorded, under τ_root
        assert why is None, f"S1.3 carried specification not admissible under τ_root: {why}"
        assert c.get("carries") == carries, "S1.3 the coordinate does not list what the payload carries"

    else:
        raise AssertionError("unknown event kind")


def verify(C, judgments_only=False):
    """[R2] Replay the whole record; returns [(n, reason)] for every event that fails (empty: R2 holds).
    judgments_only: the faster mode of the module docstring, which does not re-derive candidates.
    """
    if not isinstance(C, Record):
        C = Record.of(C)                                       # one index for all prefixes
    errors = []
    for n, e in enumerate(C):
        try:
            check(C[:n], e, judgments_only)
        except (AssertionError, KeyError, SpecError) as x:
            errors.append((n, str(x)))
    return errors


def verify_references(C):
    """Walk admitted events once. Resolve only addresses already encountered."""
    seen, index = [], Index()
    positions = {}
    previous_hash = events.GENESIS
    genesis_hash = None
    errors = []
    for n, e in enumerate(C):
        P, c = Record(seen, n, index), e["coord"]
        mode = None
        try:
            if c["kind"] != "genesis":
                if c.get("payload_format") != "horizon-v1":
                    raise ValueError("missing horizon-v1 payload")
                payload = e["payload"]
                if c["kind"] == "spec":
                    if (payload["criterion"] != genesis_hash or
                            payload["horizon"] != spec_horizon(P, value(e))):
                        raise ValueError("invalid specification horizon or root criterion")
                else:
                    if payload["criterion"] != c["criterion"]:
                        raise ValueError("payload criterion differs from active coordinate")
                    horizon = payload["horizon"]
                    if set(horizon) != {"ontology", "criterion"}:
                        raise ValueError("incomplete horizon roles")
                    required_roles = set()
                    for role, refs in horizon.items():
                        spec = lookups.load(P, c[role])
                        expected = {} if role == "ontology" and spec.get("boundary") else spec["inputs"]["context"]
                        required = spec.get("requires", {}) if not (role == "ontology" and spec.get("boundary")) else {}
                        if required:
                            required_roles.add(role)
                            witnesses = payload["requires"][role]
                            if set(witnesses) != set(required):
                                raise ValueError("incorrect required lineage names")
                            for source, threshold in required.items():
                                k = spec["constants"][threshold] if isinstance(threshold, str) else threshold
                                ref = witnesses[source]
                                end = 0 if ref is None else positions[ref] + 1
                                if end and (P[end-1]["coord"]["kind"] != "exec" or
                                            P[end-1]["coord"]["abstraction"] != source):
                                    raise ValueError("wrong required lineage")
                                if index.count([source], end) < k:
                                    raise ValueError("insufficient required events")
                        if set(refs) != set(expected):
                            raise ValueError("incorrect binding names")
                    if set(payload.get("requires", {})) != required_roles:
                        raise ValueError("incorrect requirement roles")
                    mode = {"capture": False, "positions": positions, **horizon}
            with projection(mode):
                check(P, e, previous_hash=previous_hash)
        except (IndexError, KeyError, TypeError, ValueError, AssertionError, SpecError) as exc:
            errors.append((n, str(exc)))
        if errors:
            return errors
        previous_hash = events.addr(e)
        if n == 0:
            genesis_hash = previous_hash
        positions[previous_hash] = n
        seen.append(e)
        index.add(n, e)
    return errors
