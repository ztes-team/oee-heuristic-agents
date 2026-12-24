# Reproducing the results of the papers

This repository is the executable supplement of two papers.

* **The base paper**: *A Calculus of Execution for Interacting Binary Relations* (Škarić, Ivanović,
  M. Radenković, Prokhorov, Labus, B. Radenković), preprint, version 8, Zenodo 2026 (all versions:
  https://doi.org/10.5281/zenodo.20474341). It describes these examples in §8.9 and Table 8,
  and relies on them in Table 10. Section, table and theorem numbers below refer to version 8, whose
  labels from version 7 are unchanged.
* **The companion paper**, [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588),
  is available as a Zenodo preprint. The [evidence index](docs/evidence-index.md) follows
  the [version deposited on 16 December 2026](https://doi.org/10.5281/zenodo.25294589).
  See [tsp-coop](examples/tsp-coop/README.md) for the published records, corrected
  count and the opening-based secondary outcome. The scripts in the second part of this
  page provide the other measurements.

The examples of the base paper that run without heuristics (√2, the Dedekind cut, prime witnesses,
factorization, the payment, exact TSP, the ant colony and the eight defects) are reproduced in
[ztes-minimal](https://github.com/ztes-team/ztes-minimal/blob/db8926cf5f105823a6933811b73055a5a445cb97/REPRODUCING.md).

```bash
pip install -r requirements.txt          # Python 3.12 or later; ZTES Minimal at db8926c, the revision the examples were checked with
python -m pytest -q                      # every check below, in about seven minutes
python -m pytest -q -m "not slow"        # a fast subset without the repeated runs by workers, about two minutes
```

Every `run` ends with `R2  replay of N events: OK` (the whole record replayed from the empty prefix)
and `Expect  OK` (the end stated in `system.json` holds). The terms of the output are those of
ZTES; [its glossary](https://github.com/ztes-team/ztes-minimal/blob/db8926cf5f105823a6933811b73055a5a445cb97/docs/glossary.md) gives
them next to the terms of the papers. In particular, the output prints Not Yet for an invocation
that gave no candidate, which the base paper calls Pending.

The executions confirm, on these instances, that the construction is realizable, that every
judgment replays, and that results determined by their inputs do not depend on the schedule. They
make no claim of speed.

## Repair-rule revision

For the companion paper's four- and five-city repair-rule studies, run `python -B examples/rule-revision/verify.py` from the repository root. The [study guide](examples/rule-revision/README.md) links the original evidence, the retrospective activation analysis and the separate prospective result.

## The base paper: §8.9 and Table 8

| Table 8 | Command | What it shows | Events | Tests |
|---|---|---|---|---|
| `vns` | `python -m ztes run examples/vns` | three searchers cooperate through the record on fri26 (optimum 937); the incumbent reaches 937 with seed 7 | 390 | `tests/test_vns.py` |
| `vns-atsp` | `python -m ztes run examples/vns-atsp` | the same on the asymmetric ftv38; the asymmetric neighborhood resolved against the record | 1,195 | `tests/test_vns_atsp.py` |
| `vns-tw` | `python -m ztes run examples/vns-tw` | time windows, precedence and recorded travel times; a late city is False, a premature one Not Yet (in the sense of a goal, Definition 6) | 349 | `test_a_late_city_is_false_and_a_premature_one_not_yet` |
| `vns-hk` | `python -m ztes run examples/vns-hk` | 26 city abstractions compute a Held–Karp bound; the optimality of the incumbent is one admitted event | 934 | `tests/test_vns_hk.py` |
| `vns-adaptive` | `python -m ztes run examples/vns-adaptive` | an agent changes first the ontology, then the criterion of the searchers, on recorded evidence (R1) | 393 | `tests/test_vns_adaptive.py` |
| `cptl` | `python -m ztes run examples/cptl` | a certified obstruction justifies a governed change of the route ontology | 21 | `tests/test_cptl.py` |
| `sat4` | `python -m ztes run examples/sat4` | the two-clause example of §7.1: a checked resolvent is reused after a governed change | 21 | `tests/test_sat4.py` |
| `ksat`, PHP(4,3) | `python -m ztes run examples/ksat/php43` | the record ends in a resolution refutation, checked at every step and again by replay | 174 | `test_the_refutation_is_in_the_record_and_replay_finds_a_forged_step` |
| `ksat`, random 3-CNF, 20 variables, 85 clauses | `python -m ztes run examples/ksat/random20 --workers --config examples/ksat/ztes.yaml` | consensus: a model voted for by every clause, each vote an admission under its own criterion | 460 | `test_consensus_is_the_conjunction_of_the_clause_criteria`, `test_workers_meet_the_expected_end_of_the_committed_instances` |

`--record DIR` keeps a record; `python -m ztes explain DIR N` shows the ground of event N, and
`python -m ztes verify DIR` (or `verify DIR --judgments`) replays it.

**PHP(4,3).** Six clauses are learned. One of them is the empty clause, which ends the refutation,
so five are brought in as new abstractions.

### The rows of Table 10 that rest on this repository

| Contribution | Confirmed here by |
|---|---|
| C1 Two interacting relations | `ksat`: a learned clause changes the logic, the clauses being the criteria; `adapt` changes the control, the decision policy (`test_a_learned_clause_brings_in_its_abstraction_and_the_next_round`, `test_the_change_of_policy_changes_the_course_and_not_the_verdict`) |
| C2 Inseparable substrate | governed changes replayed in `vns-adaptive` and `ksat`; R2 for every example |
| C3 Taxonomy of execution outcomes | the refutation of PHP(4,3): non-convergence certified, not only observed |
| C4 Nondeterminism in the record | in every schedule tested of independent workers, and with workers killed and started again, each lineage has the history it has under the agenda; Theorem K gives this for every fair schedule (`test_the_same_lineages_under_random_schedules_and_killed_workers`; `scripts/trials.py`) |
| C5 Agnosticism | the same Z₀, with no code specific to these examples, executes VNS and CDCL |

## The companion paper

The commands below reproduce measurements for [*Observable, Governable, Cooperative*](https://doi.org/10.5281/zenodo.25294588).
The [evidence index](docs/evidence-index.md) lists the records and expected results.

| Measurement | Command | Time, as the script states it |
|---|---|---|
| the [tsp-zero pilot](results/tsp-zero/README.md) in Sections 5.6 and 6.2, including provenance and paired sign tests from 346 supplied and 314 rerun summaries | `python -B examples/tsp-zero/check_records.py` | |
| the KPI profile of every form of the searchers | `python scripts/profiles.py` | about two minutes |
| the forms over seeds 1–40, on fri26 and ftv38, with and without the chance constraint, the adaptive agent against the fixed forms, the shares of variance of algorithm and environment | `python scripts/sweeps.py` | about twenty minutes |
| runs by workers under random schedules and with workers killed | `python scripts/trials.py` (`--quick`: minutes) | about half an hour |
| execution and both replays of every example, medians of three | `python scripts/timings.py` | |
| CPTL: the native dynamic program, flat samples and checked runs | `python scripts/benchmark_cptl.py` | |
| ksat: native and checked runs, replay, record size | `python scripts/benchmark_ksat.py` | |
| Appendix A.1 and Table 12: the exploratory study with a language model as proposer of repairs (`examples/llm-repair`); runs need ZTES Minimal (its `examples/llm-organize`, at the pinned revision) and the keys of a provider, except the control | tables from the archived records: `ZTES=<checkout> python examples/llm-repair/analysis.py ROOT --out examples/llm-repair/results`; runs: `examples/llm-repair/DESIGN.md` §6 | minutes for the tables |
| the ksat system of any DIMACS formula | `python scripts/ksat_system.py formula.cnf DIR` | |
