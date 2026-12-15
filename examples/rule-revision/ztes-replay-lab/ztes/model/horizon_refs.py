"""Experimental horizon capture and address-directed reproduction, local services only."""
from bisect import bisect_left
from contextlib import contextmanager
from contextvars import ContextVar

from . import types
from .language import expression
from .view import value

_current = ContextVar("horizon_projection", default=None)


@contextmanager
def projection(mode):
    token = _current.set(mode)
    try:
        yield
    finally:
        _current.reset(token)


def selected(C, b, env, ns):
    """Position of the last contributing event of one named (possibly merged) binding."""
    src = b["from"] if isinstance(b["from"], list) else [b["from"]]
    sel = b["select"]
    if "where" not in b and not (sel == "first" and "window" in b):
        positions = []
        for a in src:
            pos, _ = C.index.exec.get(a, ((), ()))
            end = bisect_left(pos, len(C))
            if end:
                positions.append(pos[0] if sel == "first" else pos[end - 1])
        return (min(positions) if sel == "first" else max(positions)) if positions else None
    hits = []
    for pos, raw in C.index.items_between(src, 0, len(C)):
        if "where" in b:
            x = types.decode(b.get("type", "json"), raw)
            if not expression(b["where"], {**env, "x": x}, ns):
                continue
        hits.append(pos)
    window = b.get("window")
    if window is not None:
        hits = hits[-(env[window] if isinstance(window, str) else window):]
    return (hits[0] if sel == "first" else hits[-1]) if hits else None


def bind_input(C, spec, name, b, env, ns, key, bind, last_binding):
    mode = _current.get()
    if mode is None:
        return bind(C, name, b, env, ns, key)
    role = spec["role"]
    if mode["capture"]:
        if b["select"] == "last":
            result, pos = last_binding(C, name, b, env, ns)
            mode[role][name] = lambda: pos
            return result
        result = bind(C, name, b, env, ns, key)
        # Defer metadata work until admission, preserving the context seen by this binding.
        snapshot = dict(env)
        mode[role][name] = lambda: selected(C, b, snapshot, ns)
        return result
    ref = mode[role][name]
    end = 0
    if ref is not None:
        pos = mode["positions"][ref]
        source = C[pos]["coord"]
        sources = b["from"] if isinstance(b["from"], list) else [b["from"]]
        if source["kind"] != "exec" or source["abstraction"] not in sources:
            raise ValueError("reference outside binding lineage")
        if b["select"] in ("first", "last", "one"):
            return types.decode(b.get("type", "json"), value(C[pos]))
        end = pos + 1
    if b["select"] == "count" and "where" not in b:
        sources = b["from"] if isinstance(b["from"], list) else [b["from"]]
        return C.index.count(sources, end)
    if b["select"] == "exists" and "where" not in b:
        return ref is not None
    prefix = C if end == len(C) else C[:end]
    return bind(prefix, name, b, env, ns, key)
