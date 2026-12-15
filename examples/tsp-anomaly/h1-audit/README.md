# H1 checks on the archived TSP runs

With just this checkout, run `python -B examples/tsp-anomaly/h1-audit/check_summaries.py`.
It recomputes the prefix labels and feasible completions from the frozen inputs and
cross-checks coverage between the two public reports. Reading the original rows requires
the separate source log.

## Checking the source log

From the repository root, run both commands with Python 3.11 or later. Replace the quoted path with the original `main_runs.jsonl`. Both checks read the archive and use only the Python standard library.

```sh
python -B examples/tsp-anomaly/h1-audit/verify_h1.py "/path/to/main_runs.jsonl" --check
python -B examples/tsp-anomaly/h1-audit/verify_g6_witnesses.py "/path/to/main_runs.jsonl" --check
```

The expected archive is 165,162,539 bytes, SHA-256 `6bd43f3d22866424d906f5ca5d477ace28ede5ddf2332d598ca0891b123506a9`. The checkout supplies the frozen instance data and reference tours. Their hashes use the repository’s stored line endings. The archive hash covers the exact JSONL bytes. Each command compares the full recomputed report with its saved JSON and exits with status 0 on a match. Omit `--check` to print the full report.

1. **Count the saved cuts.** The [recount](H1-recount.json) groups entries in `result.counterexamples` by unit and recorded validity. All 1,533 saved certified cuts in 79 distinct runs are G6 with `valid: true`. Each excluded extension lies on the designated optimal tour. The 724 A5 entries are negative controls. The archive retained at most 20 examples per run.
2. **Check dominance independently.** The [witness report](G6-witnesses.json) groups the cuts by instance and rejected prefix. In all eight cases on six instances, a prefix of an archived best tour visits the same cities and ends at the same city. Recomputing both feasible prefixes gives equal distance and strictly earlier service for the witness. Appending the designated tour’s remaining cities preserves feasibility and optimal length. A same-run final tour supplies a witness for 1,007 cuts. Another run on the same instance supplies the remaining 526.

Each cut can be traced by its one-based JSONL line and example index to the line containing the witness tour. The cut records omit the competing prefix used by the native checker. Its identity at the time of the decision remains open.

## Recording evidence in new runs

Use `protocol.tsp_evidence.AuditedRun` with a G6 arm and a designated tour. It returns the
ordinary native result under `result`, the designated tour, the SHA-256 of the model data
(`D`, `A`, `B`, `pairs` in compact, sorted JSON), and a `g6` list for the G6 entries in the
engine's sample of up to 20 cuts. Each entry links the one-based example number to the
actual certificate's `by` prefix, the decision that selected its last city and the later
decision that used it. The model digest covers the distance matrix as well as the windows
and precedences and is distinct from the historical instance identifier.

```python
from protocol.tsp_engine import ARMS
from protocol.tsp_evidence import AuditedRun

# model and designated_walk are the same inputs supplied to the native Run.
args = (model, ARMS["Z2"], seed, budget)
saved = AuditedRun(*args, opt_walk=designated_walk).run()
AuditedRun(*args, opt_walk=designated_walk).verify(saved)
```

Use trusted run parameters for verification. The second call checks dominance and ordering,
then repeats the native run and compares the complete output. See
`python -m pytest -q tests/test_g6_evidence.py` for a five-city example. This opt-in recorder
leaves the historical experiment and its files unchanged.
