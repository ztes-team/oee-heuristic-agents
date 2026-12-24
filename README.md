# OEE Heuristic Agents

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24416246.svg)](https://doi.org/10.5281/zenodo.24416246)

**Heuristic agents in the OEE calculus of execution: a metaheuristic or a solver runs as interacting
abstractions over one append-only record, so what it knows, how it changes its strategy and what
its agents share are admitted events that replay.**

```
heuristic → its steps as abstractions: ω proposes, τ admits → one record C → replay (R2)
   certificates, learned units and their warrant · changes of strategy (R1) · use of another agent's units
```

> **One work in two repositories.** [ZTES Minimal](https://github.com/ztes-team/ztes-minimal) is
> the substrate that executes the OEE calculus (Axiom 0, the one record, R1, R2, workers, external
> services), with a guided tour, a glossary, the language reference and the examples of the base
> paper. **This repository** holds the heuristic systems and the experiments of the companion paper,
> and runs on ZTES Minimal installed as a package at the revision pinned in `requirements.txt`.
> Read the theory there; run the heuristics here.

## Three ways in

* **You are reading the paper.** The [map](docs/map.md) shows how the papers and the two
  repositories fit together; [one decision](docs/one-decision.md) follows one cooperative choice
  from the stored event to Table 10; [the two papers](#the-two-papers) says what each paper takes from
  here; the [glossary](docs/glossary.md) gives the terms of the companion paper (warrant,
  certificate, fresh report, the arms Z0–Z5); [laboratories in brief](docs/laboratories.md) gives
  each laboratory in a paragraph.
* **You want to run or write a system.** Read the ZTES Minimal
  [guided tour](https://github.com/ztes-team/ztes-minimal/blob/main/docs/tour.md), then run
  [`vns`](examples/vns/DESIGN.md), the smallest laboratory (`python -m ztes run examples/vns`), and
  follow [writing a system](https://github.com/ztes-team/ztes-minimal/blob/main/docs/writing-a-system.md).
* **You want to check a number.** [DATA-AVAILABILITY.md](DATA-AVAILABILITY.md) says where every
  deposit is, under which license and with which limitations. The [evidence index](docs/evidence-index.md) gives, for each main
  result, the data, the command and the expected output; the [ledger of runs](docs/all-runs.md)
  lists every study and run set, with the outcomes that went against a hypothesis; [REPRODUCING.md](REPRODUCING.md) does the
  same for every result of both papers.

## Start here

| What would you like to do? | Where to start |
|---|---|
| Run a laboratory: cooperative VNS, a Held–Karp bound, an adaptive agent, clause learning as evolutive consensus | [Laboratories](#laboratories-release-103) · [in brief](docs/laboratories.md) |
| See the designs and their status | [Prespecified experiments](#prespecified-experiments) · [common protocol](protocol/PROTOCOL-COMMON.md) |
| See the study with a language model as proposer | [`llm-repair`](examples/llm-repair/DESIGN.md) · [log of the rounds](examples/llm-repair/LOG.md) |
| Follow a repair rule from a missed move to a checked revision | [Four- and five-city evidence, native traces and offline checks](examples/rule-revision/README.md) |
| Look up a general unit that the agents start from | [Library G1–G15](library/README.md) |
| Check a result of a paper | [Commands, expected results and tests](REPRODUCING.md) · for the companion paper: [evidence index](docs/evidence-index.md) (data, command and expected output of each main result) |
| Run the examples | [Running](#running) |
| See what a test shows, or what changed | [Tests](docs/tests.md) · [Parameters](docs/parameters.md) · [Changelog](CHANGELOG.md) |
| Read the experiments as patterns, analogies and adaptive changes | [The experiments in the terms of the ZTES language](docs/adaptive-constructs.md) |
| Learn the calculus first | ZTES Minimal: [guided tour](https://github.com/ztes-team/ztes-minimal/blob/main/docs/tour.md) · [glossary](https://github.com/ztes-team/ztes-minimal/blob/main/docs/glossary.md) · [writing a system](https://github.com/ztes-team/ztes-minimal/blob/main/docs/writing-a-system.md) |
| See another study on the same substrate | **Seobe** in OEE History and Creation ([map](docs/map.md#repositories)): the transformation of an eschatological criterion under evolutive consensus, with the synergy of a configuration as a KPI abstraction |

## The examples

### Laboratories (release 1.0.3)

All executed in ZTES: every run is a record that replays.

| Example | Method | Abstractions | Events | What it shows |
|---|---|---|---|---|
| [`vns`](examples/vns/DESIGN.md) | VNS by three cooperating searchers on fri26 (optimum 937) | 5 | 390 | every loop is interaction through the record; a local optimum is a certificate; the same history under every schedule |
| [`vns-atsp`](examples/vns-atsp/DESIGN.md) | the same on ftv38 (asymmetric, optimum 1,530) | 5 | 1,195 | a neighborhood that keeps the direction of arcs; the lifting does not change |
| [`vns-tw`](examples/vns-tw/DESIGN.md) | the same with time windows, precedence and a recorded environment | 8 | 349 | late is False, premature is Not Yet; a chance constraint and its audit; three sources of chance in one record |
| [`vns-hk`](examples/vns-hk/DESIGN.md) | the searchers beside 26 cities computing a Held–Karp bound | 33 | 934 | heterogeneous agents; optimality of 937 as one admitted event; 18 rounds aimed at the incumbent, 330 without |
| [`vns-adaptive`](examples/vns-adaptive/DESIGN.md) | the searchers and an agent that changes their form | 6 | 393 | a change of strategy authorized by evidence in the record, in force at the same position under every schedule |
| [`cptl`](examples/cptl/DESIGN.md) | parity and a strict budget along a path | 3 | 21 | a certified obstruction, and a governed change that builds the optimum from it |
| [`sat4`](examples/sat4/DESIGN.md) | propagation and resolution on two 4-CNF clauses | 6 | 21 | a checked resolvent reused after a governed change |
| [`ksat`](examples/ksat/DESIGN.md) | clause learning, every clause an abstraction: PHP(4,3) and a random 3-CNF | 5 + one per clause | 174, 460 | evolutive consensus of the FUEE paper [5]: a model voted by every clause, or a checked refutation; learned clauses brought in under governance |

Each laboratory in a paragraph, with its main numbers: [docs/laboratories.md](docs/laboratories.md).

<a id="preregistered-experiments"></a>
### Prespecified experiments

The [common protocol](protocol/PROTOCOL-COMMON.md) and individual designs record the
plans, pilot amendments and subsequent analyses. The main TSP protocols were frozen in
version control without public registration (§5.6). The [study ledger](docs/all-runs.md)
documents departures from the plans. References follow the [Zenodo preprint](https://doi.org/10.5281/zenodo.25294589).
The [numbering key](docs/glossary.md#numbering-in-frozen-files) maps earlier labels.

| Example | Question | Status | Executed | Companion paper |
|---|---|---|---|---|
| [`tsp-zero`](examples/tsp-zero/DESIGN.md) | can agents that hold only general units find and certify knowledge on ftv38 with time windows? | pilot of tsp-anomaly and tsp-coop. [346 supplied records and 314 reruns](results/tsp-zero/README.md) | native | §5.6, §6.2 |
| [`ksat-sym`](examples/ksat-sym/DESIGN.md) | do agents recognize and use the symmetry of PHP(n+1, n)? | Amendment 1; [small study](examples/ksat-sym/small/README.md) run (four PHP formulas, transfers); growth and masking comparisons open | native; [ZTES replay of four first-use prefixes](examples/ksat-sym/small/README.md#ztes-checks-of-the-observed-uses) | §5.4, §6.1, Table 9 |
| [`tsp-anomaly`](examples/tsp-anomaly/DESIGN.md) | what does a recognized anomaly yield, from zero? | main runs done and analysed | native; [ZTES replay of 54 short runs](examples/tsp-replay/README.md) | §5.3, §5.6, §6.3, Table 11 |
| [`tsp-coop`](examples/tsp-coop/README.md) | when does shared knowledge change a constructor's decision? | [202 joint changes](examples/tsp-coop/fresh_mask_summary.json), descriptive HC1 comparison, partial HC2 check | native; [ZTES replay of four prefixes and P3](examples/tsp-replay/README.md) | §5.3.3, §5.6, §6.2.3, §6.4, Tables 10–11 |
| [`tsp-repr`](examples/tsp-repr/DESIGN.md) | does recognition give back what an encoding hides? (eil51) | not run | — | §7.2 |
| [`llm-propose`](examples/llm-propose/DESIGN.md) | may a language model's exclusions prune under the warrant rule? | not run | — | §3.4, §7.2 |

The agents start from the [library of general units G1–G15](library/README.md) (§4.5, Table 7).

### Exploratory studies and designs

| Example | What it is | Status | Executed | Companion paper |
|---|---|---|---|---|
| [`llm-repair`](examples/llm-repair/DESIGN.md) | a language model proposes where to repair a stuck tour, against random sets through the same machinery | not preregistered; run and analysed (192 runs) | ZTES, with the model's replies recorded at the boundary | Appendix A.1, Table 12 |
| [`llm-mfe`](examples/llm-mfe/DESIGN.md) | Map–Filter–Emit over the record, with a language model as one cheap mapper | design | — | not in the manuscript |

`llm-repair` runs the example `llm-organize` of ZTES Minimal with its external services. All
examples run on ZTES Minimal at revision db8926c, pinned in `requirements.txt`.

## The two papers

This repository is the executable supplement of two papers.

* **The base paper**: *A Calculus of Execution for Interacting Binary Relations* (Škarić, Ivanović,
  M. Radenković, Prokhorov, Labus, B. Radenković), preprint, version 7, Zenodo 2026,
  https://doi.org/10.5281/zenodo.25579819 [1]. It defines the calculus that ZTES executes,
  describes these examples in §8.9 and Table 8, and relies on them in Table 10 (its contributions
  and their executable confirmation). Section, table, theorem and corollary numbers in this
  repository, wherever a paper is not named otherwise, refer to version 7 of this paper.
* **The companion paper** [2], [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588),
  is a Zenodo preprint by M. Radenković, S. Prokhorov, A. Labus and B. Radenković.
  It classifies uses of heuristic knowledge by origin, warrant and scope. The
  [evidence index](docs/evidence-index.md) links each main result to its records and checks.

The calculus also stands in two peer-reviewed journals: the substrate in *Systems* [4], and a large
part of the calculus in *Facta Universitatis, Series: Electronics and Energetics* [5] (the FUEE paper,
[the article on the journal's site](https://casopisi.junis.ni.ac.rs/index.php/FUElectEnerg/article/view/14966)).
Its evolutive consensus, a composite criterion τ = τ₁ ∧ … ∧ τₘ that grows under governance, is what
[`ksat`](examples/ksat/DESIGN.md) executes: every clause is an abstraction with authority over that
clause alone, and learned clauses are brought in as new abstractions.

[`REPRODUCING.md`](REPRODUCING.md) gives, for both papers, every result that comes from this
repository, the command that produces it and the test that checks it.

## Before you start

The examples are systems for [ZTES](https://github.com/ztes-team/ztes-minimal), and their output is
that of ZTES. If the calculus is new to you, read first, in ztes-minimal:

* [`docs/tour.md`](https://github.com/ztes-team/ztes-minimal/blob/db8926cf5f105823a6933811b73055a5a445cb97/docs/tour.md): one invocation
  from start to finish, the base paper mapped to the code;
* [`docs/glossary.md`](https://github.com/ztes-team/ztes-minimal/blob/db8926cf5f105823a6933811b73055a5a445cb97/docs/glossary.md): the
  terms of the papers next to those of the output;
* [`docs/writing-a-system.md`](https://github.com/ztes-team/ztes-minimal/blob/db8926cf5f105823a6933811b73055a5a445cb97/docs/writing-a-system.md):
  the files of an abstraction, which every example here follows.

Eight terms are enough to read this page; the [glossary](docs/glossary.md) has the rest:

| Term | Meaning |
|---|---|
| record, C | the one append-only sequence of admitted events; everything a step reads is in it |
| abstraction | one lifted relation: an ontology that proposes and a criterion that admits |
| ontology [ω] | proposes the next candidate from the record, or gives ⊥ (no candidate) |
| criterion [τ] | a Boolean predicate on the preceding prefix and the candidate: admitted or refused |
| Not Yet | the output's name for an invocation that gave no candidate (Pending in the base paper); vns-tw also uses Not Yet for a premature city, in the sense of a goal |
| governed change | a new version of a specification, admitted as an event; in force from that event (R1) |
| R2 | replay: every event re-derived and re-judged on its own prefix |
| workers | one process per abstraction instead of the agenda; for results determined by their inputs, every lineage has the same history under every fair schedule (Theorem K), as in every schedule tested |

## Running

Python 3.12 or later.

```
pip install -r requirements.txt               # ZTES Minimal at db8926c from GitHub, the revision the examples were checked with
python -m ztes run examples/vns               # under the agenda: the report, R2 and the expected end
python -m ztes run examples/vns --workers     # phase 3 by one worker per abstraction
python -m ztes run examples/vns --record DIR  # keep the record; then: python -m ztes explain DIR 220
python -m ztes run examples/vns-atsp
python -m ztes run examples/vns-tw         # about 7 s, and as long for R2
python -m ztes run examples/vns-tw --record DIR && python -m ztes verify DIR --judgments
                                              # R2 by re-judging the recorded steps only: 0.65 s
python -m ztes run examples/vns-hk
python -m ztes run examples/vns-adaptive
python -m ztes run examples/cptl
python -m ztes run examples/sat4
python scripts/benchmark_cptl.py               # native DP, flat samples and checked OEE runs
python -m ztes run examples/ksat/php43         # UNSAT: a refutation; six clauses learned, the empty one ends it,
                                              # so five are brought in as abstractions
python -m ztes run examples/ksat/random20 --workers --config examples/ksat/ztes.yaml
                                              # about ninety workers; the record in memory
python scripts/ksat_system.py formula.cnf DIR  # the ksat system of any DIMACS formula
python scripts/benchmark_ksat.py               # native and checked runs, replay, record size
python scripts/timings.py                      # run and both replays of every example, medians of three
python -m pytest
python scripts/profiles.py                    # the KPI profiles of every form, about two minutes
python scripts/sweeps.py                      # the forms over many seeds (companion paper), about twenty minutes
python scripts/trials.py                      # schedules and killed workers, about half an hour (--quick: minutes)
```

`scripts/sweeps.py` runs every form once per seed under the agenda and reads its indicators from the
record: the forms on fri26 and ftv38 over seeds 1–40, time windows with and without the chance
constraint, the adaptive agent against the fixed forms, and the shares of the variance of algorithm
and environment, all measurements of the companion paper. Under the agenda every
number is the same on every host. `scripts/trials.py` runs phase 3 by workers under random schedules
and with workers killed and started again, and checks that every lineage has the history it has
under the agenda and that every record replays; the number of workers killed varies from run to run.

`scripts/profiles.py` runs each form once and reads its KPI profile from the record (for the
companion paper): the completed and the Pending invocations of the searchers, admission compression,
ontological compression (the improving moves of every recorded descent step, enumerated after
the run), the reuse of certified optima by the shakes, and the deferred resolution ratio of the
searchers and of the incumbent. How the other forms are put in force by a governed change, in
Python: [docs/laboratories.md](docs/laboratories.md#forms-by-a-governed-change-in-python).

The prespecified experiments and the studies have their own commands in their designs (§ "Runs"
or "Reproducing").

## Repository layout

```
examples/<name>/          one system or experiment per directory, with its DESIGN.md
examples/ksat/php43/      the ksat system of PHP(4,3), written by scripts/ksat_system.py
examples/ksat/random20/   the ksat system of a random 3-CNF formula, 20 variables, 85 clauses
library/                  the general units G1–G15 that the agents start from
protocol/                 the common protocol of the prespecified experiments
scripts/                  the measurements: profiles, sweeps, trials, timings, benchmarks, ksat_system
results/                  pilot data of the experiments, as their designs name it
tests/                    the checks of every example and of the scripts (docs/tests.md)
docs/map.md               the papers and the two repositories on one page
docs/one-decision.md      one cooperative decision, from the record to the paper
docs/all-runs.md          every study and run set, with the outcomes against a hypothesis
docs/glossary.md          the terms of the companion paper and of this repository
docs/evidence-index.md    each main result of the companion paper: data, command, expected output
docs/laboratories.md      each laboratory in a paragraph
docs/tests.md             what each test shows
REPRODUCING.md            every result of both papers: command, output, test
DATA-AVAILABILITY.md      every deposit of both repositories: revision, license, limitations
CHANGELOG.md              what changed between versions
requirements.txt          ZTES Minimal at db8926c, the revision the examples were checked with
```

## Tests

```
python -m pytest
```

runs the checks of every example and of the scripts. What each test shows is listed in
[`docs/tests.md`](docs/tests.md); [`REPRODUCING.md`](REPRODUCING.md) names the test behind each
result of the papers.

## References

1. Škarić, M.; Ivanović, A.; Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. *A Calculus of
   Execution for Interacting Binary Relations*. Preprint, version 7. Zenodo **2026**.
   https://doi.org/10.5281/zenodo.25579819
2. Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. *Observable, Governable, Cooperative:
   A Taxonomy of Heuristic Knowledge in the OEE Calculus*. Preprint. Zenodo **2026**.
   [All versions](https://doi.org/10.5281/zenodo.25294588) · [16 December 2026 version](https://doi.org/10.5281/zenodo.25294589)
3. Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. *ZTES: a minimal Zero Tier Execution
   Substrate for the OEE calculus*, software, version 0.1.4, Zenodo, 2026. https://doi.org/10.5281/zenodo.25256193;
   used here at revision db8926c, which that version contains
4. Ivanović, A.; Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. Zero Tier Execution
   Substrate for Evolutionary Software Systems. *Systems* **2026**, 14, 547.
   https://doi.org/10.3390/systems14050547
5. Radenković, M.; Radosavljević, N.; Labus, A.; Prokhorov, S.; Radenković, B. Evolutive consensus
   for agentic AI: OEE incompleteness of external guardrails and the execution calculus for safe
   evolutive agents. *Facta Universitatis, Series: Electronics and Energetics* **2026**, 39(4),
   723–765. https://casopisi.junis.ni.ac.rs/index.php/FUElectEnerg/article/view/14966
6. Mladenović, N.; Hansen, P. Variable neighborhood search. *Computers & Operations Research*
   **1997**, 24(11), 1097–1100.
7. Reinelt, G. TSPLIB—A traveling salesman problem library. *ORSA Journal on Computing* **1991**,
   3(4), 376–384.
8. Held, M.; Karp, R. M. The traveling-salesman problem and minimum spanning trees. *Operations
   Research* **1970**, 18(6), 1138–1162.
9. Marques-Silva, J. P.; Sakallah, K. A. GRASP: a search algorithm for propositional
   satisfiability. *IEEE Transactions on Computers* **1999**, 48(5), 506–521.

## Authorship

The ZTES team: Milan Škarić and Aleksandar Ivanović (Enon Solutions, Belgrade), Miloš Radenković
(School of Computing, Union University, Belgrade), Sergei Prokhorov (S.I. Vavilov Institute for the
History of Science and Technology, Russian Academy of Sciences, Moscow), Aleksandra Labus and Božidar
Radenković (University of Belgrade, FON). Parts of the code and documentation were prepared with the
help of AI assistants (Claude, ChatGPT); the authors reviewed every proposal before accepting it.

## License

Code: MIT, see [LICENSE](LICENSE). Records, results and documentation: CC BY 4.0, see
[LICENSE-DATA.md](LICENSE-DATA.md), which also lists the third-party inputs and service answers that
keep their own terms.

## Notice

This repository is research software, a supplement to scientific papers. It is provided as is, for
research and teaching, with no warranty that it is correct or fit for any purpose. It is not designed
for use where an error could cause harm; whoever uses it does so at their own risk, and the authors
accept no liability for any use of it.

"Zero-tier execution substrate" (ZTES), in the sense of tierless execution, is the name of a concept of
program execution defined in the base paper. It is not a commercial product, and it is not connected with
ZeroTier, Inc. or its VPN and SDN networking products; the authors have no relation to that company.
