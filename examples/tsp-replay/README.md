# Decision replay for the routing studies

The comparison covers the small runs in the [amended anomaly design](../tsp-anomaly/DESIGN.md)
and the segments in the [cooperation design](../tsp-coop/DESIGN.md). It was performed after the
native analyses. Each new native decision is compared with a ZTES event generated from the same
initial problem, parameters and earlier ZTES events. The native data are read for comparison
only after ZTES execution. All 59 resulting records pass full replay.

| Case | Scope | Decisions | Fresh reports from ≥2 cities | Joint changes |
|---|---|---:|---:|---:|
| tsp-anomaly | 54 short reruns | 128,731 | — | — |
| RR, seed 1 | main prefix | 2,000 | 614 | 1 |
| PR, seed 1 | main prefix | 2,000 | 1,107 | 4 |
| RR, seed 28 | main prefix | 40,954 | 2,559 | 4 |
| RR, seed 905 | pilot prefix | 13,194 | 1,891 | 2 |
| P3 | controlled reconstruction | 1 | — | — |

The 54 cases use window seed 101, half-widths 250 and 750, draw seeds 1–3 and nine arms
(Z0, Z1-W, Z1, Z2, Z3, Z4a, Z4b, Z4 and Z5). The amendment left the small budget open.
We chose **20,000 operations** per case after analysis, following the
[engine tests](../../tests/test_tsp_engine.py). These runs cannot reach G15's 50,000-choice
threshold. A decision can consume several operations, close an attempt without a choice or
end with a partially examined candidate list. The budget applies to operations.

The first two cooperative prefixes use the planned lengths. The other two extend through the
reported examples, including both pilot examples in Table 10 and the archived pilot witness
at 13,194. These prefixes include selected outcomes. They give no new estimate of a frequency.
P3 uses its [supplied prefix and fixed draw](../tsp-coop/fixtures/p3_state.json). The native
main count remains 202 of 225,808 eligible openings among 3,800,000 openings.

## Reproduce

Use the OEE tree containing this directory with the ZTES revision in
[requirements.txt](../../requirements.txt). The manifest was generated under CPython 3.12.14
on Linux. Run from the OEE root in a fresh virtual environment. Use a new output directory
outside the checkout. Each run writes its files once. One worker reduces peak memory.

```sh
python -m pip install -r requirements.txt
python -m pytest -q tests/test_tsp_replay.py
python -B examples/tsp-replay/study.py all ../regenerated --workers 3
python -B examples/tsp-replay/check_records.py ../regenerated --workers 3
```

The 59 records (21 MB) are in [records](records). Replay them directly, one or all (about a
minute and a half with two workers).

```sh
python -B examples/tsp-replay/check_records.py examples/tsp-replay/records --case RR-1-2000
python -B examples/tsp-replay/check_records.py examples/tsp-replay/records --workers 3
```

The complete check prints 59 lines ending in `full replay OK`. The study accepts
`anomaly` and `coop` as subsets. Use `--case` with a single identifier in
[verified.json](verified.json) for a check of one file pair.

## Inspecting individual openings

The [worked example](../../docs/one-decision.md) uses two reports published at the current
opening. A constructor can also read a report published since its previous turn. Withhold
each publication by its (city, opening) key. Test every pair from distinct cities while
keeping all other reports visible. An opening counts once if at least one pair qualifies.

```sh
python -B examples/tsp-replay/show_decision.py RR-1-2000 1851
python -B examples/tsp-replay/show_decision.py RR-1-2000 711
python -B examples/tsp-replay/show_decision.py PR-1-2000 345
```

In the second example the reports were published at opening 709. The third has three
fresh reports and three eligible pairs. In the four prefixes, 6,171 of 58,148 openings
qualify for the test. Eighteen openings have multiple pairs, giving 6,234 pairs
in total. Eleven openings show a joint change, two in the pilot. These selected
prefixes do not estimate the rate in the main study.

The display now checks all reconstructed choices and eligible sets against the record. Earlier versions of the display assumed two reports
published at the current opening. The engine, comparison records and counts are unchanged.

## What was checked

* [capture.py](capture.py) observes the native engines at decision boundaries. The native
  certificate checker remains active. The observer records the first applicable exclusion,
  the G6 path and the G7 sum where applicable. It reconstructs keyed draws and weights
  using the native functions. No optimum is supplied as a stopping target.
* [bridge.py](bridge.py) builds a fixed ZTES model from [common.py](common.py) and the
  relevant [anomaly](anomaly.py), [cooperative](cooperative.py) or [control](control.py)
  functions. They compute the decision from earlier admissions, including indexed changes
  to the dominance frontier and published reports. The C2 draw is computed from the compact
  JSON key in the pure library. P3 supplies its draw directly. Neither execution engine
  consumes the other engine's choices.
* Each record starts with genesis, ontology v1 and criterion v1. One subsequent event covers
  one decision, including its cuts, draw or attempts, result and memory changes. A cooperative
  event includes the reports and the masked alternatives when eligible. The criterion repeats
  the transition and checks additional invariants. It shares transition code with the
  ontology. The native engine supplies the separate implementation for comparison.
* [check_records.py](check_records.py) compares the model with the local source, checks
  lengths, addresses and digests, and invokes full ZTES replay. For the four cooperative
  prefixes it compares every joint-change index with the
  [corrected recount](../tsp-coop/fresh_mask_runs.jsonl). For all four
  [archived witnesses](../tsp-coop/fresh_mask_witnesses.jsonl) it also rebuilds the bounds
  and choices under the old and corrected masks, including the provenance of earlier terms.
  It checks the six rows of Table 10, with P3 kept separate.
* Each `.jsonl.gz` contains the ZTES record. Its `.json` companion holds the native summary
  and record metadata. The manifest binds the uncompressed event lines, their decision
  payloads (the matched native projection, or P3 fixture projection), the summary, event
  count and final address. SHA-256 uses compact sorted JSON, one trailing LF per stream line
  and no LF for the summary. Keep an independently trusted copy of the manifest.

This scope implements [C8](../../protocol/PROTOCOL-COMMON.md#c8-status-of-evidence) at decision
granularity. Replay re-derives the recorded candidates. It does not reconstruct every
instruction, sampled diagnostic or original historical event. Full replay of these records
cannot establish agreement for the full native runs, validate all original cuts or replace
the external anomaly log. Z5 remains the uncertified negative control.
