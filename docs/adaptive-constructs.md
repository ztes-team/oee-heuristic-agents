# The experiments in the terms of the ZTES language

The language reference of ZTES Minimal,
[`docs/language.md`](https://github.com/ztes-team/ztes-minimal/blob/main/docs/language.md), has two
parts. Part I is the core that the substrate executes and checks. Part II proposes a structure for
the constructs adaptive programs are built from: predicates (P1), patterns and anti-patterns (P2),
matches (P3), analogies (P4) and adaptive transformations (P5). None of them is a construct of the
core: each is written with ordinary abstractions, and its criterion gives it its meaning.

This page places the experiments of this repository in those terms, so that the heuristics paper's
taxonomy (origin, warrant, scope) can be read off the code. Two points apply throughout:

* **Executed in ZTES or native.** The laboratories (`vns`, `vns-adaptive`, `vns-hk`, `ksat`, `cptl`)
  and the ZTES witness records of `ksat-sym` are ZTES systems. The main TSP studies (`tsp-anomaly`,
  `tsp-coop`) report native results. A [subsequent comparison](../examples/tsp-replay/README.md)
  re-derived and replayed the decisions in 54 short runs, four prefixes and the P3 control in ZTES.
  The full native aggregates remain outside that check (§5.6).
* **Earlier than the structure.** The experiments were written before Part II. Their records carry the
  information the structure asks for, under their own field names; they do not use the field names
  of `constructs.types.json`.

## Patterns and anti-patterns (P2)

| Unit | Where | Origin | Warrant | What licenses the action |
|---|---|---|---|---|
| Learned clause | [`ksat`](../examples/ksat/DESIGN.md) | discovered | certified | a checked resolution chain; the clause excludes every assignment that falsifies it (anti-pattern) |
| Windows and precedence, G3–G5d | [`tsp-anomaly`](../examples/tsp-anomaly/DESIGN.md) | discovered | certified | the checker recomputes the violation for the excluded extension |
| Dominance, G6 | `tsp-anomaly` | discovered | certified | a feasible prefix with the same visited set and endpoint, no costlier and no later, with at least one strict inequality ([H1 audit](../examples/tsp-anomaly/h1-audit/README.md)) |
| Incumbent bound, G7 | `tsp-anomaly`, [`tsp-coop`](../examples/tsp-coop/DESIGN.md) | discovered | certified | the bound reaches the verified incumbent |
| Arcs of good tours, G13; failed arcs, G12 | `tsp-anomaly` | discovered | empirical | empirical evidence supports weighting eligible candidates (Proposition 4.3) |
| Neighborhoods of VNS | [`vns`](../examples/vns/DESIGN.md) | predefined | conventional | the criterion of each searcher |
| Uncertified long-arc exclusion, Z5 | `tsp-anomaly` | predefined | none | the negative control: it cuts the designated optimal path in 39 of 60 runs |

The parameters of each unit are in [parameters.md](parameters.md).

## Matches (P3)

| Match | Where | What is recorded |
|---|---|---|
| A clause image used for the first time | [`ksat-sym/small`](../examples/ksat-sym/small/README.md) | the source clause, the permutation, the image and the solver event it justified; ZTES rejudges the prefix through that first use |
| A city report used at a decision | `tsp-coop` | the reports, the bound contributions and the four-way recomputation of the choice (`fresh_mask_witnesses.jsonl`) |
| A dominance cut | `tsp-anomaly` | the cut prefix; the audit finds the archived witness |

## Analogies (P4)

| Transfer studied | Where | Shared structure | Checked at the target |
|---|---|---|---|
| A clause transferred by a permutation | `ksat-sym/small` | the signed clause set, preserved by the permutation | the permutation is checked against the target formula before its image may act |
| A symmetry schema learned on one formula | `ksat-sym/small/schema-transfer`, `language-transfer` | the relational vocabulary of the schema | every proposed permutation is checked on the target; 12 directed transfers |

The general analogy test (Sections 4.2 and 4.5) compares admitted events from distinct
abstractions using two declared deterministic reductions to B. Their images must be
equal or equivalent under the relation specified by B. These experiments check
permutations on the target formula. They do not run the general P4 test.

## Adaptive transformations (P5)

| Transformation | Where | Pattern or sensor | Authority |
|---|---|---|---|
| Next VNS form after more than two returns | [`vns-adaptive`](../examples/vns-adaptive/DESIGN.md) (ZTES) | the indicator `returns` | the agent's criterion; the change is carried as specifications (R1) |
| Change of decision policy, from occurrence to conflict activity | `ksat` (ZTES) | the learned clauses: `adapt` carries policy v2 after the third | the criterion in force (D2); `decide` waits for `adapt` |
| Change of abstraction on saturation, G15 | `tsp-anomaly` (native) | 50,000 choices without a new incumbent | the native protocol |
| Revision of a repair rule, P1 to P2 | [`rule-revision`](../examples/rule-revision/README.md) | pairs of checked moves; proposals by a ZTES learner and by language models | a separate activation criterion, fixed in advance, decides whether P2 replaces P1 |

A complete life of a pattern, from observations to diagnosis, publication, match and activation, is
the example `factorization-patterns` of ZTES Minimal.
