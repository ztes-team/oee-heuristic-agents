# Rules common to tsp-anomaly, tsp-coop and ksat-sym

*Agreed on 5 December 2026, after the review of the protocol; frozen in the pilot kit of that day and committed with the designs and their Amendment 1 before the main runs. Each design cites these rules by number and adds only what is its own.*

## C1. Work

Every design names its **operations**: the unit judgments its agents make (a city judged by a constructor, a contribution computed by a city, a move judged by a reference heuristic, a conflict or a propagation of the solver). Arms that are compared share one budget, stated in the design's own unit, and every run also reports its operations of every kind, the work of ranking or scheduling, the checks and the reads of the matrix or formula, and its processor and wall time on a named machine. A comparison of physical speed needs a separate run of the workers on the same hardware and is never inferred from counts.

## C2. Random streams

Every draw is a counter-based value: the first eight bytes, big-endian, of SHA-256 over the compact JSON array [run seed, stream name, agent, decision index, draw index] in UTF-8 with no spaces, BOM or newline, an integer r with 0 ≤ r < 2^64. (The test vector [68684,"construct",1,30,0] gives r = 0xe6670cb0b6b81f35.) A choice among candidates takes r and the candidates in increasing index, with integer weights w_1, …, w_m of sum W (rational weights are brought to one denominator first), and returns the first candidate k with r · W < 2^64 · (w_1 + … + w_k): the inverse of the cumulative distribution in integer arithmetic, the same on every machine. The same r therefore drives the decision at the same index in every arm and in every recomputation, and is recorded with the decision.

## C3. Every certificate is checked independently

Every exclusion that a run executes is passed, when it is made, to an independent checker: code written apart from the units, sharing no function with them. The checker receives the state before the exclusion, the exact extension excluded, the model, the active criterion with its version, and the evidence. Its rules:

- **G3** the arc's earliest arrival exceeds the window of its head; **G4** a precedence pair with its predecessor unvisited; **G5** the arrival exceeds the window of the city; **G5d** a required city that no path can still reach in time, with that city and the bound of the shortest path;
- **G6** the same instance, visited set and last city, and every other part of the state that matters for the continuation; with waiting allowed, the kept prefix is no longer and arrives no later, with at least one strict inequality; and the kept state was actually reached: its evidence names a recorded prefix, which the checker walks again to confirm that it is feasible and gives that length and time;
- **G7** a feasible tour confirmed earlier, of value U, and a lower bound L valid for every completion of the extension, each of its terms checked; in a search for a strictly better tour L ≥ U permits the exclusion, equality included (for enumerating all optimal tours this would be too strict, and no design here does that);
- **SAT** a permutation maps the clause set onto itself; a learned clause has a resolution chain from clauses in the record; an orbit clause is the image σ(C) of a clause C implied by F, that is, a clause whose whole ancestry consists of clauses of F, learned clauses and orbit clauses and contains no clause justified only by preserving satisfiability, such as a breaking clause.

When the extension is the next city of a prefix of the verified optimal tour and a rule forbids it, the case is kept as a counterexample with its state. A run with any invalid certificate is marked, and the number of affected pairs of runs is published. The check of one known optimal tour complements, and never replaces, the check of every certificate.

## C4. A test that must fail

On a small instance whose continuations are all enumerated, errors are injected one at a time: the wrong direction of the dominance in time; the same tightening of one city counted twice in a bound; a permutation that is not an automorphism; an orbit clause whose source depends on a clause not implied by F. The units run in the mode that evaluates every unit on every candidate, so that an invalid certificate is produced even where another valid reason excludes the same candidate, and the checker must return the first invalid certificate, its prefix and its premise. It must also accept a correct exclusion with L = U. The test is part of the acceptance tests of every design and runs before every pilot.

## C5. Statistics

The unit of comparison is a pair of runs on one instance and one seed. Every comparison reports wins, losses and ties among all pairs, the 95 % Wilson interval of each share, and the median paired difference with its 95 % interval from order statistics, with its actual coverage where the interval is discrete. A primary outcome is tested by the exact two-sided sign test on the untied pairs, α = 0.05; several confirmatory tests within one question are adjusted by Holm's method. A test that is not significant is reported as *no reliable difference at this budget*. Class diagnostics are descriptive. Every design states the power of its primary test for the effect it expects.

## C6. Sampling for diagnostics

For each agent, the decision openings are cut into blocks of 1,000 consecutive openings, the last one possibly shorter; one opening is chosen uniformly in each block by a stream of C2 named for the purpose and fixed in advance. Rates are weighted by the length of each block. The subset of attempts that later improved the incumbent is analysed as a descriptive subgroup beside all attempts. Rare events are reported with their absolute counts.

## C7. The trace of a decision and its interventions

**Trace.** The run, agent, attempt and index of the decision; the path, the arrival time, the version in force and the address of the incumbent; every reason in force for every candidate, with the identity of the producer of its evidence and the moment that evidence was published and read; the order of the candidates, their weights and u. When the decision closes: the proposal, the accepted city, a refusal or the end of the attempt, each written apart.

**Recomputation.** On a recorded state, the full set of rules must first return the actual outcome; otherwise the trace is defective and the case is reported.

**Interventions by class.** On the same state, earlier moves and learned state held fixed, one class at a time is removed: the windows (G3, G5, G5d), precedence (G4), dominance (G6), the bound (G7), the empirical units (G12, G13, each also alone), and, where agents share, the evidence of others. Only the direct effect of the rule is measured; effects derived from removed evidence are not recomputed, and every report says so. Provenance (own, another's, joint, untraceable) is a label across classes, kept as a matrix of class by provenance with its coverage. A design states for each arm which classes are active; a class inactive in an arm is marked not applicable.

**Outcomes, kept apart:** a change in the set of candidates; a change in the distribution; a change of the accepted city; a forced end of the attempt. Where the removal lets a city be proposed that the independent criterion then refuses, that is recorded as a change of proposal followed by a refusal. The shares of the classes overlap and are not added.

## C8. Status of evidence

Every number carries two labels: its **source**, native or ZTES, and its **degree of check**, open, partial or full for a declared scope, with the revision of the code, the seeds, the budget, the number of runs and the address of the trace. A planned measurement without data is shown as *open*, with no number. Agreement of a few short traces with ZTES does not extend to a large native aggregate, which is at most *partial*. A case the paper calls an example from the record requires a ZTES replay of the domain events, premises, activations of versions and decisions at their original prefixes, and the report says whether the replay re-derives the candidates or only re-judges the recorded ones; the same result with the same seed does not by itself confirm the same trace. Until then such a case is labelled a *control reconstruction*.

## C9. Register of hypotheses

Before a pilot, the design is frozen: the hypotheses with their decision rules, the arms, the measures, the sampling rules, the order of the runs, the acceptance criteria, and a manifest of the code and inputs with their SHA-256. The pilot fixes the budget. Before the main runs a second freeze adds the budget and the analysis script with its tests, run on the pilot records and on synthetic records with a known answer; nothing the first freeze fixed changes then except by an amendment. Every amendment states its date, the version before and after, the reason, the outcomes and seeds already seen, and the arms and data it changes; it is made before the runs it affects. A hypothesis added after the first run of a series is exploratory; a confirmatory test of it needs a separate series, locked in advance, on fresh data. (For the pilot of 5 December 2026 the first freeze is the manifest of the pilot kit, which includes these designs; it is committed to the repository with the pilot's records.)

## C10. Pilots

Each design has a pilot on seeds, and where the design has more than one instance on instances, that the main runs do not use. It fixes the budget and measures the time per run. Its results are reported and never enter a test.
