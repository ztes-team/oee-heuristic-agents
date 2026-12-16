# Every study, every run set, every outcome

A ledger of the studies of the companion paper, prespecified and exploratory, kept in this
repository and in [ZTES Minimal](https://github.com/ztes-team/ztes-minimal): their pilots, their
main runs, what was decided after a run was seen, and the outcomes that did not favor a hypothesis.
It answers the question of the JAIR checklist whether results were selected by leaving out runs.
Compiled on 15 December 2026 from the designs, amendments and records named in each row, and
updated to use the section and table numbers in the [Zenodo preprint](https://doi.org/10.5281/zenodo.25294589). Terms
are explained in the [glossary](glossary.md).

<a id="preregistered-experiments"></a>
## Prespecified experiments

The main TSP protocols were frozen in version control without public registration.
The designs retain their original wording. The rows below describe changes and limitations.

| Study | Pilots | Main runs | Decided after seeing runs | Outcomes against a hypothesis or the plan | Reported |
|---|---|---|---|---|---|
| [tsp-zero](../examples/tsp-zero/DESIGN.md) | A0 and A1, draw seeds 1–3, 10⁶ evaluations each (6 runs) | 580 main runs (180 instance, 400 family including A1−) and 80 of Amendment 2 (40 traced A4 and 40 A4-iso). [The deposited records](../results/tsp-zero/README.md) comprise 346 supplied rows and 314 later native reruns | Amendment 1: runs native, target and budget changed; Amendment 2: A4-iso added during the main runs, after A4 had run on seeds 1–13 | H4b found no significant advantage for sharing. H-W median yield rose again after width 250. The analysis script came after the runs. The ZTES check of seeds 1–3, the share rediscovered and the causal measure of provenance remain open (*Note on the analysis*) | the pilot of tsp-anomaly and tsp-coop; §5.6, §6.2 |
| [tsp-anomaly](../examples/tsp-anomaly/DESIGN.md) | window seed 100, half-widths 250 and 750, draw seeds 901–903, every arm and GVNS (60 runs) | 1,480 native runs at 10⁸ operations (880 of Q1, 600 of Q2) and 50 HiGHS computations | Amendment 1 (nine changes, among them the budget, the decision rule of H2–H3b and the ZTES check after the main runs); the exact values for the five instances without windows completed after the analysis (decision 4) | the frozen script rejected H1 as written (every certified cut on the designated tour flagged); H3a: no reliable difference (31 against 29); H-W2 not supported, as the pilot had indicated and the authors recorded before the main runs | §5.3, §6.3, Tables 8 and 11, Figure 3 |
| [tsp-coop](../examples/tsp-coop/README.md) | first pilot RR and PR, seeds 901–903 (6 runs, one joint change in 300,000 openings); second pilot, seeds 904–906 (6 runs) | 76 runs, RR and PR on seeds 1–38 | Amendment 1 after the first pilot: start tour, gate for HC1; the fresh-report mask corrected after the analysis (234 joint changes became 202) | HC1 is descriptive (pilot median 3, threshold 5). HC2 remains open for contributions outside G7 exclusions. First improvement was measured in openings although the design specified operations. | §5.3.3, §6.2.3, §6.4, Tables 10 and 11 |
| [tsp-replay](../examples/tsp-replay/README.md) | — | 54 short tsp-anomaly runs, four tsp-coop prefixes and P3 | the small budget (20,000 operations) chosen after the analysis, from the engine tests | none: all 59 records agree with the native reruns and replay | §5.6 |
| [ksat-sym, small study](../examples/ksat-sym/small/README.md) | — | 12 transfers in two arms (24 proofs), 8 recognizer runs, four ZTES first-use records | frozen in local commit f67c75a before the target runs (`FREEZE.json`) | on all four inputs the recognition time plus solver time exceeded the solver time of B | §5.4, §6.1 |
| [ksat-sym, growth and masking](../examples/ksat-sym/DESIGN.md) | — | not run | — | the comparisons of growth in n and of masking levels remain open; Amendment 2 is a draft | §5.4 |
| [tsp-repr](../examples/tsp-repr/DESIGN.md), [llm-propose](../examples/llm-propose/DESIGN.md) | — | not run | — | designs only | §7.2 |

## Exploratory studies

Not preregistered: arms and controls were added as results came in, and the paper says so for each.

| Study | Runs | Added after seeing results | Reported |
|---|---|---|---|
| [llm-repair](../examples/llm-repair/DESIGN.md) (with `llm-organize` of ZTES Minimal) | 192 runs on four instances of 20–40 cities and a series of twenty 30-city instances | further arms, and the random control R6 after the first comparisons | Appendix A.1, Table 12 |
| [llm-mfe](../examples/llm-mfe/DESIGN.md) | calls on the series of twenty instances, summarised in its §1 as a hint, not a result | — | not in the manuscript |
| [rule-revision](../examples/rule-revision/README.md) | the four-city context study (15 + 5 model calls), the five-city revision, its retrospective tie-break and a prospective transfer, and the context pilots v1–v6 | the activation criterion changed retrospectively, then fixed before the prospective instance, as the README states | Appendix A.1 |
| quantum processors ([`quantum-sat`](https://github.com/ztes-team/ztes-minimal/tree/main/examples/quantum-sat), [`quantum-sat-core`](https://github.com/ztes-team/ztes-minimal/tree/main/examples/quantum-sat-core), [`quantum-sat-scale`](https://github.com/ztes-team/ztes-minimal/tree/main/examples/quantum-sat-scale)) | one QAOA call and its control (`quantum-sat`); core: 2 instances (8 stalls) on processors and 20 (89 stalls) on a simulator, then 15 instances (60 stalls) with cores of 16 on three processors; scale: four formulas on three processors, two runs, and a repeated job with error suppression | the classical greedy control with the same 256 evaluations, after the 60-stall results (*A fair classical control* in its DESIGN) | Appendix A.2.1, Table 13 |
| GPU routing ([`gpu-tour`](https://github.com/ztes-team/ztes-minimal/tree/main/examples/gpu-tour)) | two probes of 20 instances that fixed the call; TSPTW benchmarks (40 and 25 instances), renumbered calls on 25, TSPLIB on a T4 (64 rows) with a size diagnosis on T4, L4 and A100, and usa13509 by bisection (48 calls) | the renumbered parallel calls and the splits, each after the preceding runs | Appendix A.2.2, Table 14 |

## Runs not listed

Besides these, the authors made development tests of the code, before ZTES reached its present
scope, and repeated runs after a fault was found and corrected; a repetition is reported where the
design requires it (for example, change 8 of Amendment 1 of tsp-anomaly). For tsp-zero, 314 jobs
whose records were not preserved were run again natively with the unchanged drivers; the
[deposit](../results/tsp-zero/README.md) keeps them apart from the 346 preserved rows. The authors know of no
other runs of these studies.

## Laboratories

The laboratories (`vns`, `vns-atsp`, `vns-tw`, `vns-hk`, `vns-adaptive`, `cptl`, `sat4`, `ksat`) are
deterministic ZTES systems. Each has one expected end, checked by its tests, and the scripts in
`scripts/` report every seed they sweep ([REPRODUCING](../REPRODUCING.md)).

## Parameters explored before the final runs

The settings tried in the pilots, and what each pilot fixed, are in
[parameters.md](parameters.md#settings-explored-before-the-final-runs).
