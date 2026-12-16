# Glossary of OEE Heuristic Agents

The terms that this repository and the companion paper add to the calculus. The terms of the
calculus itself (record, event, abstraction, ontology ω, criterion τ, Axiom 0, Z₀, governed change
R1, replay R2, workers) are in the
[glossary of ZTES Minimal](https://github.com/ztes-team/ztes-minimal/blob/main/docs/glossary.md).
Section, table, definition and proposition numbers follow the [Zenodo preprint](https://doi.org/10.5281/zenodo.25294589). Files frozen before the runs keep [earlier numbers](#numbering-in-frozen-files).

## Where a result was computed

| Term | Meaning |
|---|---|
| **executed in ZTES** | the run is a ZTES system: every step is an admitted event and the record replays (R2). The laboratories (`vns`, `vns-atsp`, `vns-tw`, `vns-hk`, `vns-adaptive`, `cptl`, `sat4`, `ksat`) |
| **native** | the run is ordinary Python that checks its own certificates and writes its own trace: the main runs of `tsp-anomaly` and `tsp-coop`, and the searches of the small `ksat-sym` study |
| **native, with ZTES replay of a sample** | a bounded part of a native study was executed again in ZTES and agreed decision by decision: 54 short `tsp-anomaly` runs, four `tsp-coop` prefixes and P3 ([`tsp-replay`](../examples/tsp-replay/README.md)); the four first-use prefixes of `ksat-sym` |
| **record of a boundary** | the saved reply of an external service (language model, quantum processor, GPU solver), admitted as an event; replay checks the saved reply, a fresh call may answer differently |

## Outcomes of an invocation

| Term | Meaning |
|---|---|
| **Pending** (output: *Not Yet*) | the invocation gave no candidate; nothing is appended and the abstraction waits. The base paper says Pending, the output of ZTES prints Not Yet |
| **Not Yet** (a goal) | a goal absent from the prefix that some extension can still establish (§2.1). `vns-tw` uses it for a city visited too early |
| **refusal** | the criterion was false on the candidate; nothing is appended |

## Knowledge and its warrant (Section 4)

| Term | Meaning |
|---|---|
| **unit of knowledge** | a pattern, an anti-pattern or an analogy, predefined in a specification or published as an admitted event (Table 2) |
| **pattern** | a finite schema of typed roles and dependencies with an applicability condition; a match binds its roles to evidence in the prefix (Definition 4.1) |
| **anti-pattern** | a configuration associated with an adverse outcome for a stated goal; a match may lower a candidate's priority (Definition 4.2) |
| **analogy** | two admitted events from distinct abstractions have equal or declared equivalent images under deterministic reductions to a common abstraction B (§4.2). The SAT experiments check target permutations and clause images. The general two-reduction test remains open (§4.5) |
| **general units G1–G15** | the [library](../library/README.md) the agents start from (Table 7): G3–G5d windows and precedence, G6 dominance, G7 incumbent bound, G12–G13 empirical patterns, G15 saturation, and others |
| **certificate** | the evidence with which a unit claims an exclusion, checked at the prefix where the exclusion is proposed |
| **cut, certified exclusion** | a cut removes a candidate from consideration. Certification requires a sound check of the evidence for the stated goal and scope at the proposal prefix |
| **warrant** | what justifies using a unit: a checked certificate, empirical support or convention (Tables 6 and 7) |
| **warrant rule** | any unit may order or weight eligible candidates. A weight of zero that removes a candidate counts as a cut. The active criterion checks the certificate for a certified cut (Proposition 4.3). Z5 deliberately makes uncertified cuts |
| **origin, scope** | origin is predefined, discovered during execution or transferred. Scope specifies the states, instances and rule versions in which the justification holds (§4.3) |

## Anomaly and its cost (Section 4.6)

| Term | Meaning |
|---|---|
| **recognition** | an admitted event naming a unit, a model and a witness, whose criterion checks the witness (Definition 4.5) |
| **anomaly** (relative to a library L) | a feature of an instance that a unit of L describes and whose witness can be checked (Definition 4.6) |
| **masking depth W_ρ** | the work a recognizer spends to find the witness and have it admitted (Definition 4.7) |
| **yield** | the fraction of positive baseline work saved after charging for recognition and subsequent work, including verification (Definition 4.7, Equation 2) |

## Cooperation (Sections 4.7, 5.3, 6.4)

| Term | Meaning |
|---|---|
| **cooperative use** | an abstraction reads another lineage’s admitted event to propose or check a candidate or to revise a rule (Definition 4.9) |
| **joint derivation** | admitted premises from at least two lineages together warrant a conclusion (Definition 4.9). On fri26, events 683 and 926 support the optimality verdict at event 927 (§4.7) |
| **constructor, opening** | an opening is one turn of a constructor in `tsp-coop`, including a turn with no eligible city left. Three constructors take turns |
| **report, fresh report** | a city’s bound contributions. A report is fresh when admitted after this constructor’s previous decision, first read now and tightening a relevant bound. The [ZTES example](one-decision.md) records both reports and the choice in one event |
| **four-way test, mask** | test each pair of fresh reports from distinct cities with neither, either and both visible. Restore earlier values for the masked (city, publication opening) keys and keep all other evidence, the state and the draw fixed |
| **joint change** | at fixed state and draw, the choice with neither report is unchanged by either alone. Together they exclude that city and select another. Count each opening once if any pair qualifies (202 of 225,808 eligible native openings, §5.3.3 and §6.2.3) |
| **RR, PR** | the two policies that choose which cities report at an opening: RR takes them in circular order; PR favors candidates near the incumbent bound and cities likely to tighten it, using RR every fifth opening |

## The routing and SAT experiments

| Term | Meaning |
|---|---|
| **arms Z0–Z5** | the variants of `tsp-anomaly` (Table 8): Z0 draws only, Z1−W precedence only, Z1 windows, Z2 dominance and bound, Z3 empirical patterns, Z4a/Z4b/Z4 controls, Z5 the negative control. The arm **Z0** is unrelated to **Z₀**, the admission procedure of ZTES |
| **GVNS, reference** | the general VNS of Mladenović et al. at the same budget |
| **operation** | a unit of work defined by each study. A `tsp-coop` opening can require several operations. [First improvement](../examples/tsp-coop/README.md#secondary-outcomes) is measured in openings |
| **draw** | a counter-based random number: the first eight bytes of SHA-256 over seed, stream, agent, decision and index (rule C2); the same key gives the same draw on every machine |
| **designated optimal tour** | the tour, proved optimal by HiGHS, against which H1 checks that no certified cut excluded an optimum |
| **witness (G6)** | an archived tour whose prefix shows that a G6 cut kept an equally good completion |
| **PHP(n+1, n)** | the pigeonhole formulas, unsatisfiable, with a short refutation once symmetry may be used (Proposition 4.8) |
| **B, R, G arms** (`ksat-sym`) | learning alone; a recognizer that must find the symmetry; the symmetry given in advance |
| **M0, M1, M2** | the masking levels of a formula: as generated, renamed and shuffled, and with part of its symmetry broken |
| **first use** | the first event at which a transferred clause image forces a literal or takes part in a conflict |

## Numbering in frozen files

Four files were frozen by their SHA-256 before the runs they govern and still match the digests
recorded in `examples/tsp-anomaly/h1-audit/frozen-manifest.json`, `results/tsp-zero/manifest.json`
and `examples/ksat-sym/small/FREEZE.json`: [`examples/tsp-zero/DESIGN.md`](../examples/tsp-zero/DESIGN.md),
[`library/README.md`](../library/README.md), [`protocol/PROTOCOL-COMMON.md`](../protocol/PROTOCOL-COMMON.md)
and [`examples/ksat-sym/small/PROTOCOL.md`](../examples/ksat-sym/small/PROTOCOL.md). They keep the
numbers of the manuscript they were written for. Their definitions and propositions correspond to
those of the preprint as shown below. Other numbers refer to the earlier manuscript.

| In the frozen files | In the Zenodo preprint |
|---|---|
| Definition 1 (pattern, also used in ZTES Minimal v0.1.4) | Definition 4.1 |
| Definition 5 (masking depth and yield) | Definition 4.7 |
| Proposition 1 (the warrant rule) | Proposition 4.3 |
| Proposition 2 (certified exclusions keep an optimum) | Proposition 4.4 |
| Proposition 3 (the pigeonhole formulas) | Proposition 4.8 |
| §§2.8–2.9 of the paper (the taxonomy) | Sections 4.2–4.5 |

The archived [tsp-zero analysis](../scripts/zero.py) also keeps its historical
numbering. Read its old §6.3, Table 10 and Figure 3 references with the
[pilot results](../results/tsp-zero/README.md). In the present manuscript the
pilot is discussed in Sections 5.6 and 6.2.3. Table 10 concerns the four-way
decision test and Figure 3 concerns the separate `tsp-anomaly` study.

Theorem 2.1 of the companion paper restates Theorem K of the base paper; this repository cites it
as Theorem K.
