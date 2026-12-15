"""Untraced secondary measurement of total work through the identical saved action."""
import argparse
import ast
import ctypes
import inspect
import json
import os
from pathlib import Path
import platform
import sys
from statistics import median
import time

from compare import HERE, SMALL, php_schema, read, recognizer, save, solver, study
from verify_results import verify_fingerprints

BLOCKS = 9
BATCH = 8


def prefix_solver():
    """Return directly after the specified actual action was appended, with no trace hooks."""
    tree = ast.parse(inspect.getsource(solver.solve))
    class StopAtAction(ast.NodeTransformer):
        def visit_Expr(self, node):
            expr = ast.unparse(node)
            if expr.startswith(("events.append({'type': 'propagate'", "events.append({'type': 'conflict'")):
                cutoff = ast.parse("if len(events) == cutoff: return events").body[0]
                return [node, ast.copy_location(cutoff, node)]
            return node
    tree = StopAtAction().visit(tree)
    tree.body[0].args.kwonlyargs.append(ast.arg(arg="cutoff"))
    tree.body[0].args.kw_defaults.append(None)
    env = dict(solver.__dict__)
    exec(compile(ast.fix_missing_locations(tree), "<prefix solver>", "exec"), env)
    return env["solve"]


def thread_clock():
    if sys.platform != "win32":
        return "thread CPU nanoseconds", time.thread_time_ns
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    current = kernel.GetCurrentThread
    current.argtypes = []
    current.restype = ctypes.c_void_p
    query = kernel.QueryThreadCycleTime
    query.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulonglong))
    query.restype = ctypes.c_int
    handle = current()
    def clock():
        value = ctypes.c_ulonglong()
        if not query(handle, ctypes.byref(value)):
            raise ctypes.WinError(ctypes.get_last_error())
        return value.value
    return "Windows thread cycles", clock


def collect(folder):
    verify_fingerprints()
    if os.environ.get("PYTHONHASHSEED") != "0" or sys.flags.optimize:
        raise RuntimeError("Set PYTHONHASHSEED=0; run with assertions enabled")
    prefix = prefix_solver()
    unit, clock = thread_clock()
    result = {"unit":unit, "runtime":sys.version, "platform":platform.platform(),
              "blocks":BLOCKS, "repeats_per_block":BATCH, "rows":{}}
    for pair_no, (holes, seed) in enumerate((h,s) for h in (3,4) for s in (1,2)):
        tag = f"h{holes}-s{seed}"
        payload = read(SMALL / "inputs" / f"p{holes+1}-h{holes}-s{seed}.json")
        args = payload["clauses"], payload["nvars"]
        def job(recognize, end):
            perms, _ = recognize(*args)
            study.admit(*args, perms)
            return prefix(*args, perms, cutoff=end)
        runners = {}
        values = {"R": [], "S": []}
        for arm, recog in [("R",recognizer.recognize),("S",php_schema.recognize)]:
            row = read(folder / f"{tag}-{arm}.json")
            hit = row["check"]["first_direct_use"]
            if hit is None:
                continue
            end = hit["event_index"]
            runners[arm] = (recog, end)
            if job(recog, end) != row["events"][:end]:
                raise AssertionError(f"{tag}-{arm}: untraced trajectory mismatch")
        for block in range(BLOCKS):
            for arm in ("RS" if (pair_no + block) % 2 == 0 else "SR"):
                if arm not in runners:
                    continue
                recog, end = runners[arm]
                begin = clock()
                for _ in range(BATCH):
                    job(recog, end)
                values[arm].append(clock() - begin)
        result["rows"][tag] = {"block_totals": values,
            "medians_per_run": {a:median(v)/BATCH if v else None for a,v in values.items()}}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    opts = parser.parse_args()
    save(opts.results / "thread_work.json", collect(opts.results))
