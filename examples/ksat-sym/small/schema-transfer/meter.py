"""Reuse the frozen opcode meter, admissions, solver and independent proof checker."""
import os
from pathlib import Path
import sys


SMALL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SMALL / "recognizer-comparison"))
from compare import append_sites, measure, solver, study
from verify_results import CHECK, verify_trace


def _check_runtime():
    if (sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12)
            or sys.flags.optimize or os.environ.get("PYTHONHASHSEED") != "0"):
        raise RuntimeError("Use CPython 3.12 with assertions enabled and PYTHONHASHSEED=0")


def metered(call, *args, **kwargs):
    """Return (value, executed Python instructions) for one complete call tree."""
    _check_runtime()
    value, count, _ = measure(call, args, (None, {}), kwargs)
    return value, count


def target_solver(clauses, nvars, maps):
    """Measure full admission and a frozen solver prefix. Check the complete trace offline.

    The counter includes the CALL that appends the first directly justified action.
    Full trace, independent checker, manual mask and data assembly are provided as
    evidence. Only admission and solver work up to that CALL enter the endpoint.
    """
    _check_runtime()
    admissions, admission_count = metered(study.admit, clauses, nvars, maps)
    trace, solver_count, points = measure(
        solver.solve, (clauses, nvars, maps),
        (solver.solve.__code__, append_sites(solver.solve, "events.append(")))
    events = trace["events"]
    if events[-1]["type"] != "verdict" or [k for k, _ in points] != [e["type"] for e in events[:-1]]:
        raise ValueError("Solver instrumentation did not match every action")
    if trace["status"] == "UNSAT":
        checked, first = verify_trace({"clauses": clauses, "nvars": nvars}, maps, events)
    else:
        checked = CHECK(clauses, nvars, maps, events)
        first = checked["first_direct_use"]
    index = first["event_index"] if first else None
    prefix_count = points[index - 1][1] if first else None
    return {
        **trace, "check": checked, "first_direct": first, "admissions": admissions,
        "prefix": events[:index] if first else [],
        "solver_event_offsets": [count for _, count in points],
        "work": {
            "admission": admission_count, "solver_to_first_direct": prefix_count,
            "solver_to_verdict": solver_count,
            "admission_and_solver_to_first_direct": admission_count + prefix_count if first else None,
        },
    }
