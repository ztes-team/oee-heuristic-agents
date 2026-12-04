# tsp-zero: the TSP with windows and precedence from zero: design (step 0, preregistered)

*Companion paper: Observable, Governable, Cooperative (v10, §6.2, Table 6, Figure 2). The instance is that of [`vns-tw`](../vns-tw/DESIGN.md); the general units come from the [library](../../library/README.md). Tags: [C] epistemic, [ω] ontological, [τ] eschatological. Status: preregistered. The hypotheses, measures and analysis below were written before any run; the commit that adds this file is tagged, and results are compared with what is written here.*

**What this example adds.** Agents that know the general patterns and anti-patterns of the taxonomy and nothing about the instance. They recognize the general units in the model of the TSP with windows and precedence, build the certified and empirical units of the instance upon them, and keep the two warrants apart: only certified units may exclude, empirical ones only weight the choices. The known optimum allows a direct check of every certified exclusion. A family of window widths varies the strength of the anomaly on one matrix, and a fixed preprocessing rule of the literature measures what the agents rediscover.

## 1. Problem and instance

The problem and the instance are those of `vns-tw`: ftv38 (39 cities) with a window at every city and 10 precedence pairs that the windows do not imply. The optimum is 3,415 (HiGHS, `optima.json` of `vns-tw`). The instance files are reused, not regenerated. The recorded environment of 20 scenarios, with a sample-average optimum of 3,492, is an optional second target and is not part of the preregistered hypotheses.

**Window family.** The anomaly of this instance is the tightness of its windows. Its strength is varied on one matrix: `generate.py` of `vns-tw` is run again with the same reference tour and seeds at maximal half-widths of 100, 250, 500 and 750 (750 is the instance above), and once without windows, with the 10 precedence pairs kept. Each instance of the family gets its optimum from HiGHS where HiGHS finishes within a fixed time, otherwise the best known tour and a lower bound (open question Q15). The five instances and their reference values are written to `family.json` before any run of the agents.

## 2. What "from zero" means

- The agents start with the problem relation, the draws and the acceptance criterion, and with the general units of the library. They have no pattern, anti-pattern, neighborhood or bound of this instance.
- Every unit they use is published as an admitted event with its evidence and warrant, and is activated by a governing event (R1).
- A refused candidate appends nothing. A failed attempt becomes evidence only through an admitted diagnosis.
- The cycle of an agent is: recognize, construct, diagnose, mine, certify, then prune or order.

## 3. Lifting

| Abstraction | [ω] proposes | [τ] admits |
|---|---|---|
| `draw` | the recorded seeds of the constructors | as in `vns` |
| `construct_1` … `construct_k` | one more city: a draw over the cities that no active certified unit excludes, weighted by the active empirical units | an extension consistent with the statuses of `vns-tw`: a late city ends the attempt (`false`), a premature one waits (`not_yet`) |
| `diagnose` | for a finished attempt, the first position that is not admissible and why, or the length | the diagnosis is true of the attempt |
| `recognize` | a general unit of the library (G2–G8) that holds in this model, with its witness | the witness checks |
| `certify` | a concrete certified unit built upon a recognition or a derivation, with its justification | the justification checks |
| `mine` | an empirical unit (G12 by anti-unification, G13), with its support | the support is that of the record |
| `incumbent` | the best feasible tour | as in `vns` |
| `agent` | the activation or retirement of a unit, by a governing event | only units with recorded support above the threshold of `system.json`; never an exclusion by a unit that is not certified |
| `kpi` | the indicators of §3.3 of the paper, saturation (G15) among them | each equal to its definition |

## 4. General units and what is built upon them

| Unit | In this model | Built upon it | Warrant |
|---|---|---|---|
| G2 | every tour starts at the depot | canonical start | certified |
| G3 | arc (i, j) with A[i] + D[i][j] > B[j] | excluded arcs | certified |
| G4 | the 10 precedence pairs | excluded extensions | certified |
| G5 | a prefix whose last city is late | excluded prefixes | certified |
| G6 | the key (visited set, last city, arrival) | dominated prefixes | certified, pattern level |
| G7 | length + a valid bound on the completion ≥ incumbent | excluded prefixes, judged again after each new incumbent | certified, contextual |
| G8 (optional) | a relaxation with recorded multipliers | lower stream, goal (U − L)·1000 ≤ L, arc elimination | certified |
| G12 | repeated diagnoses | derived units (certified) or generalizations (empirical) | either |
| G13 | arcs over-represented in the best recorded tours | weights of the constructors | empirical |
| G15 | few new units per invocation while Pending grows | a change of abstraction by `agent` | conventional |

## 5. Variants

| Variant | Adds | Cell of the taxonomy tested |
|---|---|---|
| A0 | draws only, with no knowledge | baseline |
| A1 | certified units (G2–G7, G12 by derivation) | discovered, certified |
| A2 | A1 + empirical units (G12 by anti-unification, G13), used only to weight choices | discovered, empirical |
| A3 | A2 + `agent`, which governs the library | control |
| A4 | A3 with k = 1, 3 and 6 constructors sharing one library | cooperation |
| A5 (negative control) | A1 + one unit that is not certified, allowed to exclude | the warrant rule |
| Reference | the VNS of `vns-tw` (v3) at the same budget | predefined against discovered knowledge |

## 6. Hypotheses and decision rules

Each hypothesis is stated with the result that would count against it.

- **H1.** Certified units exclude a growing share of the arcs and of the prefix space, and none of them excludes the known optimal tour. *Against:* any certified exclusion that removes the optimal tour. This is an error of the implementation or of a check, not a statistical result: the run is stopped, the cause is found, and the case is reported.
- **H2.** Empirical units raise the rate of feasible constructions and lower the gap at a fixed budget, without any exclusion. *Test:* A2 against A1, two-sided sign test on the gap at the budget over seeds 1–20, α = 0.05. *Against:* A1 better in significantly more seeds.
- **H3.** A library governed by `agent` does better than a fixed weighting, and every activation and retirement replays at its original prefix. *Test:* A3 against A2, the same sign test. *Against:* A2 better in significantly more seeds, or any governing event that does not replay.
- **H4.** With more constructors sharing one library, the evaluations to a gap of 1 % fall, without synchronization. *Test:* sign tests k = 1 against 3 and 3 against 6 on the evaluations to the target. *Against:* more evaluations with more constructors in significantly more seeds.
- **H5.** In A5 the optimum can be lost. *Test:* at least one run of A5 excludes the optimal tour, and the test of §9 shows the case. *Against:* no run of A5 loses it. That result is still reported, with the share of runs in which the uncertified unit pruned at all.
- **H-W.** The yield of the windows (below) grows with their tightness and is close to zero without them. *Test:* the median yield over seeds at each width, with bootstrap 95 % intervals (10,000 resamples, seed recorded). *Against:* a yield without windows whose interval lies above zero, or medians that do not fall from width 100 to width 750. This is the control that can fail.

**Yield of the windows** (Definition 5 of the paper): W is the evaluations of A1 without G3–G5 to a gap of 1 %, W(x | g, w) the evaluations of A1 with them, and W_ρ the evaluations spent by `recognize` and `certify` on G3–G5. The yield is (W − W(x | g, w) − W_ρ) / W. A run that does not reach the target within the budget counts the budget, and it is reported as censored.

**Rediscovery.** The preprocessing tests of Dumas et al. (1995) eliminate arcs by fixed rules on the windows. `scripts/rediscovery.py` applies them to each instance of the family. The measure is the share of the arcs they eliminate that the agents exclude by themselves from G3–G5. Arcs that the agents exclude beyond the tests are listed. No hypothesis is preregistered for this share; it is reported as a description.

## 7. Measures

- the units of the library by cell over the evaluations of a run (Figure 2: one run of A3, seed 1, with the gap on a second axis);
- the share of arcs and of the prefix space excluded with a certificate;
- the match rate and the lift of each empirical unit;
- the rate of feasible constructions;
- the gap to 3,415 (and to 3,492 under the environment, as a description only);
- the evaluations to a gap of 1 %;
- the cost of certification against the evaluations it saves;
- the yield at each width of the family, and the share rediscovered;
- the replay result.

An evaluation is one invocation of a constructor whose candidate is judged, admitted or not. The analysis is done by `scripts/zero.py`, written and committed with this file before any run. Every table and figure of §6.2 of the paper is produced by it from the records.

## 8. Runs and budgets

| Set | Variants | Seeds | Runs |
|---|---|---|---|
| the instance (half-width 750) | A0, A1, A2, A3, A4 (k = 1, 3, 6), A5, Reference | draw seeds 1–20 | 9 × 20 = 180 |
| the window family | A0, A1, A3 at half-widths 100, 250, 500, 750 and without windows | draw seeds 1–20 | 3 × 5 × 20 = 300 |

All variants of a set run at one budget of evaluations, fixed in a pilot (A0 and A1 on seeds 1–3) and recorded in `system.json` before the other runs; it is never tuned per variant (open question Q11). Runs are under the agenda, so each is deterministic once its seeds are recorded. A4 is run once more under workers with random pauses (seeds 1–3), to show that the record replays without synchronization other than the record.

## 9. Acceptance tests

`tests/test_tsp_zero.py`:

- every certified exclusion of every run is tested against the known optimal tour of its instance, and none removes it;
- A5 can lose the optimum: on a small instance written in the test, the uncertified unit excludes the only optimal tour;
- no criterion lets an empirical unit exclude, except in A5 (the warrant test);
- every record replays in full, and the first divergence would name the event;
- the copies of the library in `lib.py` equal `library/general.py`.

## Amendment 1 (4 December 2026, after the pilot, before the main runs)

**The pilot.** The pilot of §8 ran A0 and A1 on seeds 1–3, at one million evaluations each, in a native prototype (`prototype.py`, results in `pilot/pilot_A0_A1_seeds1-3.json`):

| Variant | Seed | Feasible tours | First feasible (evaluations) | Best | Gap to 3,415 |
|---|---|---|---|---|---|
| A0 | 1, 2, 3 | 0, 0, 0 (of about 250,000 attempts each) | — | — | — |
| A1 | 1 | 11 | 826 | 3,923 | 14.8 % |
| A1 | 2 | 7 | 130 | 4,006 | 17.3 % |
| A1 | 3 | 5 | 50 | 4,161 | 21.8 % |

No certified exclusion removed the optimal tour (the gate of the plan, first part). Almost all exclusions came from precedence (G4) and from a city that can no longer be reached in time by any path (built upon G5 by derivation); G3 and the direct form of G5 never fired, and G7 rarely, because the incumbents were weak.

**What changes, and why.** Three decisions of the co-authors, taken on the pilot:

1. *Where the runs execute.* One million evaluations would be about a million events per run if each added city were an event, which ZTES cannot run 480 times. All runs of §8 therefore execute natively. In addition, seeds 1–3 of every variant run in ZTES at a small budget, fixed when the example is written. They must agree with the native runs event for event, and every record must replay. This is the rule that `ksat-sym` already follows for its native curves.
2. *The target.* No run of the pilot reached a gap of 1 %, so the evaluations to that gap would be censored in every run. They are replaced by the evaluations to the first feasible tour, for the yield of H-W and for H4, and by the gap at the budget, for H2 and H3. The evaluations to a gap of 1 % are still reported, as a description, with their censoring.
3. *The budget.* One million evaluations per run, for every variant (open question Q11). A1 was still improving at that budget.

The hypotheses, the variants, the seeds and the acceptance tests are unchanged.

**Note on Proposition 2 (4 December 2026, during the main runs; no change to them).** Version 10_6 of the paper states Proposition 2 with one order, fixed before the first exclusion of a symmetry or a dominance, under which the witness of each such exclusion is strictly smaller. This example has no exclusion by symmetry. The dominance G6 meets the condition with an order fixed in its definition: tours are compared by the pairs of length so far and arrival time at each position, read from the end back. A prefix replaced by one that is no longer and no later, and strictly shorter or earlier, gives a tour that is no longer and strictly smaller in that order. H1 is read accordingly: a dominance may exclude the known optimal tour, only for a tour at least as good, which is why the check of the optimum in `prototype.py` does not count G6.

## Amendment 2 (4 December 2026, during the main runs, before the runs of A4-iso)

**Why.** H4 asks whether more constructors sharing one library reach a target sooner at the same total budget. A gain there can come from two sources: k independent trajectories, of which the best is kept, and the sharing itself, in which a unit published by one constructor excludes, or is built upon, in the attempts of another. Only the second is the cooperation of the title, and A4 does not separate them. The co-authors decided to add the comparison in its shortest form; a fuller study of parallelism that enriches the shared context is further work (§8.2 of the paper).

**What the authors had seen.** A4 with sharing had run on seeds 1–13 of the main batch, and A4-iso once, on seed 1 with k = 3, as a check of the code (3,741 against 3,602 with sharing). No other run of A4-iso had been made.

**The arm.** A4-iso runs k = 3 and k = 6 constructors of A4, each with its own library, memo of prefixes, empirical counts and incumbent, interleaved attempt by attempt as in A4, at the same total budget of one million evaluations. Constructor i draws from the same stream as constructor i of A4 (seed · 1000 + i), so the comparison is paired by seed. Saturation (G15) is judged for each constructor on the clock of the whole run, as in A4. The result is the best tour of the k. Seeds 1–20: 40 runs. Code: `parallel.py`.

**H4b.** At the same k and budget, sharing ends with a smaller gap than isolation. *Test:* for each k, a two-sided sign test on the paired gaps at the budget over seeds 1–20, ties dropped, α = 0.05. *Against:* at neither k does A4 end with the smaller gap significantly more often. If A4-iso ends with the smaller gap significantly more often at either k, that is reported as evidence that sharing narrows the search.

**Two measures of provenance**, described and not tested. `parallel.py` runs A4 again with the author of every unit of G6 and G7 kept beside it; the tracing adds bookkeeping only, and the result of each traced run must equal that of the main batch in its best tour, its curve and its first feasible tour (an acceptance check, 40 runs).
- *Cross exclusions:* the share of exclusions by G6 and G7 justified by a unit that another constructor published, a dominating prefix or the incumbent. *(Refined in the note below.)*
- *Composite improvements:* the share of improvements of the incumbent made in an attempt that used such an exclusion or started from a prefix of another constructor's incumbent. *(Refined in the note below.)*

The hypotheses H1–H5 and H-W, the other variants and their runs are unchanged.

*Note on the measures of provenance (4 December 2026, after 6 traced runs, before the other 34).* A third review pointed out that a unit is not simply "published by a constructor": its evidence may come from the attempts of several. The tracing now keeps for every recorded prefix the set of constructors whose attempts its evidence comes from (the one that wrote it and, when its attempt started from a prefix of the incumbent, the authors of that incumbent), and for the incumbent the set of the attempt that found it. The exclusions of G6 and G7 are counted by the kind of the unit behind them: *own*, *another's*, or *joint* (two authors or more). The improvements of the incumbent are counted as built on others (the attempt used another's or a joint unit, or started from another's incumbent) and as joint tours (the tour itself has two authors or more). The six traced runs made before this note are run again; the runs of A4-iso are not affected. The traced run of seed 1, k = 3, again equals that of the main batch.

*Note on a causal measure of provenance (4 December 2026, during the runs, before any analysis of A4).* The measures above count which units a decision used. A third measure, described and not tested, asks which decisions those units changed. For a sample of the decisions of each traced run of A4 (every 1,000th opening of a decision, fixed by its index), the decision is computed again at its frozen state with the foreign and joint units of G6 and G7 removed, with the same draw. A decision counts as changed by cooperation when its chosen city, or its end of the attempt, differs. The analysis script recomputes these decisions offline; it consumes no draw of the run and changes no run.

## Note on the analysis (4 December 2026, after all runs)

§7 says that `scripts/zero.py` was written and committed with this file before any run. It was not: the preregistration commit (68d6e7a) holds this design, with the decision rules of §6, but no analysis script. The script was written after the 580 runs of §8 and the 80 runs of Amendment 2 had finished, and it applies the rules of §6 and of the Amendments without change: the checks of H1 and H5, the sign tests of H2, H3, H4 and H4b, and the bootstrap of H-W (10,000 resamples, seed 20261204). In the yield of H-W, W_ρ is the number of units of G3–G5 published at recognition, the difference of `recognized` between A1 and A1- in the records.

Four items of the design are open at this analysis and are reported as such: the runs of seeds 1–3 in ZTES that must agree with the native runs event for event (Amendment 1, point 1), so the replay part of H3 is not yet tested; the share rediscovered (`scripts/rediscovery.py` was not written); the figure of §7, the units by cell over one run of A3, which the native runs do not record (the paper shows the gap over the evaluations instead); and the offline recomputation of the causal measure of provenance.

    python scripts/zero.py --runs tsp_zero_runs.jsonl --parallel tsp_zero_parallel.jsonl --figure figure3.png

## 10. Files

```
system.json                      instance (reused from vns-tw), k, the budget, the thresholds, plan, expect
family.json                      the five instances of the window family and their reference values
lib.py                           the helpers of this example and, between markers, the copies of G2–G8, G12, G13, G15
abstractions/draw/               [ω] boundary   [τ] well-formed seeds
abstractions/construct_1/ … _k/  [ω] one more city   [τ] consistent with the statuses of vns-tw
abstractions/diagnose/           [ω] first inadmissible position or length   [τ] true of the attempt
abstractions/recognize/          [ω] a general unit with its witness   [τ] the witness checks
abstractions/certify/            [ω] a concrete certified unit   [τ] its justification checks
abstractions/mine/               [ω] an empirical unit with its support   [τ] the support is that of the record
abstractions/incumbent/          [ω] the best feasible tour   [τ] equal to its definition
abstractions/agent/              [ω] activation or retirement   [τ] support above threshold; no uncertified exclusion
abstractions/kpi/                [ω] indicators   [τ] each equal to its definition
prototype.py                     the native agents (Amendment 1); not executed by ZTES
parallel.py                      A4 traced and A4-iso, sharing against isolation (Amendment 2); not executed by ZTES
../../scripts/zero.py            the analysis of §6 and the Amendments, written after the runs (note on the analysis)
pilot/                           the results of the pilot
```

## References

- Dumas, Y.; Desrosiers, J.; Gelinas, E.; Solomon, M.M. An optimal algorithm for the traveling salesman problem with time windows. *Operations Research* 1995, 43, 367–371.
- Held, M.; Karp, R.M. A dynamic programming approach to sequencing problems. *Journal of SIAM* 1962, 10, 196–210.
- Mingozzi, A.; Bianco, L.; Ricciardelli, S. Dynamic programming strategies for the traveling salesman problem with time window and precedence constraints. *Operations Research* 1997, 45, 365–377.
- Plotkin, G.D. A note on inductive generalization. *Machine Intelligence 5*, 1970, 153–163.
- Dorigo, M.; Gambardella, L.M. Ant colony system: a cooperative learning approach to the traveling salesman problem. *IEEE Transactions on Evolutionary Computation* 1997, 1, 53–66.
