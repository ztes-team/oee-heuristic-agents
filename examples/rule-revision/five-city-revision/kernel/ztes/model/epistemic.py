"""[C] κ(C): what a specification reads from the record.       Paper: §9.1.1, §5.1, Definition 10, S1.4

A specification declares every input it uses; the model passes to the body nothing else,
so every datum that can influence a result is in the record (S1.4; the input bindings κω, κτ
of §9.1.1). The inputs are

    constants          named JSON values, part of the specification
    derived            named expressions over the constants and the library, computed once
                       per specification content (e.g. a distance matrix)
    inputs.context     named bindings over C, evaluated in order:
                         {"from": a | [a, …],                     lineages read: the horizon
                          "select": "last"|"first"|"one"|"all"|"count"|"exists"|"map",
                          "type": T,                               how payloads are read (types.py)
                          "where": "expr over x",                  optional filter; may use x, the
                                                                   constants and earlier bindings
                          "window": K,                             with "all": only the last K
                                                                   qualifying events (K an integer
                                                                   or the name of a constant)
                          "frozen": true,                          with "all": every value decoded
                                                                   once, immutable, shared by all
                                                                   reads (kept in the index)
                          "default": v}                            value while nothing qualifies
                       "select": "map" also has "key" (and optionally "value"), expressions
                       over x; it gives a read-only mapping {key: value}.

The union of "from" over both specifications of an abstraction is its event horizon
(Definition 10, §5.1): its result can change only when an event of one of these lineages is
admitted, or when its own specification changes. The agenda of Z₀ relies on exactly this.
A window narrows what is read inside a lineage, not the horizon: older events remain in C and
are simply not read, so forgetting needs no change of the record (S1.1).

Performance. Bindings are answered from the index of the record (view.py), never by scanning
C; a map is kept in that index and extended with each new event, so no invocation rebuilds it;
so is the list of events that pass a filter which reads nothing but x and functions (whether an
event passes then depends on the event alone, and is decided once), and so are the values of a
frozen binding, decoded once; the derived values and the namespace of a specification are prepared
once and reused.
"""
import bisect
from collections.abc import Mapping
from types import MappingProxyType

from . import types, horizon_refs
from .errors import Undefined
from .language import CONSTANT_NAMES, SAFE, expression, free_names, namespace
from .view import indexed

SELECT = ("last", "first", "one", "all", "count", "exists", "map")


def lineages(s):
    """[C] The lineages a specification reads: the union of its "from" fields (its part of the horizon)."""
    out = []
    for b in s["inputs"]["context"].values():
        for a in ([b["from"]] if isinstance(b["from"], str) else b["from"]):
            if a not in out:
                out.append(a)
    return out


def freeze(v):
    """An immutable copy: lists become tuples, dicts read-only mappings. Shared values cannot be altered."""
    if isinstance(v, (list, tuple)):
        return tuple(freeze(x) for x in v)
    if isinstance(v, dict):
        return MappingProxyType({k: freeze(x) for k, x in v.items()})
    return v


# ---- what is prepared once per specification: namespace, constants, derived values ----

class Prepared:
    """The parts of a specification that do not depend on C, computed once.

        ns     the functions its body may call (language.namespace)
        base   its constants and derived values (derived values frozen)
        maps   for each map binding, the key under which its entries are kept in the index
    """
    __slots__ = ("spec", "ns", "base", "maps")

    def __init__(self, s):
        """Prepare s once: its namespace, its constants with its derived values (frozen), and the key
        under which the index keeps each of its map bindings and frozen bindings.
        """
        self.spec = s                                          # kept alive: id(s) cannot be reused
        self.ns = namespace(s.get("library", ""))
        tag = types.canon([s.get("constants", {}), s.get("derived", {}), s.get("library", "")])
        self.base = {**s.get("constants", {}), **derived(s, self.ns, tag)}
        self.maps = {name: map_key(tag, b) for name, b in s["inputs"]["context"].items()
                     if b["select"] == "map" or b.get("frozen")}


_PREPARED = {}
_DERIVED = {}


def prepared(s):
    """The Prepared form of s, cached by identity (specifications loaded from C are shared objects)."""
    p = _PREPARED.get(id(s))
    if p is None or p.spec is not s:
        p = _PREPARED[id(s)] = Prepared(s)
    return p


def derived(s, ns, tag=None):
    """The derived values of a specification, computed once per content of constants, derived and library."""
    if not s.get("derived"):
        return {}
    tag = tag or types.canon([s.get("constants", {}), s["derived"], s.get("library", "")])
    if tag not in _DERIVED:
        env = dict(s.get("constants", {}))
        for name, expr in s["derived"].items():
            env[name] = expression(expr, env, ns)
        _DERIVED[tag] = {k: freeze(env[k]) for k in s["derived"]}
    return dict(_DERIVED[tag])                                 # immutable values: shared, never copied


# ---- "select": "map": a mapping over the horizon, kept in the index ----

def map_key(tag, b):
    """The key of a map in the index: the same content of specification and binding, the same map."""
    src = [b["from"]] if isinstance(b["from"], str) else b["from"]
    return types.canon([tag, src, b.get("type", "json"), b.get("key"), b.get("value"), b.get("where")])


def _key(k):
    """A map key as a hashable value: lists (JSON arrays) become tuples."""
    return tuple(_key(v) for v in k) if isinstance(k, list) else k


class RecordMap(Mapping):
    """[C] A read-only view {key: value} of a map binding over the prefix of length n.

    The entries are shared with the index of the record (key → (position, value)); the view
    shows only those recorded before position n, so no prefix needs its own copy. Values are
    frozen when they enter the map, so a body cannot alter them.
    """
    __slots__ = ("_entries", "_n")

    def __init__(self, entries, n):
        """A view of the entries {key: (position, value)} of a map, restricted to positions below n."""
        self._entries, self._n = entries, n

    def __getitem__(self, k):
        """The value under key k if it was recorded before position n; KeyError otherwise. A list key
        is read as a tuple, as the keys are kept.
        """
        if k.__class__ is list:
            k = _key(k)
        hit = self._entries.get(k)
        if hit is None or hit[0] >= self._n:
            raise KeyError(k)
        return hit[1]

    def __contains__(self, k):
        """Was key k recorded before position n?"""
        if k.__class__ is list:
            k = _key(k)
        hit = self._entries.get(k)
        return hit is not None and hit[0] < self._n

    def get(self, k, default=None):
        """The value under key k, or default if it was not recorded before position n."""
        return self[k] if k in self else default

    def __iter__(self):
        """The keys recorded before position n."""
        return (k for k, (pos, _) in self._entries.items() if pos < self._n)

    def __len__(self):
        """The number of keys recorded before position n."""
        return sum(1 for pos, _ in self._entries.values() if pos < self._n)


def _map(ix, n, name, b, src, t, env, ns, tag):
    """The entries of a map binding over Cⁿ, extended in the index with the events not yet in it."""
    cache = ix.maps.get(tag)
    if cache is None:
        cache = ix.maps[tag] = {"upto": 0, "entries": {}}
    if n > cache["upto"]:
        entries = cache["entries"]
        pending = {}
        for pos, p in ix.items_between(src, cache["upto"], n):
            x = types.decode(t, p)
            if "where" in b and not expression(b["where"], {**env, "x": x}, ns):
                continue
            k = _key(expression(b["key"], {**env, "x": x}, ns))
            if k in entries or k in pending:
                raise ValueError(f"binding '{name}': key {k!r} occurs twice")
            pending[k] = (pos, freeze(expression(b["value"], {**env, "x": x}, ns) if "value" in b else x))
        entries.update(pending)
        cache["upto"] = n
    return RecordMap(cache["entries"], n)                     # a view of the prefix: no copy


# ---- one binding, and the whole context ----

def last_binding(C, name, b, env, ns):
    """Resolve a last binding and its position in one selection, including a default."""
    src = b["from"] if isinstance(b["from"], list) else [b["from"]]
    ix, n = indexed(C), len(C)
    t = b.get("type", "json")
    where = b.get("where")
    if where is None:
        hit = ix.last_item(src, n)
        if hit is not None and hit[1] is not None:
            return types.decode(t, hit[1]), hit[0]
    elif _reads_only_x(where, env, ns):
        hit = _qualifying(ix, n, src, t, where, ns, last_item=True)
        if hit is not None:
            return types.decode(t, hit[1]), hit[0]
    else:
        # Evaluate every predicate in the original order, preserving errors on earlier inputs.
        hit = None
        for pos, raw in ix.items_between(src, 0, n):
            x = types.decode(t, raw)
            if expression(where, {**env, "x": x}, ns):
                hit = (pos, x)
        if hit is not None:
            return hit[1], hit[0]
    if "default" in b:
        return types.decode(t, b["default"]), None if hit is None else hit[0]
    raise Undefined(f"{name}: no event in {src} yet")


def bind(C, name, b, env=None, ns=None, key=None):
    """[C] Evaluate one declared binding over the prefix C; env holds the constants and earlier bindings.

    key: for a map, the key of its entries in the index (Prepared.maps).
    """
    src = [b["from"]] if isinstance(b["from"], str) else b["from"]
    t = b.get("type", "json")
    sel = b["select"]
    ix, n = indexed(C), len(C)
    env = env or {}
    if sel == "map":
        return _map(ix, n, name, b, src, t, env, ns, key or map_key(None, b))
    if sel == "all" and b.get("frozen"):
        k = b.get("window")
        k = env[k] if isinstance(k, str) else k
        return _frozen(ix, n, b, src, t, env, ns, key or map_key(None, b), k)
    if "where" not in b and sel in ("count", "exists"):        # no value is needed: count positions
        k = ix.count(src, n)
        return k if sel == "count" else k > 0
    if sel == "last":
        return last_binding(C, name, b, env, ns)[0]
    k = b.get("window")                                        # the last K qualifying events only
    if k is not None:
        k = env[k] if isinstance(k, str) else k
    if "where" in b and _reads_only_x(b["where"], env, ns):    # the qualifying events are kept in the index
        raw = _qualifying(ix, n, src, t, b["where"], ns)
        if k is not None:
            raw = raw[-k:]
        xs = [types.decode(t, p) for p in raw]                 # a new value at every read, as below
    elif "where" in b:
        raw = ix.payloads(src, n)
        xs = [x for x in (types.decode(t, p) for p in raw) if expression(b["where"], {**env, "x": x}, ns)]
        if k is not None:
            xs = xs[-k:]
    else:
        raw = ix.payloads(src, n)                              # payloads of the horizon, in record order
        if k is not None:
            raw = raw[-k:]                                     # decode only what is read
        if sel == "first":
            xs = [types.decode(t, raw[0])] if raw else []
        else:
            xs = [types.decode(t, p) for p in raw]
    if sel == "one" and len(xs) > 1:
        raise ValueError(f"binding '{name}': select one found {len(xs)} events")
    if sel == "all":
        return xs
    if sel == "count":
        return len(xs)
    if sel == "exists":
        return bool(xs)
    if xs:
        return xs[0]                                           # first / one
    if "default" in b:
        return types.decode(t, b["default"])
    raise Undefined(f"{name}: no event in {src} yet")



# ---- "frozen": true: the values of "all" decoded once, immutable and kept in the index ----

def _frozen(ix, n, b, src, t, env, ns, tag, window):
    """The values of a frozen binding over Cⁿ, in record order, as a tuple. Every event of src is
    decoded once, filtered once (its filter may use only x, the constants, the derived values and
    the library: validation.py), frozen (lists become tuples, records read-only mappings) and kept
    in the index with its position. The entry is extended with the events not yet in it, and only
    when all of them are decided, so a filter that fails leaves it as it was. Every read shares the
    same values; a body cannot alter them. A window keeps the last K of them.
    """
    cache = ix.maps.get(("frozen", tag))
    if cache is None:
        cache = ix.maps[("frozen", tag)] = {"upto": 0, "pos": [], "values": []}
    if n > cache["upto"]:
        pos, values = [], []
        for q, p in ix.items_between(src, cache["upto"], n):
            x = types.decode(t, p)
            if "where" in b and not expression(b["where"], {**env, "x": x}, ns):
                continue
            pos.append(q)
            values.append(freeze(x))
        cache["pos"] += pos
        cache["values"] += values
        cache["upto"] = n
    end = bisect.bisect_left(cache["pos"], n)
    start = 0 if window is None else max(0, end - window)
    return tuple(cache["values"][start:end])


# ---- a filter that reads only x: which events pass is decided once and kept in the index ----

_USED = {}


def _reads_only_x(where, env, ns):
    """Does the filter read nothing but x and functions of the namespace (no constant, no binding)?
    Then whether an event passes depends on that event alone. The names are resolved as
    expression() resolves them: env before the namespace.
    """
    used = _USED.get(where)
    if used is None:
        used = _USED[where] = frozenset(free_names(where) - {"x"} - CONSTANT_NAMES)
    space = SAFE if ns is None else ns
    return all(u in space and u not in env for u in used)


def _qualifying(ix, n, src, t, where, ns, last_item=False):
    """The payloads of the execution events of src before position n that pass the filter, in record
    order. The index keeps those it has decided; the events after them are decided once, and the
    entry is extended only when all of them are (a filter that fails leaves it as it was).
    """
    key = ("where", id(ns), types.canon([src, t, where]))
    entry = ix.memo.get(key)
    if entry is None or entry["ns"] is not ns:                 # the entry keeps ns, so its id is not reused
        entry = ix.memo[key] = {"ns": ns, "upto": 0, "pos": [], "pay": []}
    if n > entry["upto"]:
        pos, pay = [], []
        for q, p in ix.items_between(src, entry["upto"], n):
            if expression(where, {"x": types.decode(t, p)}, ns):
                pos.append(q)
                pay.append(p)
        entry["pos"] += pos
        entry["pay"] += pay
        entry["upto"] = n
    end = bisect.bisect_left(entry["pos"], n)
    if last_item:
        return (entry["pos"][end - 1], entry["pay"][end - 1]) if end else None
    return entry["pay"][:end]

def missing(C, s):
    """[C] What the horizon of s still lacks in Cⁿ, in words; None when the horizon is complete.

    This is decided by the existence of events alone, by counting in the index: no payload is
    decoded and nothing is computed. Two declarations say which events must exist:

      "requires": {"dp": "NEEDED", "tour": 1}   at least that many events of each lineage
                                                (a number, or the name of a constant);
      a binding that selects one event (last, first, one) of a lineage, without a filter and
      without a default.

    The other way to ⊥ is through the body: every required event exists, and the body,
    computed on their content, yields no candidate. Both are Not Yet for Z₀; only this one is free.
    """
    ix, n = indexed(C), len(C)
    for lineage, k in s.get("requires", {}).items():
        k = s["constants"][k] if isinstance(k, str) else k
        have = ix.count([lineage], n)
        if have < k:
            return f"requires {k} event(s) of {lineage}, C^{n} has {have}"
    for name, b in s["inputs"]["context"].items():
        if b["select"] in ("last", "first", "one") and "where" not in b and "default" not in b:
            src = [b["from"]] if isinstance(b["from"], str) else b["from"]
            if ix.count(src, n) == 0:
                return f"{name}: no event in {src} yet"
    return None


def project(C, s):
    """[C] κ(C): the constants, the derived values, and every declared binding of s on the prefix C, in order.

    Raises Undefined (⊥) when the horizon is incomplete (missing), before anything is read, or
    when a filtered binding finds no qualifying event and has no default.
    """
    if (m := missing(C, s)) is not None:
        raise Undefined(m)
    p = prepared(s)
    env = dict(p.base)
    for name, b in s["inputs"]["context"].items():
        env[name] = horizon_refs.bind_input(C, s, name, b, env, p.ns, p.maps.get(name), bind, last_binding)
    return env
