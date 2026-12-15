# tsp-coop: when shared knowledge changes a constructor's decision — design (draft with Amendment 1, frozen before the main runs; not preregistered in a public registry)

*Draft of 5 December 2026, built on the reviewer's working protocol for ftv38. The rules C1–C10 of `protocol-common` apply and are cited by number. Points marked **[P1]**–**[P6]** are open, with a default. **Amendment 1** (end of this file) changes §2, §3, §5, §6 and §7 after the first pilot.*

## 1. Question and primary outcome

Does the order in which city abstractions check continuations bring joint evidence to a constructor early enough to change its choice of city? The **primary outcome** is the change of a decision: per run, the number of decisions that two fresh city reports change jointly, per 1,000 decision openings. Savings of work and the quality of the final tour are secondary and are read from whole paired runs.

## 2. The system

**Instance.** ftv38 with windows of half-width 750 and its 10 precedence pairs (the instance of tsp-zero, on which this question has not been measured). Before the first decision the incumbent is the tour of length 4,825, optimal for the windows of half-width 250 and checked on 5 December 2026 to be feasible under those of half-width 750 (no city late, every precedence kept); it enters the record as the first confirmed feasible tour, of value U.

**Abstractions.** 39 city abstractions, one per city including the depot; three constructors; the incumbent. The certified units in force are G3, G4, G5, G5d, the dominance G6, whose memory starts empty, and the bound G7 built from city contributions. Every candidate has the same weight: no empirical unit is active.

**City contributions.** For a continuation, a prefix with visited set S extended by a candidate city c, the cities still to enter are R ∪ {0}, R the unvisited cities other than c. City j ∈ R ∪ {0} contributes e_j, the cheapest entry into j from a predecessor still possible in some completion: min D[i][j] over i ∈ ({c} ∪ R) \ {j} such that the arc (i, j) is allowed by precedence (no pair requires j before i) and is not infeasible by the windows alone (G3: A[i] + D[i][j] ≤ B[j]). Each city of R ∪ {0} is entered exactly once in any completion, from a distinct predecessor in {c} ∪ R, so the sum of the e_j is a valid lower bound on the rest of the tour. Until j's contribution for that continuation has been computed, the bound uses its static default, the cheapest entry over all predecessors, which is valid and weaker. The lower bound of the candidate is L(c) = length of the prefix + D[last][c] + Σ_j e_j; the candidate is excluded when L(c) ≥ U (G7, C3). A contribution is kept under the key (model, last city c, unvisited set R, destination j) and may be read by any constructor whose continuation has that key. The key carries no time, so the test of the windows inside e_j uses only the static condition of G3, which does not depend on when c is reached; a test that used the arrival time would need the time in the key. A contribution is evidence of the bound class even though its computation uses G3, and removing the class of the windows (C7) leaves it in place.

**Turns.** Constructors take turns, one decision each. A decision opens with the candidates the certified units leave; at most two distinct city checks run before the draw, each computing its city's contributions for the continuations that lack them; the candidates are judged again; one is drawn by u (C2) with equal weights, or the attempt ends if none is left. A failed attempt counts in the budget.

## 3. The two arms, with the same resources

- **Round robin (RR).** From the next position of a circular list of the cities, the first two cities whose contribution is missing for at least one candidate.
- **Priority (PR).** The open candidate whose current lower bound is nearest U; among the cities whose contribution is missing for it, first those whose cheapest predecessors in the static default are all already visited, since their contribution must rise; ties by the circular list. Every fifth decision gives both checks to the circular rule, with a pointer of its own. The order is fixed before the outcome of either check is known, and the work of ranking is counted as operations (C1).

**Budget and pairing.** 50,000 decision openings per run in both arms, failed attempts included. Seeds: [P1] new pairs, locked in advance; one stream of C2 per constructor and decision, so both arms draw the same u at the same index. Each run reports its decision openings, city checks, ranking operations, judgments, checks of C3, reads of the matrix, and its processor and wall time (C1).

## 4. A fresh report, and the joint change

**The unit of intervention is a report:** the whole message of one city, its contributions for every open candidate whose continuation it enters. A report is **fresh** for a decision when it was admitted after the previous decision of the same constructor and is read at this one for the first time, with at least one contribution tighter than the value the constructor would otherwise use. For every decision with at least two fresh reports, the decision is computed four times on its recorded state (C7), all earlier evidence present each time and a masked report restoring the static defaults of every entry it carries: with neither of two fresh reports, with only the first, with only the second, and with both. It counts once as a **joint change** when the first three give the same accepted city, the two reports together justify that city's exclusion, and the fourth accepts a different city. A decision left with no city is reported apart. Where a decision has more than two fresh reports, every pair is examined and the decision counts once if any pair qualifies [P2].

Masking a whole report and masking only its term for one candidate are different interventions, and the second is not used: in the reconstruction below, keeping only the two terms for candidate 27 leaves 2, 18 and 22 open and the same draw takes 22, not 18.

**Regression test (P3, closed).** ftv38, windows of half-width 750, cities 0–38. The constructor has just entered city 11 on the prefix `0 9 37 5 8 17 32 29 16 21 13 26 4 7 31 33 1 14 24 20 15 38 34 19 28 6 30 23 12 11`, the first 30 cities of the reference tour of half-width 250: length 3,319, service at 3,601, unvisited {2, 3, 10, 18, 22, 25, 27, 35, 36}. The active incumbent, of 3,786, is the reference tour of half-width 750 with the cities at zero-based positions 20 and 22 exchanged; the G6 memory holds the non-dominated prefixes of that tour and of the decision prefix; there are no earlier city contributions and every weight is one. The certified units leave 2, 18, 22 and 27 open. Report 10 carries four contributions and report 22 three; for the continuation 11 → 27 city 10's entry rises from 48 to 132 and city 22's from 17 to 36. With the draw r = ⌊9 · 2^64 / 10⌋ the four worlds give 27, 27, 27 and 18, with bounds through 27 of 3,699, 3,783, 3,718 and 3,802, while the bound through 18 stays at 3,783 with both: one joint change, no forced end. Two controls belong to the test: masking only the two terms for 27 gives 22; using 4,825 instead of the active 3,786 gives 27 in all four worlds. The same four outputs follow from the C2 test vector [68684,"construct",1,30,0]. The fixture is `fixtures/p3_state.json`; the test recomputes everything with the units, the contributions, the draws and the independent checker of this repository, and the checker accepts the exclusion of 27 by both reports as a certificate of G7. By C8 the case is a natively checked *control reconstruction*; whether such a pair of reports occurs in the runs of RR or PR, and its ZTES replay, are results of the experiment.

## 5. Hypotheses

Statistics as in C5; the unit is a pair of runs (RR, PR) on one seed.

- **HC1 (primary).** PR produces more joint changes per 1,000 openings than RR. *Test:* exact two-sided sign test on the untied pairs, α = 0.05, with wins, losses and ties, Wilson intervals and the median paired difference with its order-statistic interval. Every decision with two fresh reports is examined, none sampled; the denominator "decisions with two fresh reports" is reported beside the rate. *Against:* RR higher in significantly more pairs, reported as evidence that prioritizing narrows what reaches a decision. *(Its standing depends on the gate of Amendment 1.)*
- **HC2 (warrant).** Every certificate of every run, every contribution included, passes the check of C3; the checker recomputes each e_j with its own code and checks L ≥ U against a confirmed tour. *Against:* any invalid certificate, which stops the batch.
- **Secondary, tested and adjusted by Holm's method:** the operations to the first improvement of U, and the final tour, PR against RR.
- **Described:** the change of decisions by class on the sampled decisions (C6, C7): windows, precedence, dominance and the bound, with the empirical class not applicable; the matrix of class by provenance, a contribution's provenance being the constructor for whose continuation it was computed (own, another's, joint, untraceable); the share of joint changes in attempts that later improved U; physical speedup, only from a separate run of workers on the same hardware.

## 6. Runs

| Set | Arms | Seeds | Runs |
|---|---|---|---|
| pilot | RR, PR | 901–903 | 6 |
| main | RR, PR | [P1] | 2 × [P1] |
| ZTES segments | RR, PR | 1, the first [P4] decisions; and the segment of every example the paper shows | 2 + examples |

## 7. Acceptance tests

C3 and C4, including the injected double counting of one city's tightening; the full rule set returns the actual outcome on every recomputed decision; the four recomputations change nothing in the run and consume no draw; the regression test of §4; the ZTES segments agree with the native runs event for event and replay in full; the analysis script runs on the pilot and on a synthetic record whose joint changes are known.

## 8. History

Before this design the authors had seen every result of tsp-zero, none of which measured the change of a decision, and the reviewer's reconstruction of one case. The rest is C9.

## Open points (default in brackets)

- **[P1]** Closed by Amendment 1: 38 pairs.
- **[P2]** More than two fresh reports at one decision. *(Every pair examined; counted once.)*
- **[P3]** Closed on 5 December 2026: the state, the fixture and the regression test of §4.
- **[P4]** The length of the ZTES segment. *(The first 2,000 decisions of seed 1 in each arm.)*
- **[P5]** Whether the budget in decision openings is complemented by a comparison at equal operations, since PR spends operations on ranking. *(Yes, as a secondary description.)*
- **[P6]** Whether the dominance memory may be shared among constructors here, as the library was in tsp-zero. *(Yes, and its provenance is recorded.)*

## Amendment 1 (5 December 2026, after the first pilot)

*Version before: the draft above as frozen in the pilot kit `oee-pilot-2026-12-05` (MANIFEST SHA-256 fed6a9ba…). Version after: this amendment. Agreed by the authors on 5 December 2026 (change 6 in the evening of that day), before any run it affects. Seen before it: the six runs of the first pilot (seeds 901–903); nothing of seeds 904–906 or of the main seeds.*

**What the first pilot showed.** One joint change in 300,000 decision openings (0.003 per 1,000; exact 95 % upper bound 0.019), although 1,093–1,489 decisions per run had two fresh reports. The bound G7 excluded 4–9 candidates per run, against about 1.17 million exclusions by G5d and 0.41 million by G4; 8,296–8,387 of the 8,300–8,393 attempts of a run ended with no candidate left, after about six decisions; a run completed 2–3 tours; RR and PR reached the same best tour on every seed. Every certificate passed the check of C3 and every recomputed decision reproduced. A joint change needs two reports that together justify an exclusion by G7; the bound binds deep in a tour and against a tight U, and the attempts of the first pilot rarely got deep and ran against U = 4,825, 50 % above the optimum of 3,221.

**Changes.**

1. *Start (§2).* The incumbent before the first decision is the tour U3786 of the P3 fixture (the reference tour of half-width 750 with the cities at zero-based positions 20 and 22 exchanged; feasible and checked), of value 3,786, instead of the tour of 4,825.
2. *Restarts (§2, Turns).* Each new attempt of a constructor starts, with probability 1/2 by a draw of the C2 stream `restart` (agent = constructor, decision index = that constructor's count of attempts), from a prefix of the current incumbent whose number of cities r is drawn uniformly from ⌊N/4⌋ to ⌊3N/4⌋ by the next draw of the same stream; otherwise from the depot. This is the rule of G15 in tsp-anomaly, applied from the start because an incumbent exists from the start. Restarted attempts are counted. The rest of §2–§4 is unchanged.
3. *Gate, fixed before the second pilot.* A second pilot (C10) runs RR and PR on the fresh seeds 904–906 at 50,000 openings. If the median number of joint changes per run over its six runs, both arms together, is at least 5, HC1 is tested as stated. If not, the main runs are still made; HC1 is then reported as *not decidable at this rate*, with the pooled rate of joint changes per 1,000 openings and its exact 95 % upper bound, and the secondary outcomes stand as stated. The gate never looks at the difference between the arms.
4. *Pairs [P1].* 38 seed pairs. With about 5 joint changes per run and arm, a Poisson approximation puts the share of tied pairs near 13 % and the power of the sign test against a 75 % share at about 0.80 with 38 pairs (0.68 with 30); above that rate the power rises only slowly, so the number of pairs limits it.
5. *Interpreter.* The main runs execute natively on PyPy 3.12 under Windows 11, eight processes at a time; every record carries its interpreter and platform (C1). On 5 December 2026 the same run gave the same result under CPython 3.13 on Windows, CPython 3.10 on Linux and PyPy 3.12 on Windows.
6. *ZTES segments after the main runs (§6, §7).* The ZTES segments are replayed and compared after the main runs and before the analysis, under the rule of change 8 of Amendment 1 of tsp-anomaly: a disagreement is traced first; a fault of the native engine is corrected and the affected runs repeated, and the repetition reported; until it is resolved no number carries the label of a ZTES check (C8).

**Runs after the amendment.**

| Set | Arms | Seeds | Runs |
|---|---|---|---|
| second pilot | RR, PR | 904–906 | 6 |
| main | RR, PR | 1–38 | 76 |
| ZTES segments | RR, PR | 1, the first 2,000 decisions; and the segment of every example the paper shows | 2 + examples |

**Outcome of the gate (5 December 2026, 20:20).** The second pilot gave 5, 4, 3, 3, 3 and 3 joint changes per run (RR 904–906: 5, 3, 3; PR 904–906: 4, 3, 3), median 3, with 2,571–3,374 decisions per run with two fresh reports and best tours of 3,415–3,596 from the start of 3,786; every certificate passed the check. The gate of change 3 is not met: the 76 main runs are made, and HC1 is reported as *not decidable at this rate*, with the pooled rate and its exact 95 % upper bound. Records: `results/coop_pilot2.jsonl`.

## Results of the main runs (8 December 2026)

The 76 main runs are in the records of tsp-anomaly (same kit, same file and SHA-256; see its DESIGN, "Results
of the main runs", with the decision on the order of the analysis and the ZTES check). Every number is native;
its ZTES degree is open (C8).

| Hypothesis | Result |
|---|---|
| HC2 | supported: 0 invalid of 91,341,540 certificates, every contribution included |
| HC1 | not decidable at this rate (gate not met): 234 joint changes in 3,800,000 openings, 0.062 per 1,000 (exact 95 % upper bound 0.070), among 225,808 decisions with two fresh reports; described pairs 19 / 14 / 5, p = 0.49 |
| first improvement, PR against RR | no reliable difference at this budget: 24 / 13 / 1, p (Holm) = 0.20 |
| final tour, PR against RR | no reliable difference at this budget: 23 / 14 / 1, p (Holm) = 0.20 |

### Correction to the native analysis of fresh reports (8 December 2026)

The 234 originally reported openings and the pilot, pair counts and secondary results above were
known when this correction was made. The first implementation identified fresh city reports, but
its intervention then hid every visible contribution from either selected city. This could remove
earlier knowledge from the constructor's context. In the correction, a publication is identified by
its city and admission opening. Masking a publication restores the static defaults only for entries
from that publication. Every pair of qualifying publications from two distinct cities is examined.
An opening counts once if any such pair meets the original four-choice rule in §4.

The original and corrected interventions were evaluated on the same native decision, with the same
prefix, incumbent, active units and draw. We matched events by arm, seed and opening, kept every
opening positive under either intervention, and repeated the separate six-run gate. The matrix,
window and precedence data, initial tour, restart rules, 38 seed pairs and 50,000-opening budget
come from the frozen main-run setup (`b808697`). The historical results above and the frozen
`tsp-anomaly` analysis remain available for comparison.

| Series | Historical positive openings | Retained | Lost | Newly detected | Corrected positives |
|---|---:|---:|---:|---:|---:|
| Second pilot (six runs) | 21 | 20 | 1 | 0 | 20 |
| Main RR (38 runs) | 108 | 91 | 17 | 1 | 92 |
| Main PR (38 runs) | 126 | 110 | 16 | 0 | 110 |
| Main combined | 234 | 201 | 33 | 1 | 202 |

The corrected main count gives 0.05316 joint changes per 1,000 openings across 3,800,000 openings.
The upper endpoint of the protocol's two-sided 95% Poisson interval is 0.06102 per 1,000. Among
the 225,808 openings with qualifying publications from at least two cities, 0.08946% changed
jointly. RR had 92/101,289 such openings (0.09083%) and PR had 110/124,519 (0.08834%).
Across the 38 paired seeds PR had more joint changes on 20, RR on 13, and five tied.
The corrected second pilot had median 3 per run against the gate of 5 (RR: 5, 2, 3; PR: 4, 3, 3),
so these arm comparisons are descriptive. The same native runs reproduced the published secondary
paired outcomes and all 91,341,540 successful exclusion checks. This count covers checked
exclusions, including the terms used for a G7 exclusion. It does not count an independent check
on each city publication at the time of publication.

Two main-run decisions make the distinction concrete (RR, seed 1, incumbent 3,786). At opening 458,
the bounds already known from opening 146 excluded city 3. The new reports related to candidate 10.
Retaining the earlier evidence gives choices 10, 10, 10, 10. At opening 1,851, fresh reports from
cities 18 and 25 gave bounds of 3,577, 3,743, 3,623 and 3,789 for candidate 27, in the order neither,
only 18, only 25, both. The corresponding choices were 27, 27, 27 and 18.
[The individual witnesses](fresh_mask_witnesses.jsonl) include prefixes, publication times,
candidate sets, draws and bounds. The second-pilot decision RR/905/13,194 is included there too.
The one newly detected main opening, RR/28/40,954, also appears in the witness file. With earlier
reports preserved, the same draw gives 27, 27, 27 and 18. The earlier mask gave 18 in all four worlds.

To reproduce the native comparison from the repository root, run
`python examples/tsp-coop/recount.py --out fresh-runs.jsonl`, then
`python examples/tsp-coop/summarize_recount.py --runs fresh-runs.jsonl`.
The [per-run records](fresh_mask_runs.jsonl) and [validated summary](fresh_mask_summary.json)
report the event overlap. The summary also checks individual pilot records, historical aggregate
results and secondary paired outcomes. Event-by-event equivalence with ZTES remains open.
