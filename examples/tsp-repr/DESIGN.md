# tsp-repr: representation and recognition: design (step 0, preregistered)

*Companion paper: Observable, Governable, Cooperative (§7.2, G9–G11 in Table 7, proposed study). The agent is that of [`tsp-zero`](../tsp-zero/DESIGN.md) without windows and precedence; the general units come from the [library](../../library/README.md). Status: preregistered. The hypotheses, measures and analysis below were written before any run; the commit that adds this file is tagged, and results are compared with what is written here.*

**What this example adds.** A measure of what the one-dimensional representation erases and of what recognition gives back. The same Euclidean instance is given in five ways: as points, as a distance matrix, as a matrix with the general pattern "the distances come from points in the plane", and as two matrices that carry no planar anomaly. In the plane an optimal tour does not cross itself (Flood 1956). A pair of edges whose two reconnections are both shorter never appears in an optimal tour, whatever the distances (G9). The arms differ in how the agent finds candidate pairs, not in how a pair is checked: every exclusion is checked in the instance's own distances. Two arms are controls in which the thesis predicts no gain. A gain there would count against it.


**Notation (4 December 2026, before any run of this example).** The arms were called R1–R5 and the hypotheses H-R1–H-R4 when this design was tagged; they are now T1–T5 and H-T1–H-T4, so that they are not read as the rules R1 and R2 of the calculus, and the recognizer of Definition 4.7 is written ρ. Nothing else changed.

## 1. Instances

| Instance | Cities | Distances | Optimum | Optimal tour |
|---|---|---|---|---|
| eil51 (main) | 51 | TSPLIB EUC_2D, rounded to integers | 426 | `eil51.opt.tour` (TSPLIB) |
| berlin52 (second) | 52 | TSPLIB EUC_2D, rounded to integers | 7,542 | `berlin52.opt.tour` (TSPLIB) |

## 2. Arms

| Arm | What the agent is given | How it finds candidate pairs | Warrant of what it builds |
|---|---|---|---|
| T1 coordinates | the cities as points | crossing segments (G9), the order of the convex hull (G11) | G9 certified per pair in the rounded distances; G11 used only to order |
| T2 matrix | the distance matrix alone, as `fri26` is given | pairs of edges from the recorded tours and diagnoses, checked by the four-point inequality (G9) without the notion of the plane | certified per quadruple |
| T3 matrix + `embed` | the matrix, and an abstraction that recognizes G10 | as T1, on the recorded embedding, after it is admitted | empirical until each unit passes its own check (G9 in the distances) |
| T4 noisy matrix (control) | the matrix of T2 with each distance multiplied by a recorded factor in [0.8, 1.2], kept symmetric | as T2; `embed` is tried and should be refused | nothing built upon the plane; G9 certified per quadruple where it holds |
| T5 random matrix (control) | a random symmetric matrix with the same multiset of distances as T2 | as T2; `embed` is tried and should be refused | no planar recognition admitted; correctness kept |

Every arm has the units common to all: G2 (canonical start), G6 (state reached twice), G7 (prefix that cannot beat the incumbent), G12 (repeated failure) and G13 (arcs shared by good tours, empirical).

`generate_matrices.py` writes the matrices of T4 and T5 from recorded seeds (noise seed 1 and shuffle seed 1 for each instance). It is not executed by ZTES; its output is part of `system.json`, and a test checks it.

## 3. Lifting

The abstractions of `tsp-zero` without the windows: `draw`, `construct_1 … construct_k`, `diagnose`, `recognize`, `certify`, `mine`, `incumbent`, `agent`, `kpi`. T3, T4 and T5 add one:

| Abstraction | [ω] proposes | [τ] admits |
|---|---|---|
| `embed` | integer coordinates for every city, scaled and rounded, from classical multidimensional scaling (Torgerson 1952) computed in the ontology | the residual of the recorded coordinates against the matrix, computed in integer arithmetic, is at most the threshold of `system.json` |

**Recording the embedding.** The embedding is computed in floating point, so replay must not depend on computing it again. The candidate of `embed` therefore carries the coordinates themselves, and its criterion checks the residual from them in integer arithmetic. What is recorded is the embedding, not its computation.

**The threshold** is fixed here, before any run. The mean absolute difference between the matrix and the rounded Euclidean distances of the recorded coordinates must be at most one unit of distance. That is twice the largest error that the rounding of TSPLIB introduces in a single pair. The noise of T4 (a factor uniform in [0.8, 1.2]) moves a distance by a tenth of its value on average, three to four units on eil51, so it should not pass.

**Risk.** Classical MDS needs an eigen-decomposition. In the restricted language of ZTES it must be a bounded power iteration for two dimensions. If that proves awkward, `embed` may take its candidate from a boundary input computed outside ZTES, since its criterion checks the residual anyway; its cost is then reported as time, apart from the invocations.

## 4. Hypotheses and decision rules

- **H-T1.** T3 recovers most of what T1 has. *Test:* the median share of edge pairs excluded with a certificate at the budget, over seeds 1–20, and a sign test of T3 against T2 on the evaluations to a gap of 1 %. *Against:* a median share in T3 below half that of T1, or T3 not better than T2 in significantly more seeds (two-sided, α = 0.05).
- **H-T2.** The share of edge pairs excluded with a certificate is highest in T1 and lowest in T2. *Against:* a median share in T2 at least that of T1.
- **H-T3.** No exclusion in any arm removes the optimal tour. *Against:* any such exclusion. It is an error of the implementation, handled as in H1 of `tsp-zero`.
- **H-T4.** In T4 and T5 `embed` is refused, or admitted with a residual above its threshold; the yield of the planar anomaly is zero or negative; correctness is kept. *Against:* `embed` admitted below its threshold on T4 or T5 for any seed, or a median yield above zero whose bootstrap 95 % interval excludes zero.

**Yield of the planar anomaly** (Definition 4.7 of the paper): W is the evaluations of T2 to a gap of 1 %, W(x | g, w) those of T3, and W_ρ the invocations of `embed` plus the iterations its ontology reports with its candidate (recorded and checked for consistency at replay). The yield is (W − W(x | g, w) − W_ρ) / W. In T4 and T5, when `embed` is refused nothing is built upon it, so the run without `embed` is the same run less its invocations. If `embed` is admitted there, the seed is run once more without it to give W. A run that does not reach the target within the budget counts the budget, and it is reported as censored.

## 5. Measures

- the share of edge pairs excluded with a certificate;
- the evaluations to a gap of 1 %, and the gap at the budget;
- the residual of the embedding;
- the share of units derived from the embedding that pass their check;
- the yield of the planar anomaly, with the cost of `embed` counted as its masking depth;
- the replay result.

The gap between T1 and T2 measures what the one-dimensional representation erases, and the gap between T2 and T3 what recognition gives back. *(Reading of 4 December 2026, before any run: the gap between T2 and T3 isolates what recognition gives back, since both arms hold the same matrix. The gap between T1 and T2 mixes two effects, the information that the coordinates carry and the rounded matrix lacks, and the low cost of recognizing the plane from coordinates; it bounds what the representation costs from above, and is reported as such. In T4 and T5 the control is the yield of `embed` over the four-point check G9 on the same matrix, as the paragraph on the yield above already defines it. The runs and the decision rules are unchanged.)* The analysis is done by `scripts/zero.py`, written and committed with this file before any run.

## 6. Runs and budgets

5 arms × draw seeds 1–20 × 2 instances = 200 runs, under the agenda, at one budget of evaluations per instance. The budget is fixed in a pilot (T2 on seeds 1–3) and recorded in `system.json` before the other runs (open question Q11). The noise of T4 and the shuffle of T5 come from recorded seeds, so every matrix replays. The order of work is T2 first (it needs no new unit), then T1, T4 and T5, then T3 with `embed`.

## 7. Acceptance tests

`tests/test_tsp_repr.py`:

- every crossing exclusion holds in the rounded distances (G9 checked, not assumed from the geometry);
- the check of `embed` is exact: the residual is recomputed in integers from the recorded coordinates;
- no exclusion of any arm removes the optimal tour of its instance;
- the matrix of T4 is symmetric and within the stated factors; the matrix of T5 has the same multiset of distances as T2;
- every record replays in full;
- the copies of the library in `lib.py` equal `library/general.py`.

## 8. Files

```
eil51.tsp, berlin52.tsp          TSPLIB instances, with their optimal tours
generate_matrices.py             the matrices of T4 and T5 from recorded seeds (not executed by ZTES)
t1/ … t5/                        one system.json per arm and instance
lib.py                           the helpers of this example and, between markers, the copies of G2, G6, G7, G9–G13
abstractions/embed/              [ω] integer coordinates from MDS   [τ] integer residual at most the threshold
```

## References

- Flood, M.M. The traveling-salesman problem. *Operations Research* 1956, 4, 61–75.
- Reinelt, G. TSPLIB: A traveling salesman problem library. *ORSA Journal on Computing* 1991, 3, 376–384.
- Torgerson, W.S. Multidimensional scaling: I. Theory and method. *Psychometrika* 1952, 17, 401–419.
