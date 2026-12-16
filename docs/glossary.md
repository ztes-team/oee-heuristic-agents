# Glossary of OEE Heuristic Agents

The terms that this repository and the companion paper add to the calculus. The terms of the
calculus itself (record, event, abstraction, ontology ω, criterion τ, Axiom 0, Z₀, governed change
R1, replay R2, workers) are in the
[glossary of ZTES Minimal](https://github.com/ztes-team/ztes-minimal/blob/main/docs/glossary.md).
Section, table, definition and proposition numbers are those of manuscript v10.90 of the companion
paper; [earlier numbers](#numbering-in-earlier-manuscripts) are listed at the end.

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
| **analogy** | a checked map that carries a unit from one instance or formula to another, as a permutation carries a clause image in `ksat-sym` |
| **general units G1–G15** | the [library](../library/README.md) the agents start from (Table 7): G3–G5d windows and precedence, G6 dominance, G7 incumbent bound, G12–G13 empirical patterns, G15 saturation, and others |
| **certificate** | the evidence with which a unit claims an exclusion, checked at the prefix where the exclusion is proposed |
| **cut, certified exclusion** | a candidate removed from consideration because its certificate was checked |
| **warrant** | what justifies using a unit: a checked certificate, empirical support or convention (Tables 6 and 7) |
| **warrant rule** | any unit may order or weight candidates, but only a checked certificate may exclude one (Proposition 4.3). Z5 is the negative control that breaks it |
| **origin, scope** | where a unit comes from (predefined or discovered) and where it may be applied (Section 4.3) |

## Anomaly and its cost (Section 4.6)

| Term | Meaning |
|---|---|
| **recognition** | an admitted event naming a unit, a model and a witness, whose criterion checks the witness (Definition 4.5) |
| **anomaly** (relative to a library L) | a feature of an instance that a unit of L describes and whose witness can be checked (Definition 4.6) |
| **masking depth W_ρ** | the work a recognizer spends to find the witness and have it admitted (Definition 4.7) |
| **yield** | the work saved by the unit once recognized, net of the recognition (Definition 4.7) |

## Cooperation (Sections 4.7, 5.3, 6.4)

| Term | Meaning |
|---|---|
| **cooperative use** | an abstraction reads another lineage's admitted event to propose, check or change a rule (Definition 4.9) |
| **joint derivation** | a conclusion warranted only by premises from at least two lineages together (Definition 4.9) |
| **constructor, opening** | in `tsp-coop`, three constructors take serial turns; one turn, one next city, is an opening |
| **report, fresh report** | a city's bound contribution, published as an event; fresh if admitted since this constructor's previous decision, read here for the first time and tightening a relevant bound |
| **four-way test, mask** | the same decision recomputed with neither of two fresh reports, each alone and both, with the state and the draw fixed; a report is masked by restoring its earlier value |
| **joint change** | both reports together change the chosen city while neither alone does (202 of 225,808 eligible openings) |
| **RR, PR** | the two policies that choose which cities report at an opening: RR takes them in circular order; PR favors candidates near the incumbent bound and cities likely to tighten it, using RR every fifth opening |

## The routing and SAT experiments

| Term | Meaning |
|---|---|
| **arms Z0–Z5** | the variants of `tsp-anomaly` (Table 8): Z0 draws only, Z1−W precedence only, Z1 windows, Z2 dominance and bound, Z3 empirical patterns, Z4a/Z4b/Z4 controls, Z5 the negative control. The arm **Z0** is unrelated to **Z₀**, the admission procedure of ZTES |
| **GVNS, reference** | the general VNS of Mladenović et al. at the same budget |
| **operation** | the unit of the budget: one candidate-city judgment, one draw in Z0, or one move of the reference VNS |
| **draw** | a counter-based random number: the first eight bytes of SHA-256 over seed, stream, agent, decision and index (rule C2); the same key gives the same draw on every machine |
| **designated optimal tour** | the tour, proved optimal by HiGHS, against which H1 checks that no certified cut excluded an optimum |
| **witness (G6)** | an archived tour whose prefix shows that a G6 cut kept an equally good completion |
| **PHP(n+1, n)** | the pigeonhole formulas, unsatisfiable, with a short refutation once symmetry may be used (Proposition 4.8) |
| **B, R, G arms** (`ksat-sym`) | learning alone; a recognizer that must find the symmetry; the symmetry given in advance |
| **M0, M1, M2** | the masking levels of a formula: as generated, renamed and shuffled, and with part of its symmetry broken |
| **first use** | the first event at which a transferred clause image forces a literal or takes part in a conflict |

## Numbering in earlier manuscripts

From manuscript v10.89 the companion paper numbers definitions, propositions and theorems within
their sections. Manuscripts v10.72 to v10.79 numbered them consecutively; the designs, protocols
and frozen files of this repository keep the numbers of the version they were written for.

| v10.72–v10.79 | From v10.89 |
|---|---|
| Definition 1 (pattern) | Definition 4.1 |
| Definition 2 (anti-pattern) | Definition 4.2 |
| Definition 3 (recognition) | Definition 4.5 |
| Definition 4 (anomaly relative to a library) | Definition 4.6 |
| Definition 5 (masking depth and yield) | Definition 4.7 |
| Definition 6 (cooperative use and joint derivation) | Definition 4.9 |
| Proposition 1 (the warrant rule) | Proposition 4.3 |
| Proposition 2 (certified exclusions keep an optimum) | Proposition 4.4 |
| Proposition 3 (the pigeonhole formulas) | Proposition 4.8 |

Theorem 2.1 of the companion paper restates Theorem K of the base paper; this repository cites it
as Theorem K.
