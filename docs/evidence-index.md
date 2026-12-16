# Evidence index for *Observable, Governable, Cooperative*

For each main result in the [Zenodo preprint](https://doi.org/10.5281/zenodo.25294589), this index lists
the supporting data, the command that checks the result and the expected output. Terms are explained in the
[glossary](glossary.md). Run the commands with
Python 3.12 or later from the root of a checkout of the revision the paper cites for this repository (Radenković, Prokhorov, et al. 2026a).
The original `main_runs.jsonl` is not part of the checkout; it is an asset of release `v1.1.0` of that
revision. Use the checks that read original rows only with a copy matching the byte count and
digest given below; every other check needs only the checkout.

ZTES Minimal ([ztes-team/ztes-minimal](https://github.com/ztes-team/ztes-minimal)) holds the
substrate, the external-service examples and the language reference; its checks are marked
**ztes-minimal** and run from the root of its checkout at the revision the paper cites for it (Radenković, Prokhorov, et al. 2026b).

## Decision replay (Section 5.6, Table 10)

The [reproduction guide](../examples/tsp-replay/README.md) and
[manifest](../examples/tsp-replay/verified.json) cover 54 short native reruns
(128,731 decisions), four cooperative prefixes (58,148 openings including a pilot) and
one constructed P3 control. The 59 decision records are in `examples/tsp-replay/records`; all
replay in full within that scope (`59` lines ending in `full replay OK`).
The 202 changes in the main study and the original certificate totals remain native.

```sh
python -B examples/tsp-replay/check_records.py examples/tsp-replay/records --workers 3
python -B examples/tsp-replay/study.py all ../regenerated --workers 3
python -B examples/tsp-replay/check_records.py ../regenerated --workers 3
```

## tsp-zero pilot (Sections 5.6 and 6.2)

The [tsp-zero records](../results/tsp-zero/README.md) cover 580 main and 80 comparison jobs.
The deposit distinguishes 346 supplied rows from 314 later native reruns. Run
`python -B examples/tsp-zero/check_records.py` to verify coverage and reproduce the
[analysis](../results/tsp-zero/analysis.txt); it prints
`tsp-zero OK: 660 native records, 346 supplied, 314 rerun. Analysis matches.` All 40 traced A4 runs agree with their main
counterparts. With three and six constructors, 342/352 and 308/323 incumbent improvements
used another constructor's contribution. The paired two-sided sign tests for final tour length
give p = 0.8238 and 0.1153. These are provenance counts and paired outcomes. The separate
tsp-coop study below tests the effect of withholding reports on choices.

## The raw run log

The two H1 checks against the original rows and both versions of `analysis.py` require
`main_runs.jsonl` (165,162,539 bytes) in the repository root. Confirm its hash first.
The public summary checks below run without this file.

| Claim | Data | Command | Expected |
|---|---|---|---|
| The archived log is the original | `main_runs.jsonl` | `sha256sum main_runs.jsonl` (PowerShell: `Get-FileHash main_runs.jsonl`) | `6bd43f3d22866424d906f5ca5d477ace28ede5ddf2332d598ca0891b123506a9` |

## tsp-anomaly (Sections 5.3, 6.3; Tables 8 and 11; Figure 3)

### Interpreting the historical analyses

The frozen reports print `ZTES check: open`, as they stood when the analysis was run. The
bounded ZTES check was made afterwards; see [Decision replay](#decision-replay-section-56-table-10).

The two frozen reports use the original classification. Updating the reference tour costs in
`analysis-exact-complete` leaves that classification in place. Read the results separately.

| Question | Historical observation | Additional check |
|---|---|---|
| Was a prefix of the designated optimal tour excluded? | 1,533 saved G6 examples across 79 runs | 11 feasible witnesses for eight cases preserve the optimal cost with the same suffix. The original certifying prefix is unknown. |
| Was a certificate reported invalid? | The anomaly summary records zero invalid certificates. | Witness substitution checks dominance for the saved examples. It cannot recheck every issued certificate. |
| Did withholding two fresh reports jointly change the choice in ftv38? | The original city mask gave 234 openings. | Masking the individual publications removes 33 and adds one, giving 202 of 225,808 eligible openings. The pilot median remains 3, below 5. PR versus RR is descriptive. |

Run `python -B examples/tsp-anomaly/h1-audit/check_summaries.py` for the witness costs and
the coverage of 1,533 references. Run `python -m pytest -q tests/test_ftv38_evidence.py` for
the native recount summary and the four saved draws. For new runs, see the
[G6 recording example](../examples/tsp-anomaly/h1-audit/README.md#recording-evidence-in-new-runs).

### Reproduction from the source log

| Claim | Data | Command | Expected |
|---|---|---|---|
| H1: the saved certified cuts of the designated optimal tour | `main_runs.jsonl` | `python -B examples/tsp-anomaly/h1-audit/verify_h1.py main_runs.jsonl --check` | `PASS: 1,533 saved G6 cuts marked valid across 79 runs` |
| H1: every saved cut is a G6 dominance with an archived witness | `main_runs.jsonl`, `h1-audit/G6-witnesses.json` | `python -B examples/tsp-anomaly/h1-audit/verify_g6_witnesses.py main_runs.jsonl --check` | `PASS: G6 dominance verified for 8/8 cases on 6 instances, covering 1,533 cuts (1,007 same-run and 526 other-run witnesses)` |
| H2, H3a, H3b, H5, H-W1, H-W2 and the described results (frozen analysis) | `main_runs.jsonl`, `exact_for_runs.json` | `python -B examples/tsp-anomaly/analysis.py --runs main_runs.jsonl --exact examples/tsp-anomaly/exact_for_runs.json --out check` | `check.md` equals `examples/tsp-anomaly/results/analysis.md` |
| The same with the 24-hour exact runs without windows (49 proved optima; seed 103 bounded at 1,635, tour 1,673) | `main_runs.jsonl`, `exact_complete.json` (from `exact_main.jsonl`) | `python -B examples/tsp-anomaly/analysis.py --runs main_runs.jsonl --exact examples/tsp-anomaly/exact_complete.json --out check2` | `check2.md` equals `examples/tsp-anomaly/results/analysis-exact-complete.md` |
| The parameters of every arm | `protocol/tsp_engine.py` | [parameters.md](parameters.md) | — |

## tsp-coop (Sections 5.3.3, 6.2.3, 6.4, Tables 10 and 11)

The [study guide](../examples/tsp-coop/README.md) explains the original
results table and its correction. The counts below are native. The replay command
above checks the four selected prefixes and P3. The [numbering key](glossary.md#numbering-in-frozen-files)
also applies when reading the release documentation.

| Claim | Data | Command | Expected |
|---|---|---|---|
| 202 joint changes in 3,800,000 openings; 225,808 openings with fresh reports from at least two cities; 0 invalid of 91,341,540 checked exclusions | `examples/tsp-coop/fresh_mask_runs.jsonl` | `python -B examples/tsp-coop/summarize_recount.py` | in `main`: `openings` 3800000, `decisions_with_two_fresh` 225808, `exclusion_checks` 91341540, `invalid` 0, `retained` 201, `lost` 33, `gained` 1; `corrected.count` 202, `per_1000` 0.05316, `poisson_upper95_per_1000` 0.06102, pairs PR–RR 20 / 13 / 5 |
| Openings to first improvement and final tour length, PR vs RR | `examples/tsp-coop/fresh_mask_runs.jsonl` | `python -B examples/tsp-coop/summarize_recount.py` | `main.secondary_PR_vs_RR` gives 24 / 13 / 1 and 23 / 14 / 1 (wins / losses / ties), both Holm-adjusted p = 0.19774 |
| Three main examples in Table 10 | `examples/tsp-coop/fresh_mask_witnesses.jsonl` | inspect the new mask for RR/1/1851, RR/1/458 and RR/28/40954 | 27/27/27/18, 10/10/10/10 and 27/27/27/18 |
| All six rows of Table 10, including the two pilot openings and P3 | `examples/tsp-replay/records` | `python -B examples/tsp-replay/check_records.py examples/tsp-replay/records --workers 3` | all 59 records pass, including RR/905/82, RR/905/810 and P3 |

## ksat-sym, the small study (Sections 5.4, 6.1)

Run `python -m pytest -q tests/test_sat_prefixes.py` to check all four stored first-use
records under the installed ZTES in both replay modes (56, 65, 59 and 55 events).
Regenerating the records still requires the original witness environment below.
The portable complete-proof check covers all 12 ordered pairs exactly once, both arms and
all four size groups, including the medians of the individual percentage differences.

| Claim | Data | Command | Expected |
|---|---|---|---|
| The frozen files are those that ran | `examples/ksat-sym/small/FREEZE.json` | the SHA-256 of each listed file | every digest matches |
| 12 refutations, the SAT control, the forged permutation rejected | `examples/ksat-sym/small/results/` | `python -B examples/ksat-sym/small/study.py verify` | 12 lines `UNSAT`, `square-s1-R SAT`, `square-s1-forged REJECTED` |
| The archives of the transfer studies | `schema-transfer/`, `language-transfer/`, `metarule-transfer/` | `python -B examples/ksat-sym/small/verify_archives.py` | `matched 57 files`, `matched 113 files`, `matched 225 files` |
| Recognizer work to first use | `recognizer-comparison/` | `python -B examples/ksat-sym/small/recognizer-comparison/verify_results.py` | the summary, e.g. `h3-s1` R: `total_to_first_direct` 923016 |
| The 24 saved proofs and their costs, on any platform | `complete-proof/` | `python -B examples/ksat-sym/small/complete-proof/verify_proofs.py` | `Verified 24 archived proofs and the saved costs of 12 paired transfers …` |
| The same with the instruction counts recounted | `complete-proof/` | `python -B examples/ksat-sym/small/complete-proof/measure.py --check` | *requires the CPython build recorded in `metarule-transfer/freeze.json` (3.12.16, Windows), with assertions enabled; all 12 pairs match* |
| ZTES rejudges each first use (four witness records) | `results/ztes/` | from `examples/ksat-sym/small`, with ZTES v0.1.2 installed in a separate environment (`pip install -r requirements-witness.txt`): `python ztes_witness.py --result results/h3-s1-R.json --event-index 35 --out report.json --record record.json.gz` | 12 maps and 36 native steps admitted, 56 events; `record_canonical_sha256` `c1bedcd9dfa578095f7ca1ec593bfdbd991d8feb8ebc42413c9de7b1fe2d742d`, as in `results/ztes/h3-s1-R-event36-verification.json` |

## Rule revision (Section 6.6, Appendix A.1)

| Claim | Data | Command | Expected |
|---|---|---|---|
| The five-city revision, the retrospective and the prospective activation | `examples/rule-revision/` | `python -B examples/rule-revision/verify.py` | `verified the saved calls and reproduced results.json`; `reproduced the activation and all paired test outcomes`; `verified the freeze, validation decisions and 30 paired test outcomes` |
| The four-city context study | `examples/rule-revision/` | `python -B examples/rule-revision/verify_four_city.py` | `Verified both freezes, all 20 published four-city receipts, and the original per-call scores.` |

## The ZTES laboratories (Sections 5.1, 6.1, 6.2)

| Claim | Command | Expected |
|---|---|---|
| CPTL, cooperative and adaptive VNS, vns-hk, ksat: the records and their replay | `python -m pytest -q` | all tests pass; [REPRODUCING.md](../REPRODUCING.md) maps each number of the paper to its example, its test and its event count |
| Profiles, sweeps over seeds, schedules, timings | `python scripts/profiles.py`, `scripts/sweeps.py`, `scripts/trials.py`, `scripts/timings.py` | the tables of REPRODUCING.md |

## External services and timings (Section 6.2, Appendix A.2) — ztes-minimal

| Claim | Data | Command | Expected |
|---|---|---|---|
| The quantum records replay without the processor | `examples/quantum-sat*/results/` | `python -m pytest -q tests/test_quantum_sat.py` | all pass |
| The GPU tours (Table 14, usa13509 at 2.23%) | `examples/gpu-tour/results/` (`tsplib-1`, `split-usa-1`, `windows-usa-1`, `usa13509-round0`) | the archived records; every returned tour was judged by `tsplib.py` when it was admitted. A rerun needs Modal credentials and is paid | `windows-usa-1.txt`: `tour 20428412, 2.23% above the optimum 19982859` |
| Central and worker execution times (30 repetitions) | — | `python experiments/time_modes.py --repeat 30` | medians 3–5 ms (central) against 11–19 ms (workers) on the small examples; machine-dependent |
| The language of the specifications | — | `python -m pytest -q tests/test_language.py` | all pass |
