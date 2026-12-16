# tsp-anomaly: what a recognized anomaly yields, from zero, on the TSP with time windows — design (draft 2 with Amendment 1, frozen before the main runs; not preregistered in a public registry)

*Draft 2 of 5 December 2026, after the review of the protocol, with Amendment 1 of the same day (end of this file), after the pilot; committed before the main runs. The rules C1–C10 of `protocol-common` apply and are cited by number. Cooperation among constructors has moved to its own design, tsp-coop. Points marked **[O1]**–**[O7]** are open, with a default, and listed at the end.*

## 0. Relation to tsp-zero

tsp-zero (release 1.1.0) is treated as a pilot. Its results have been seen, so none is used as confirmatory evidence, and every instance here is new: its windows come from seeds not used before. What it taught, and what each lesson changes:

| Finding in tsp-zero | Change in this design |
|---|---|
| The budget counted chosen cities, not the 33–43 checks of exclusion per evaluation | Work in operations, one budget for every arm (§3, C1) |
| A3 differed from A2 in two decisions, and the gain came from the change at saturation | Each decision of the agent has its own arm (§4) |
| G3 and G5 never fired: on a matrix with the triangle inequality the derived G5d excludes first | Each unit counted as the first that excludes and, on the sample, as any that applies (§5) |
| Without the window units no run found a tour, so the W of the yield was censored everywhere | Two measures of yield that are not censored by construction (§5) |
| The hardness of a first tour peaked near half-width 250 | A dense family of widths, five window seeds each (§2) |
| After the first incumbent, G7 lets only improving tours finish | Hardness measured before the first incumbent (§5) |
| The reference VNS reached 3,544 by descent and then rarely improved | A published heuristic for the TSPTW and an exact method (§4) |
| With 20 seeds a sign test detects only large effects | Seeds fixed by power (§8, C5) |
| H1 was checked on one optimal tour at the end of a run, G6 exempt | Every certificate checked when it is made (C3), with a test that must fail (C4) |
| Effects were claimed for a replayable record while the runs were native | Two labels of status on every number (C8) |
| The analysis script and the ZTES check were promised but not made before the runs | The design frozen before the pilot; the analysis script and the ZTES check before the main runs (C9, §9) |

## 1. Questions

- **Q1. Yield of the anomaly.** How much does the recognized tightness of the windows yield net of its recognition, and how do the yield and the hardness of a first tour vary with the strength of the anomaly?
- **Q2. Which component helps.** Of certified units, dominance and bound, empirical patterns, thresholds of support and a change of abstraction on saturation, which lower the gap at equal work, each added alone?
- **Q4. Warrant.** Does any certified exclusion fail its check, and can an uncertified exclusion lose the optimum?

(Q3, cooperation, is the subject of tsp-coop.)

## 2. Instances

**Family F.** The matrix of ftv38 (39 cities, asymmetric, triangle inequality). For each window seed g ∈ {101, …, 105}, `generate()` of vns-tw draws one reference tour and, at each half-width w ∈ {100, 150, 200, 250, 300, 350, 400, 500, 750}, windows around the arrival times on it; the 10 precedence pairs of seed g are those it draws at half-width 750, kept at every width of that seed and on its instance without windows, as tsp-zero kept the pairs of vns-tw. (The pairs of vns-tw cannot be used with another seed: they need not agree with its reference tour.) That gives 5 × (9 + 1) = 50 instances, each feasible by construction, written by `family2.py` with the SHA-256 of each; the pilot uses seed 100, whose 10 instances are not used later. Each optimum and the time to prove it are computed by the exact method [O1] and recorded, with the instance's SHA-256 in the manifest (C9), before any run.

**Family R (exploratory) [O2].** Instances from the generator of Rifki and Solnon (JAIR 2025), n = 30, across their width parameter at one horizon, implemented from the paper and checked against values it reports.

## 3. Work

An operation is one judgment of one candidate city by a constructor against its active library, one draw of a city by Z0, or one move judged by GVNS (C1). Budget B in operations, the same for every arm, fixed in the pilot so that the slowest arm of Q2 has stopped improving well before it; provisionally 5 × 10^7 [O3]. The independent checks of C3 are run in every run and reported apart; they are not part of B.

## 4. Arms

| Arm | Adds to the arm before it | Question |
|---|---|---|
| Z0 | draws only | baseline |
| Z1−W | certified precedence (G4) | the W of the yield |
| Z1 | + the units of the windows: G3, G5 and the derived G5d | Q1, Q4 |
| Z2 | + dominance (G6) and the incumbent bound (G7) | Q2 |
| Z3 | + empirical patterns G12 and G13, fixed weighting | Q2 |
| Z4a | + thresholds of support for activation and retirement | Q2 |
| Z4b | Z3 + the change of abstraction on saturation (G15) | Q2 |
| Z4 | Z3 + both | Q2 |
| Z5 (negative control) | Z1 + an uncertified unit allowed to exclude, as A5 | Q4 |
| GVNS | a general VNS for the TSPTW: that of Mladenović et al. (2013), which states its neighborhoods, their order and its parameters, rather than that of da Silva and Urrutia (2010), whose neighborhoods are not given in detail in open sources [O4] | reference |
| Exact | the method of §2 | reference: time to the optimum |

The constants of the empirical units and of the agent are those of tsp-zero. Those it states in evaluations, such as saturation after 50,000 evaluations without a new incumbent, keep that unit, the number of cities chosen, which every run still counts beside its operations.

## 5. Measures

- **Targets:** operations to the first feasible tour, to a gap of 10 % and of 5 %, and to the optimum; a run that misses a target counts B and is marked censored, with Kaplan–Meier medians.
- **Hardness before the first incumbent:** operations and attempts of Z1 to the first feasible tour.
- **Structural yield of the windows, Y_s:** on the sampled decisions of each run of Z1 (C6), the share of candidates that the units of the windows exclude and no other unit does.
- **Operational yield, Y_o** (Definition 4.7 of the paper): (W − W_g − W_ρ) / W, with W the operations of Z1−W to the first tour, W_g those of Z1, and W_ρ the operations spent recognizing G3–G5; described, with its censoring.
- **Units:** for every unit, exclusions as the first that excludes and, on the sample, as any that applies; the library by cell over the run (a snapshot every 10^5 operations) with the time of every publication, activation, retirement and governing event.
- **Change of a decision by class** on the sampled decisions (C6, C7), with its classes marked active or not applicable per arm.
- **Status** of every number (C8).

## 6. Hypotheses

Statistics as in C5; the tests of Q2 are adjusted by Holm's method.

- **H1 (warrant).** Every certificate of a certified unit, in every run, passes the independent check of C3 (the uncertified unit of Z5 issues none). *Against:* any invalid certificate, which stops the batch until its cause is found and is reported with the number of affected pairs.
- **H2.** Z3 ends with a smaller gap than Z2 at B.
- **H3a.** Z4a ends with a smaller gap than Z3. **H3b.** Z4b ends with a smaller gap than Z3. tsp-zero leads us to expect H3b and gives no expectation for H3a; both are tested as stated.
- **H5 (negative control).** At least one run of Z5 loses the optimum. *Against:* none does; the share of runs in which its unit pruned is reported either way.
- **H-W1 (control that can fail).** Y_s falls as the windows widen and is zero without them. *Test:* Spearman's rank correlation between half-width and the median Y_s of each of the 45 instances with windows, negative at α = 0.05, and Y_s = 0 on the 5 instances without windows.
- **H-W2 (a replication).** In tsp-zero a first tour was hardest at half-width 250 of the widths tried. On the new windows, Z1 needs more operations to a first tour at half-width 250 than at 100, and than at 750. *Test:* two sign tests on the 50 pairs (window seed, draw seed), both significant after Holm's adjustment. The width is fixed here, not chosen from the new data, so the test is not biased by the selection of a maximum; the full profile across the nine widths is described.
- **Described, not tested:** the profile of every arm across F, and the width at which each peaks; Y_o; the references; the change of decisions by class; the cost of each unit in operations and time.

## 7. Runs

| Set | Instances | Arms | Draw seeds | Runs |
|---|---|---|---|---|
| Q2, Q4 | F at w = 250 and 750, window seed 101 | Z0, Z1−W, Z1, Z2, Z3, Z4a, Z4b, Z4, Z5, GVNS | 30 | 600 |
| Q1 | the 50 instances of F | Z1, Z4 | 10 | 1,000 |
| ZTES check | F at w = 250 and 750 | every arm except GVNS | 1–3, small budget | 54 |

The runs of Z1 and Z4 on seeds 1–10 at w = 250 and 750 with window seed 101 belong to both sets and are run once, since they are deterministic: 1,560 native runs, each with every certificate checked. On the current engine a run takes about 8–9 µs per operation, checks included, so about 7 minutes at the provisional B: about 190 processor-hours in all, before the pilot fixes B. If the pilot shows that they need more than [O5], the draw seeds of Q1 fall to 6, with the loss of power stated; nothing else is cut.

## 8. Seeds and power

Draw seeds start at 1, window seeds at 101; the pilot uses window seed 100 and draw seeds 901–903. Thirty pairs give the sign test a power of about 0.8 against a 75 % share; the effects of H2 and H3 in tsp-zero were 85 %. The calculation is in the analysis script.

## 9. Acceptance tests

C3 and C4 on a small instance; Z5 loses the optimum on a small instance written in the test; no criterion lets an empirical unit exclude, except in Z5; the full rule set returns the actual outcome on every recomputed decision (C7); the sampling for C6 consumes no draw and leaves the run unchanged, shown by one pilot run with and without it; seeds 1–3 of every arm agree natively and in ZTES event for event and in their counts of operations, and every record replays in full, including every governing event; the analysis script runs on the pilot records and on a synthetic record with a known answer; the copies of the library equal `library/general.py`.

## 10. Order of work

1. Agree this design, tsp-coop and `protocol-common`; write the engines (`protocol/tsp_engine.py`, `protocol/tsp_coop_engine.py`), the checker (`protocol/tsp_checker.py`, C3), `gvns.py`, `exact.py`, `analysis.py` and their tests.
2. Freeze the design with the manifest of the code and inputs (C9).
3. Pilot (C10): it fixes B and measures the time of a run.
4. Freeze B and `analysis.py` with its tests, run on the pilot records (C9).
5. Gate: §9 passes.
6. Main runs; `analysis.py` unchanged.

## 11. History of the hypotheses

Before this design the authors had seen every result of tsp-zero and nothing of this experiment. The rest is C9.

## Open points (default in brackets)

- **[O1]** The exact method. *(A MIP with HiGHS, with its time limit and log.)*
- **[O2]** Family R. *(Exploratory, after F, if time allows.)*
- **[O3]** The budget B. *(Fixed in the pilot; provisionally 5 × 10^7 operations.)*
- **[O4]** GVNS. *(Mladenović, Todosijević and Urošević (2013, Yugoslav Journal of Operations Research), open access: a feasibility phase by VNS that minimizes infeasibility, then VND with best improvement over 1-opt, backward and forward OR-opt-2, backward and forward OR-opt-1 and 2-opt, in that order, and shaking by k random feasible OR-opt-1 moves with k_max = 30. Adapted here by treating a broken precedence as infeasible and by replacing the time limit with B in operations, each judged move one operation; every deviation is listed in `gvns.py`.)*
- **[O5]** The time available for the main runs. *(To be set by the co-authors.)*
- **[O6]** The name. *(`tsp-anomaly`, with tsp-zero kept as its pilot.)*
- **[O7]** Whether tsp-coop and tsp-anomaly share one prototype. *(Yes: one prototype with switches, so the units are the same code in both.)*

## Amendment 1 (5 December 2026, after the pilot)

*Version before: draft 2 above, as frozen in the pilot kit `oee-pilot-2026-12-05` (MANIFEST SHA-256 fed6a9ba…). Version after: this amendment, which overrides the sections it names. Agreed by the authors on 5 December 2026 (changes 3 and 8 in the evening of that day), before any run it affects. Seen before it: every record of the pilot (window seed 100, half-widths 250 and 750, draw seeds 901–903, budget 10^8, and the pilot runs of GVNS on the same instances); nothing of window seeds 101–105 or of draw seeds 1–30.*

**What the pilot showed.** No certificate of 4.08 billion failed the check of C3; all 166,282 sampled decisions reproduced. At half-width 250 (optimum 4,754) every arm with the window units except Z5 reached the optimum on every seed, while Z0, Z1−W and Z5 found no tour. At half-width 750 (optimum 3,221) the gaps at 10^8 ranged from 0.1 % (Z4b) to 23.9 % (Z2), and the median gap of every arm moved by at most one point between 5·10^7 and 10^8. Z1 needed 2,637–8,532 operations to a first tour at half-width 250 and 10,232–15,577 at 750, and completed a tour in 11.6 % of its attempts at 250 against 1.35 % at 750. Y_s of Z1 was 0.7534–0.7537 at 250 and 0.6996–0.6997 at 750. GVNS reached both optima, at 750 within 3·10^5 operations.

**Changes.**

1. *Budget [O3 closed], §3.* B = 10^8 operations for every arm of every set, Q1 included. Values at 10^7, 3·10^7 and 5·10^7 are read from the snapshots as anytime results.
2. *The optimum is not given to the runs, §2 and §5.* A run neither receives the optimum nor stops on reaching it; where the exact method had proved an optimal tour before the freeze, the run receives that tour only to record counterexamples (C3), which changes no decision. Every target (first tour, gaps of 10 % and 5 %, optimum) is computed by `analysis.py` from the curve of improvements against the exact value; the exact values and their SHA-256 enter the manifest before the analysis, no longer before the runs.
3. *Decision rule of H2, H3a and H3b, §6.* In each pair the arm with the smaller gap at B wins; at equal gap, the arm that reached its final value with fewer operations wins; equal in both is a tie. (At half-width 250 of the pilot every arm with the window units ended at the optimum, so the gap alone ties them.) Each of the three hypotheses is tested once, on the 60 pairs of both widths, with Holm's adjustment over the three; each width is also described apart, by gap and by operations to the optimum with censoring, so that effects of opposite sign at the two widths are not hidden. The primal integral of each run (Berthold 2013: the gap integrated over the operations from 0 to B, 1 before the first tour, divided by B) is added as a described measure, not tested.
4. *Q2 and Q4 across instances, §7.* The 30 pairs at each half-width are the five window seeds 101–105 × draw seeds 1–6, instead of window seed 101 × draw seeds 1–30: the same power and cost, and a conclusion about the family of windows rather than one instance. The runs of Z1 and Z4 in Q2 are those of Q1 with draw seeds 1–6.
5. *Exact method [O1 closed], §2.* HiGHS with the formulation of tsp-zero/optima.py; 3,600 s for each of the 45 instances with windows, 24 h for each of the 5 without. Where optimality is not proved, the best tour, the lower bound and the status are recorded, and gaps are reported against both the best known tour (of HiGHS or of any run) and the bound. A multi-commodity flow formulation tried on the pilot instance without windows was not better (bound 1,565 against 1,587 after 600 s).
6. *GVNS [O4 closed].* Implemented in `protocol/gvns.py` from the text of Mladenović et al. (2013), whose Algorithm 1 is printed as a figure, with the first phase of da Silva and Urrutia (2010) as described by Amghar, Cordeau and Gendron (CIRRELT-2019-29); every deviation is listed in the file.
7. *Execution [O5 closed], C1.* Native runs on PyPy 3.12 under Windows 11 on one Intel i5-10210U (8 logical processors), eight processes at a time, the exact method on CPython 3.13 beside them; every record carries its interpreter and platform. On 5 December 2026 the pilot run Z1, w = 750, seed 901 gave the same best tour after 10^6 operations (4,195) under CPython 3.13 on Windows, CPython 3.10 on Linux and PyPy 3.12 on Windows.
8. *The ZTES check after the main runs, §9 and §10.* The check that seeds 1–3 of every arm agree natively and in ZTES event for event, and replay in full, is made after the main runs and before the analysis, instead of before the main runs; the runs are deterministic, so its outcome does not depend on when it is made, and the validity of every exclusion rests on the check of C3 in every run, not on it. If it finds a disagreement, its cause is found first; a fault of the native engine is corrected and the runs of every affected arm are repeated, and the repetition is reported; a fault of the ZTES encoding is corrected in the encoding. Until a disagreement is resolved, no number carries the label of a ZTES check (C8). The other acceptance tests of §9 still pass before the main runs.
9. *H-W2 is kept unchanged.* On the pilot instance Z1 found a first tour sooner at half-width 250 than at 750 in all three runs, the opposite of the order H-W2 predicts for 250 against 750. The hypothesis stays as written, as a replication that can fail; the authors record here that the pilot points against it.

**Runs after the amendment.**

| Set | Instances | Arms | Draw seeds | Runs |
|---|---|---|---|---|
| Q1 | the 50 instances of F | Z1, Z4 | 1–10 | 1,000 |
| Q2, Q4 | F at w = 250 and 750, window seeds 101–105 | Z0, Z1−W, Z2, Z3, Z4a, Z4b, Z5, GVNS (Z1 and Z4 from Q1) | 1–6 | 480 |
| Exact | the 50 instances of F | HiGHS | — | 50 |
| ZTES check | F at w = 250 and 750, window seed 101 | every arm except GVNS | 1–3, small budget | 54 |

1,480 native runs at B = 10^8, each with every certificate checked; with the 76 runs of tsp-coop, about two to three days on the machine of change 7.

## Results of the main runs (8 December 2026)

The 1,556 main runs (76 of tsp-coop, 600 of Q2, 880 of Q1) ran natively from 5 December 22:18 to 8 December
10:46 on PyPy 3.12 under Windows 11, eight at a time, from the kit `oee-main-2026-12-05` (revision b808697;
every file equal to its manifest). The records, `main_runs.jsonl` (165,162,539 bytes, SHA-256
6bd43f3d22866424d906f5ca5d477ace28ede5ddf2332d598ca0891b123506a9), go to Zenodo with the release, not to
git. `analysis.py` ran on them unchanged, with `exact_for_runs.json` as the exact values; its output is
[`results/analysis.md`](results/analysis.md) and `results/analysis.json`, and
[`results/figure-width-profile.png`](results/figure-width-profile.png) draws Q1 from it.
Every number is native; its ZTES degree is open (C8).

**Decisions of the authors after the runs (8 December 2026).**

1. *Order.* The analysis was run before the ZTES check of seeds 1–3, which change 8 of Amendment 1 placed
   before it. The runs are deterministic and the script frozen, so the order changes no number; until the
   check is made and agrees, no number carries the label of a ZTES check.
2. *H1.* The script reports H1 as "rejected" because it counts every certified exclusion of a prefix of the
   given optimal tour as a counterexample. All 1,533 such exclusions, in 79 runs, are dominances (G6) whose
   certificates passed the independent check (`valid: true`), and 77 of these runs reached the optimal value.
   A dominance may exclude one optimal tour for another at least as good (protocol, C3), and §6 refutes H1
   only by an invalid certificate, of which there are 0 in 1.17 × 10^11. H1 is therefore judged
   **supported** as §6 states it, and the count of the script is reported beside it.
   The [two archive checks](h1-audit/README.md) reproduce the count and verify G6 dominance for the eight distinct cases.
3. *Exact values.* HiGHS proved the optimum of 48 instances before the freeze; for the two instances without
   windows of window seeds 101 and 103 the computation of 24 h of Amendment 1 (change 5) has not been run,
   and their gaps are against the best tour known (any run), as change 5 provides.
4. *Exact values completed (15 December 2026).* The 24-hour HiGHS runs of change 5 were then made for the
   five instances without windows (`exact.py --set main --only open --limit-open 86400 --workers 5`, CPython
   3.13 on Windows 11; records in [`exact_main.jsonl`](exact_main.jsonl), each tour checked by `tour_check`).
   They reproduce the three optima already known (seeds 102, 104, 105), prove the optimum of seed 101
   (1,643, after 20,672 s), and leave seed 103 at the limit with a tour of 1,673 and a lower bound of 1,635
   (2.3 %). [`exact_complete.json`](exact_complete.json) is `exact_for_runs.json` with the two new records
   added. `analysis.py`, unchanged, run on it gives
   [`results/analysis-exact-complete.md`](results/analysis-exact-complete.md) (and `.json`); against the
   frozen output only two rows change, Z1 and Z4 without windows: medians of 135 % and 96.6 % (were 132 % and
   89.7 %), and Z4 reaches the target in 0 runs (were 2, which had reached the best tour known among the runs,
   not the optimum). No hypothesis changes. The figure with these values is
   [`results/figure-width-profile-exact-complete.png`](results/figure-width-profile-exact-complete.png).

**Results.**

| Hypothesis | Result |
|---|---|
| H1 | supported: 0 invalid of 116,848,744,427 certificates; 1,533 checked dominances excluded the given tour |
| H2 (Z3 against Z2) | supported: 52 / 8 / 0 of 60 pairs, p (Holm) = 1.6e-8 |
| H3a (Z4a against Z3) | no reliable difference at this budget: 31 / 29 / 0, p = 0.90 |
| H3b (Z4b against Z3) | supported: 30 / 4 / 26, p (Holm) = 1.2e-5 |
| H5 | supported: Z5 lost the optimum in 39 of 60 runs (no tour in 36) |
| H-W1 | supported: Spearman's rho = -0.62, one-sided p = 2.4e-6; Y_s = 0 on the 5 instances without windows |
| H-W2 | not supported: 250 against 100, 34 / 2 / 14 (p = 3.9e-8); 250 against 750, 20 / 27 / 3 (p = 0.38) |

Described: without the units of the windows (Z0, Z1−W) no run found a tour at half-width 250 or 750. At 750
the median gaps at 10^8 were 17.9 % (Z2), 12.8 % (Z3), 8.7 % (Z4a), 3.7 % (Z4b). GVNS reached the optimum in
all 60 runs (Kaplan–Meier medians: first tour after 426 and 1,006 operations, optimum after 10,157 and 196,999).
In Q1, Z1 reached the optimum in 50, 50, 50, 44, 26, 3, 0, 0, 0 of 50 runs at half-widths 100–750, Z4 in
50, 50, 50, 50, 50, 49, 46, 36, 7; without windows, medians of 132 % and 90 % above the best tour known
(135 % and 97 % against the completed exact values, decision 4).
The median Y_s over the five window seeds fell from 0.75 at half-width 100 to 0.68 at 750.
