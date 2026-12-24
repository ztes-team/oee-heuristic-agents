# Changelog

Section, table and theorem numbers refer to version 8 of the base paper, *A Calculus of Execution
for Interacting Binary Relations* (all versions: https://doi.org/10.5281/zenodo.20474341). The companion
paper, [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588), is available on Zenodo.

## Unreleased

* The map is the same page as in ZTES Minimal again: it names the fifth repository, OEE Evolutive
  Consensus, and the studies X18 and X22. `LICENSE` names the ZTES team, the author of the software.
* The base paper is cited by version 8 of its preprint on Zenodo (all versions: https://doi.org/10.5281/zenodo.20474341),
  in place of version 6 (https://doi.org/10.5281/zenodo.24665076). Versions 7 and 8 keep the section,
  theorem and table numbers of version 6, so §8.9, Table 8 and Table 10 are the same; version 8 cites
  this repository as version 1.1.0. Changed in the README, REPRODUCING, `CITATION.cff`, `.zenodo.json`
  and `docs/tests.md`.
* Milan Škarić and Aleksandar Ivanović (Enon Solutions, Belgrade) join the authors in `CITATION.cff`
  and `.zenodo.json`, in the byline order of the base paper; released versions keep their authors.
* README reference 5 (Facta Universitatis) links the article page; its DOI does not resolve yet.
* The 20 keywords in `CITATION.cff` and `.zenodo.json` lead with ZTES, the OEE calculus, evolutive systems,
  adaptive agents and deterministic replay. Acronyms are added (VNS, TSP, TSPTW, SAT, CDCL), and
  explainable AI is added beside counterfactual analysis.
* Link the [companion preprint](https://doi.org/10.5281/zenodo.25294588) in the documentation and citation metadata.
  The [16 December 2026 version](https://doi.org/10.5281/zenodo.25294589) fixes the numbering used for cross-references.

* Manuscript v10.91. The [tsp-coop guide](examples/tsp-coop/README.md) distinguishes
  the measure specified in the design from the opening count used in the analysis. It
  gives the corrected HC1 count and the scope of HC2. Tests check the 38 paired seeds
  and the two reports and choice in a single ZTES event. The experimental code, original
  protocols, results, records and release identifiers are unchanged.
* `show_decision.py` now withholds reports by city and publication opening, displays
  every distinct-city pair and checks the reconstructed worlds against the record.
  This corrects the display for earlier publications and larger sets of fresh reports.
* The glossary and worked decision distinguish a joint effect on a choice from joint
  derivation. The PHP references distinguish the construction, its verification and the
  empirical first-use study.

* Version 1.1.0 is archived on Zenodo as 10.5281/zenodo.25255924; ZTES Minimal 0.1.4, which contains the
  pinned revision db8926c, as 10.5281/zenodo.25256193 (`CITATION.cff`, `DATA-AVAILABILITY.md`, README).
* `DATA-AVAILABILITY.md`: `main_runs.jsonl` is an asset of the GitHub release `v1.1.0` only; the Zenodo
  archive of the release holds the repository, and no separate Zenodo dataset was made.
* References to the companion paper follow manuscript v10.90, which numbers definitions and propositions
  within sections: documentation, designs, study READMEs and tests. Four files frozen by SHA-256 before
  the runs keep their numbers, and the glossary maps them. Section references to the tsp-zero pilot, the
  ksat-sym growth study, `llm-mfe` and the laboratories match v10.90.
* Earlier manuscript versions are no longer named: `docs/appendix-a-v10_75.md` is now
  `docs/appendix-a-extended.md`, the extended Appendix A to which the paper refers;
  `examples/rule-revision/four-city-appendix-v10_39.txt` is now `four-city-study.txt`; the redirect
  `docs/Evidence-index-v10_62.md` is removed.

## 1.1.0 (2026-12-15)

* Version 1.1.0 archives the revision cited by the companion paper. The metadata name the paper by its
  current title, and the original run log `main_runs.jsonl` is an asset of this release.

* `docs/appendix-a-v10_75.md`: the full text of the paper's Appendix A in manuscript v10.75,
  archived before the appendix was shortened; linked from `DATA-AVAILABILITY.md`.

* `DATA-AVAILABILITY.md`: every deposit of both repositories, its revision, license and limitations;
  the paper refers to it in place of a long statement.

* The [tsp-zero deposit](results/tsp-zero/README.md) separates 346 supplied records from
  314 later native reruns. Its checker verifies coverage, paired results and the pilot analysis.

* `docs/all-runs.md`: every study and run set of the companion paper, preregistered and exploratory,
  with its pilots, the decisions taken after runs were seen and the outcomes against a hypothesis.
* `docs/parameters.md`: the settings explored in the pilots, the runs spent and what each fixed.

* `docs/one-decision.md` and `examples/tsp-replay/show_decision.py`: one cooperative decision (opening
  1,851 of RR seed 1, Table 10) from the stored ZTES event to the paper, recomputed and replayed.
* `docs/map.md`, the same page in both repositories: the four papers and the two repositories.
* README: an *Executed* column (ZTES, native, or native with ZTES replay of a sample).

* `docs/glossary.md`: the terms of the companion paper and of this repository (where a result was
  computed, outcomes of an invocation, units and their warrant, anomaly, cooperation, the arms and
  the SAT study), linked to the glossary of ZTES Minimal for the calculus.
* The evidence index is `docs/evidence-index.md`; `docs/Evidence-index-v10_62.md` points to it.
* README: three ways in (reading the paper, running a system, checking a number).

* Tests: every run by workers waits up to 300 s, as the ksat tests already did. Under parallel load
  the default 60 s of `workers.run` expired in two VNS tests that pass when run alone.

* `examples/tsp-replay` compares native and ZTES decisions for 54 short runs and four
  cooperative prefixes. The P3 fixture is a separate control. The records include the active
  specifications and a manifest for replay. Full-scale results are native. The 59 records are
  committed in `examples/tsp-replay/records`; regenerated from the inputs under CPython 3.13 they are
  byte-identical to the manifest, which was made under CPython 3.12.

* Records, results and documentation, the release assets included, are licensed under CC BY 4.0
  (`LICENSE-DATA.md`); the code stays under MIT. Third-party instances and the text returned by language
  models keep their own terms.
* ZTES Minimal pinned at revision db8926c: the replay checks hold under `python -O`, `verify` rejects
  missing, empty or gapped records, and the disk record no longer evicts history. The examples and
  tests give the same records as with 0c29c17.
* `verify_proofs.py` requires all 12 ordered pairs, the four groups and the percent medians, with checks
  that also hold under `python -O`. New tests: the four SAT first-use prefixes, the ftv38 draws and
  recount, the public H1 summaries, opt-in G6 evidence for new runs, and the first decision after the
  policy revision in random20.

* `pytest -m "not slow"`: a fast subset of the tests (`tests/conftest.py`); the full suite and CI run all.
  `examples/ksat-sym/small/complete-proof/verify_proofs.py` checks the 24 proofs and their saved costs on
  any platform (`tests/test_complete_proof.py`); only the recount of instructions needs the frozen interpreter.
* ZTES Minimal pinned at revision 0c29c17 instead of v0.1.2: one version of the substrate for every
  example, with the external services and the language reference (all tests pass on it). The ksat-sym
  witness records keep v0.1.2 through their own `requirements-witness.txt`. README, REPRODUCING and
  the evidence index follow; key files are ignored; current GitHub actions.
* `docs/Evidence-index-v10_62.md`: for each main result of the companion paper, the data, the command
  that checks it and the expected output, each run on 15 December 2026.
* `docs/adaptive-constructs.md`: the experiments in the terms of Part II of the ZTES language reference
  (patterns and anti-patterns with origin and warrant, matches, analogies, adaptive transformations),
  each marked as executed in ZTES or native; linked from the README.
* `docs/parameters.md`: every setting of tsp-anomaly, tsp-coop and the small ksat-sym study, where it
  is fixed and how it was chosen, and the counter-based draws; linked from the README.
* The co-authors’ `jair-v10.62` patch added the small `ksat-sym` study (schema, language and
  metarule transfer, recognizer comparison, complete proof), `rule-revision` (four- and five-city
  studies, language-model context pilots, the ZTES replay lab), the H1 audit of `tsp-anomaly`, and the
  recount of `tsp-coop` with the corrected mask (202 joint changes in place of 234).
* After the patch: links of the replay lab point to ztes-minimal at 3dd8b71, the small `ksat-sym` study
  is linked from the README and its design, the local freeze commit f67c75a is explained (checked by
  `FREEZE.json`), and the 24-hour exact runs of the instances without windows are added
  (`exact_main.jsonl`, `exact_complete.json`, `results/analysis-exact-complete.*`): seed 101 proved
  optimal at 1,643, seed 103 bounded (1,673 / 1,635); no hypothesis changes.
* `tsp-anomaly` and `tsp-coop`: results of the 1,556 main runs (native), `analysis.py` run unchanged (`examples/tsp-anomaly/results`), with the decisions of the
  authors after the runs recorded in the designs: the order of the analysis and the ZTES check, the
  judgment of H1 by invalid certificates, and the two instances without windows measured against the
  best tour known. The records go to Zenodo with the release.
* README: the FUEE paper, where a large part of the calculus is published, and `ksat` as the
  execution of its evolutive consensus.
* README as an entrance: one sentence, the flow in one line, what ZTES Minimal is, the table
  "Start here", and the examples in three groups (laboratories, preregistered experiments,
  exploratory studies and designs) with their status and sections of the companion paper. The
  paragraphs on each laboratory move, unchanged, to `docs/laboratories.md`. The common protocol,
  the library and the changelog are linked from the README; every document is at most three clicks
  from it, checked by `tests/test_docs.py` with every relative link and heading.
* `examples/llm-repair`: an exploratory study, not preregistered, of a language model that proposes
  where to repair a stuck tour, against random sets through the same machinery (companion paper
  §6.6, Table 11): the series of twenty instances of 30 cities, the job lists of every round, the
  probe of where, the analysis that regenerates the tables from the records, the tables and the log
  of the rounds. It runs the example `llm-organize` of ZTES Minimal (external services, development
  branch). The preregistered `llm-propose` is a different experiment.
* `examples/llm-mfe`: the design (step 0) of Map–Filter–Emit over the record, with a language model as
  one cheap, non-deterministic mapper.
* The base paper is cited by its preprint on Zenodo, version 6
  (https://doi.org/10.5281/zenodo.24665076), in place of version 4 on Preprints.org, whose DOI is
  not yet active. Section, theorem and table numbers are the same. Changed in the README,
  REPRODUCING, `CITATION.cff`, `.zenodo.json` and `docs/tests.md`.

## 1.0.3 (2026-11-27)

https://doi.org/10.5281/zenodo.24608970

No example and no record changed, and the same checks pass. The wording follows the revised text of
the base paper.

* `requirements.txt` pins ZTES v0.1.2 (https://doi.org/10.5281/zenodo.24608321), whose code is that of 0.1.1; the links to its
  documentation point to that release, whose experiment E7 and glossary state what a finite record
  shows about Theorem 4.
* A claim that every lineage has the same history names the fair schedules of Theorem K; `ksat`
  states its conditions: no merge or boundary stream, and each governing change, a learned clause or
  the change of policy by `adapt`, at the same position of its lineage (K2). Claims from runs name
  the schedules tested.
* C3 of Table 10 is the taxonomy of execution outcomes.

## 1.0.2 (2026-11-26)

https://doi.org/10.5281/zenodo.24566524

No example and no record changed: the same plans give the same records, and the same checks pass.
What changed is the version of ZTES, how the repository refers to the two papers, and the
documentation.

**The papers**
* The README names both papers in a new section, "The two papers": the base paper by its new title
  and version 4 of the preprint, the companion paper by its title, in preparation. `CITATION.cff`
  and `.zenodo.json` cite the same.
* "The paper" no longer stands for two papers. References to the base paper give its v4 numbers
  (§8.9 and Table 8 for the examples, §7.1 for `sat4`). References to the companion paper give no
  numbers, because its numbering is not final; the scripts print their results under descriptive
  headings instead of table numbers.
* The `DESIGN.md` files of `vns`, `vns-atsp`, `vns-tw`, `vns-hk` and `vns-adaptive` no longer say
  that the examples are not in the base paper: it lists them in §8.9 and Table 8.
* "The same record under every schedule" now reads "the same history of every lineage under every
  schedule", which is what Theorem K gives and the tests check; the order of the whole record may
  differ (README, the `DESIGN.md` of `vns` and `ksat`, the notes in `system.json`).

**Documentation**
* `REPRODUCING.md`: every result of both papers that comes from this repository, with its command
  and its test.
* README: "Before you start" with the eight terms needed to read the output, "Repository layout"
  and "References". The table of tests moved to `docs/tests.md`.
* `ksat`, PHP(4,3): six clauses are learned and the sixth is the empty clause, so five are brought
  in as abstractions.
* `examples/vns-tw/DESIGN.md` reports a third execution of the asynchronous trials, on ZTES 0.1.1:
  4 of the 9 combinations changed their final tour with the schedule, and the shares of the variance
  were 23 %, 23 %, 0 % and 54 %. The asynchronous form depends on the schedule by design.

**ZTES**
* `requirements.txt` pins ZTES v0.1.1 (https://doi.org/10.5281/zenodo.24563789) instead of commit
  78153ed, and the links to its documentation point to that release. ZTES 0.1.1 fixes a race in the
  coordinator of workers: an abstraction brought in during a run, as a learned clause of `ksat` is,
  could be left uninvoked when the run was judged terminal. It also classifies case 3 of the eight
  defects as S1.2. Records under the agenda are unchanged.

## 1.0.1 (2026-11-21)

https://doi.org/10.5281/zenodo.24419725

* Scripts for every result that rests on many runs: `sweeps.py` (the forms over many seeds) and
  `trials.py` (workers under random schedules and with workers killed), with their tests
  (`tests/test_scripts.py`).

## 1.0.0 (2026-11-21)

https://doi.org/10.5281/zenodo.24416247

* `vns`, `vns-atsp`, `vns-tw`, `vns-hk`, `vns-adaptive`: cooperative variable neighborhood search,
  the asymmetric neighborhood and the certificate relative to the record, time windows under a
  recorded environment, Held–Karp city abstractions, and an adaptive agent.
* `cptl`, the exact reference case, with a native dynamic program; `sat4`, the two-clause worked
  example; `ksat`, k-SAT as evolutive consensus, every clause an abstraction.
* `scripts/profiles.py` (the KPI profiles), `scripts/timings.py` (the run and both replays of every
  example), `scripts/benchmark_cptl.py`, `scripts/benchmark_ksat.py` and `scripts/ksat_system.py`.
* ZTES pinned at commit 78153ed.
