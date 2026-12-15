# H1 checks on the archived TSP runs

From the repository root, run both commands with Python 3.11 or later. Replace the quoted path with the original `main_runs.jsonl`. Both checks read the archive and use only the Python standard library.

```sh
python -B examples/tsp-anomaly/h1-audit/verify_h1.py "/path/to/main_runs.jsonl" --check
python -B examples/tsp-anomaly/h1-audit/verify_g6_witnesses.py "/path/to/main_runs.jsonl" --check
```

The expected archive is 165,162,539 bytes, SHA-256 `6bd43f3d22866424d906f5ca5d477ace28ede5ddf2332d598ca0891b123506a9`. The checkout supplies the frozen instance data and reference tours. Their hashes use the repository’s stored line endings. The archive hash covers the exact JSONL bytes. Each command compares the full recomputed report with its saved JSON and exits with status 0 on a match. Omit `--check` to print the full report.

1. **Count the saved cuts.** The [recount](H1-recount.json) groups entries in `result.counterexamples` by unit and recorded validity. All 1,533 saved certified cuts in 79 distinct runs are G6 with `valid: true`. Each excluded extension lies on the designated optimal tour. The 724 A5 entries are negative controls. The archive retained at most 20 examples per run.
2. **Check dominance independently.** The [witness report](G6-witnesses.json) groups the cuts by instance and rejected prefix. In all eight cases on six instances, a prefix of an archived best tour visits the same cities and ends at the same city. Recomputing both feasible prefixes gives equal distance and strictly earlier service for the witness. Appending the designated tour’s remaining cities preserves feasibility and optimal length. A same-run final tour supplies a witness for 1,007 cuts. Another run on the same instance supplies the remaining 526.

Each cut can be traced by its one-based JSONL line and example index to the line containing the witness tour. The cut records omit the competing prefix used by the native checker. Its identity at the time of the decision remains open.
