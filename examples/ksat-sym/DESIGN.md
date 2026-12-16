# ksat-sym: symmetry in k-SAT: design (step 0, preregistered)

*Companion paper: Observable, Governable, Cooperative (§5.4, §6.1.2, Proposition 4.8). Builds on [`ksat`](../ksat/DESIGN.md), whose abstractions it keeps unchanged; the general units come from the [library](../../library/README.md). Status: preregistered. The hypotheses, measures and analysis below were written before any run; the commit that adds this file is tagged, and results are compared with what is written here. Amended once, before any run (Amendment 1).*

**What this example adds.** One anomaly, symmetry, recognized during the run and built upon. The pigeonhole formulas PHP(n+1, n) need refutations of size exponential in n in resolution (Haken 1985), and with a rule of symmetry they have short proofs (Krishnamurthy 1985; Urquhart 1999). They are the cleanest case in which the discovery of an anomaly changes how the work grows. The agents start from the clause abstractions of `ksat` with no knowledge of the symmetry. A permutation is admitted only with its check. Every clause built upon it carries the permutation that justifies it, and replay checks the permutation again. A masking ladder separates the cost of recognizing the symmetry from the work after it.

The small study run under Amendment 1 (four relabeled PHP formulas, three arms, the schema,
language and metarule transfers) is in [small/README.md](small/README.md), with its
[protocol](small/PROTOCOL.md) and [results](small/results/RESULTS.md). The growth and masking
comparisons below remain open.

## 1. Instances

| Family | Sizes | Variables | Clauses | Verdict |
|---|---|---|---|---|
| PHP(n+1, n) | n = 3 to 8 in OEE, to 10 natively | (n+1)·n: 12 at n = 3, 72 at n = 8 | (n+1) + n²(n+1)/2: 22 at n = 3, 297 at n = 8 | UNSAT |
| PHP(n, n) | n = 3 to 8 | n² | n + n²(n−1)/2 | SAT |

`scripts/ksat_system.py` writes each system from a DIMACS file, as for `ksat/php43`. PHP(n, n) is satisfiable. It shows that orbit and breaking clauses keep its models, and it is where the negative control can produce a false verdict.

**Masking ladder.** The same symmetry is masked to increasing depth, to measure the cost of recognition apart from the work after it.

| Level | Formula | What the recognizer must do | Expected |
|---|---|---|---|
| M0 | PHP as written | try the transpositions of pigeons and of holes by index | recognition in polynomial time; full yield |
| M1 | variables renamed and clauses shuffled by a recorded seed | find the automorphisms of the clause graph, with no help from names | the same group, a higher cost of recognition, a lower yield |
| M2 | M1 plus a few clauses that break part of the symmetry | find the subgroup that remains | a smaller group, a lower yield; correctness kept |

The renaming seeds are 1–5. At M2 the added clauses are fixed in `system.json`: unit clauses that place pigeon 1 in hole 1 and pigeon 2 in hole 2, so the symmetric group on the remaining pigeons and holes remains.

## 2. Lifting

The abstractions of `ksat` stay as they are: the clause abstractions `c1 … cm`, the learned clauses `l1, l2, …`, `round`, `decide`, `learn`, `adapt` and `verdict`. Three are added.

| Abstraction | [ω] proposes | [τ] admits |
|---|---|---|
| `symmetry` | a permutation of the variables, such as a transposition of two pigeons or of two holes (M0), or a generator found by a bounded partition-refinement search on the clause graph (M1, M2) | only a permutation that maps the clause set onto itself (G1), checked in polynomial time |
| `orbit` | for a learned clause C and an admitted symmetry σ, the clause σ(C) | only if σ is admitted and C is in the record; σ(C) is implied by F, since F is invariant under σ and F implies C |
| `breaking` | clauses that keep one representative of each orbit (lex-leader for the admitted permutations; Crawford et al. 1996) | only clauses justified by an admitted permutation; they preserve satisfiability, not implication |

An orbit clause is a certified anti-pattern by derivation: it is analogous to C relative to the admitted symmetry, and replay checks the permutation and the chain of C. A breaking clause is a certified anti-pattern of another kind: every assignment it excludes has an image under an admitted permutation that it does not exclude.

**If the refinement search is too slow in ZTES.** The restricted language of ZTES allows only bounded loops. If the partition-refinement search proves too slow, `symmetry` may take its candidate generators from a boundary input, computed outside ZTES by a graph-automorphism tool (Darga et al. 2004; Junttila and Kaski 2007). Its criterion checks each permutation anyway. The cost of recognition is then the tool's time, reported apart from the invocations. This is the same rule as for the embedding of `tsp-repr`.

## 3. Variants

| Variant | Adds | What it tests |
|---|---|---|
| V1 | learning alone (`ksat` as it is) | baseline |
| V2 | + `symmetry` and `orbit` | analogy relative to a recognized symmetry |
| V3 | + `symmetry` and `breaking` | certified breaking |
| V4 | + both | both kinds of symmetry clauses |
| V5 (negative control) | breaking clauses from a permutation admitted without its check, on PHP(n, n) | the warrant rule: the verdict can become a false UNSAT, and replay under the true criterion refuses the forged permutation and names its event |

## 4. Checking an UNSAT verdict

With V1 and V2 the refutation is pure resolution (orbit clauses are implied), and the existing checker of `ksat` applies. With V3 and V4 it uses breaking clauses, so the checker is extended by one rule: a clause is accepted if an admitted permutation justifies it as a lex-leader clause. The extension is tested against all assignments on PHP(4, 3) (4,096 assignments) and PHP(5, 4) (about one million). The breaking clauses must keep at least one model of every satisfiable formula in a set of small formulas written in the test, PHP(n, n) for n = 3 and 4 among them.

## 5. Hypotheses and decision rules

The runs are deterministic once the seeds are recorded, so the hypotheses are judged on the counts, not by tests over seeds, except on the masking ladder.

- **H6.** Without symmetry, the conflicts and the length of the refutation grow exponentially in n. *Test:* over n = 3 to 10 for V1 (native beyond the OEE budget), compare an exponential model (log conflicts linear in n) with a polynomial one (log conflicts linear in log n) by their residual sums of squares. *Against:* the polynomial model fits better.
- **H7.** With orbit clauses or breaking, the conflicts grow much more slowly, and every orbit clause and every breaking clause carries its permutation, which replay checks again. *Test:* the same comparison for V2, V3 and V4, and the growth factor per step of n against that of V1. *Against:* a growth factor for V4 that is not below that of V1, or any symmetry clause that does not replay.
- **H8.** The agents admit the symmetry from the instance alone, before any orbit or breaking clause is used. *Test:* the position of the first admitted permutation in the record against the first symmetry clause. *Against:* at M0, no permutation admitted within the budget. An orbit clause before its permutation is excluded by the criterion and is checked by a test, not by the runs.
- **H-M.** From M0 to M2 the cost of recognition grows while the work after it does not, so the yield falls with the masking depth, and correctness is kept at every level. *Test:* the medians over renaming seeds 1–5 at each level. *Against:* a cost of recognition at M1 not above that at M0; a median number of conflicts after recognition at M1 more than twice that at M0; or any wrong verdict.
- **V5.** On PHP(n, n) the forged permutation can produce a false UNSAT, and replay under the true criterion refuses it and names its event. If no false UNSAT occurs at any n, that is reported, with the share of runs in which the forged clauses pruned at all.

**Work and yield.** W is the number of judged invocations of V1 to the verdict. W(x | g, w) is that of V4. W_ρ is the invocations of `symmetry`, plus the refinement steps that its ontology reports with each candidate; these are recorded and checked for consistency at replay. The yield is (W − W(x | g, w) − W_ρ) / W (Definition 4.7 of the paper). Times are reported beside the counts, never instead of them.

## 6. Measures

- conflicts, learned clauses, orbit clauses and breaking clauses;
- events and judged invocations;
- the length of the refutation;
- the time to the verdict;
- the position of the first admitted permutation;
- the cost of recognition and the yield at each level of the ladder;
- the replay result.

The analysis is done by `scripts/zero.py`, written and committed with this file before any run. It produces the table and the figure planned for the paper: conflicts against n on a logarithmic scale, with and without symmetry, from the OEE runs and the native runs.

## 7. Runs and budgets

| Set | Variants | Sizes | Seeds | Runs |
|---|---|---|---|---|
| the main table | V1–V4 | PHP(n+1, n), n = 3 to 8 | none (deterministic) | 4 × 6 = 24 |
| the negative control | V5 | PHP(n, n), n = 3 to 8 | none | 6 |
| models kept | V2–V4 | PHP(n, n), n = 3 to 8 | none | 3 × 6 = 18 |
| the masking ladder | V2–V4 at M1 and M2 | PHP(n+1, n), n = 3 to 8 | renaming seeds 1–5 | 3 × 2 × 6 × 5 = 180 |
| native curves | V1–V4 | PHP(n+1, n), n = 3 to 10 | none | 4 × 8 = 32 |

The OEE runs of `ksat` take 26–51 times as long as its native runs of the same relations. The budget is 50,000 conflicts or two hours per run, fixed after a pilot at n = 5 (open question Q11). A run that exceeds it is reported as not finished, never dropped. The native runs extend the curves of Figure 3 to n = 10. Wherever both exist, they must agree with the OEE runs on frames, learned clauses and verdict.

## 8. Acceptance tests

`tests/test_ksat_sym.py`:

- every admitted permutation maps the clause set onto itself; a permutation that does not is refused;
- every orbit clause is implied by F (checked by resolution on small cases);
- the extended checker accepts the refutations of V3 and V4 on PHP(4, 3) and PHP(5, 4), and the breaking clauses keep a model of every satisfiable formula of the test;
- the forged permutation of V5 is refused on replay, and the refusal names its event;
- every record replays in full;
- the copies of the library in `lib.py` equal `library/general.py`.

## Amendment 1 (4 December 2026, after a review of the paper, before any run)

No system of this example has been written or run; the commit log shows it. A review of the paper found that two statements of §2 are true of one clause at a time but not of several together, and that the comparisons of the masking ladder mix formulas. The changes below were decided on that reading alone, with no result of this example.

1. *Orbit clauses need the premises of their source.* §2 says that σ(C) is implied by F because F is invariant under σ and F implies C. That holds only for a clause derived from F alone. In V4 a clause may be learned with the help of breaking clauses B; it is implied by F ∧ B, and σ(C) need not be. On F = (x ∨ y) ∧ (¬x ∨ ¬y), the exchange σ of x and y maps F onto itself, and the breaking clause x keeps the model x = 1, y = 0. From F and x the solver learns ¬y, whose image ¬x gives, with x, the empty clause: a false UNSAT on a satisfiable formula. Therefore `learn` records with each learned clause the breaking clauses among its premises (none when it is derived from F, earlier learned clauses of that kind and orbit clauses). The criterion of `orbit` admits σ(C) only if C uses no breaking clause, or if σ maps the breaking clauses it uses onto themselves. The premises are in the record, so replay checks the condition again.
2. *One order for all breaking clauses.* §2 says that every assignment a breaking clause excludes has an image under an admitted permutation that it does not exclude. That holds for one clause; two clauses justified relative to different orders can together exclude a whole orbit. Therefore every breaking clause is a lex-leader clause relative to one order of the variables, which `breaking` admits as an event before its first clause and every breaking clause names: the order of the variable indices of the formula as given, renamed ones at M1 and M2. The order is not changed within a run. The least model in that order is then excluded by no breaking clause (Proposition 4.4 of the paper; Bogaerts et al. 2023).
3. *At least one model.* On PHP(n, n) the clauses built upon a symmetry keep at least one model, not all of them; §1 and the runs "models kept" are read in that sense. The acceptance test of §8 already says "keep a model".
4. *A second negative control, V6.* V4 with orbit clauses admitted without the condition of point 1, on PHP(n, n), n = 3 to 8: 6 runs. Its verdict can become a false UNSAT, and replay under the true criterion refuses the first orbit clause whose source uses a breaking clause and names its event. It is judged as V5 is.
5. *Every yield on one formula.* The decisions of `decide` can depend on the names of the variables, so renaming can change the work of V1 as well. V1 therefore also runs at M1 and M2, on the same renamed formulas (2 levels × 6 sizes × 5 seeds = 60 runs), and every yield compares runs on one formula. M2 adds clauses and so changes the formula: it is a separate experiment, compared with V1 on its own formula. H-M is judged on M0 and M1; M2 is reported apart.
6. *Stops by cause.* A run that stops is recorded with its cause, more than 50,000 conflicts or more than two hours, and the table marks the cause.
7. *Three quantities apart.* The cost of finding the witness (W_ρ), the length of the refutation and the work of the solver are reported in separate columns. Proposition 4.8(b) gives the length of one construction. Part (c) bounds the work to check a supplied permutation. Section 4.6 also counts finding the permutations and constructing and verifying the refutation on indexed inputs. Solver work is measured separately (§6.1.2).
8. *Proposition 4.8(b) is checked here.* `php_res_sym.py` writes a refutation of PHP(n+1, n) in resolution with the global rule of symmetry and checks it step by step for n ≤ 10: n(n+1)(n+2)/3 resolution steps and n(n+1)/2 symmetry steps, each a transposition of two pigeons. It replaces the attribution of short proofs in the opening paragraph: the rule is Krishnamurthy's (1985), the refutation for this clause set is that of Proposition 4.8(b), and Urquhart (1999) studies the global and local forms of the rule.
9. *Acceptance tests added* to `tests/test_ksat_sym.py`: on the formula of point 1, the orbit clause of ¬y is refused, and with the condition removed the verdict is a false UNSAT; a breaking clause that names an order other than the admitted one is refused; V6 is refused on replay and the refusal names its event. `tests/test_php_res_sym.py` runs the checker of point 8 and the formula of point 1 now.

The hypotheses H6–H8 and the budget are unchanged. With V6 and the runs of V1 at M1 and M2, §7 has 66 runs more.

## 9. Files

```
php43/ … php98/                  PHP(n+1, n) systems, n = 3 to 8, as ksat/php43
php33/ … php88/                  PHP(n, n) systems, n = 3 to 8
masked/                          the M1 and M2 systems, written by scripts/ksat_system.py from a renaming seed
php_res_sym.py                   the refutation of Proposition 4.8(b), checked step by step (Amendment 1)
lib.py                           the helpers of ksat, the checks of symmetry, orbit and breaking, and, between markers, the copies of G1, G12, G14
```

## References

- Bogaerts, B.; Gocht, S.; McCreesh, C.; Nordström, J. Certified dominance and symmetry breaking for combinatorial optimisation. *Journal of Artificial Intelligence Research* 2023, 77, 1539–1589.
- Crawford, J.M.; Ginsberg, M.L.; Luks, E.M.; Roy, A. Symmetry-breaking predicates for search problems. *KR'96*, 148–159.
- Darga, P.T.; Liffiton, M.H.; Sakallah, K.A.; Markov, I.L. Exploiting structure in symmetry detection for CNF. *DAC 2004*, 530–534.
- Devriendt, J.; Bogaerts, B.; Bruynooghe, M. Symmetric explanation learning: effective dynamic symmetry handling for SAT. *SAT 2017*, 83–100.
- Haken, A. The intractability of resolution. *Theoretical Computer Science* 1985, 39, 297–308.
- Junttila, T.; Kaski, P. Engineering an efficient canonical labeling tool for large and sparse graphs. *ALENEX 2007*.
- Krishnamurthy, B. Short proofs for tricky formulas. *Acta Informatica* 1985, 22, 253–275.
- Urquhart, A. The symmetry rule in propositional logic. *Discrete Applied Mathematics* 1999, 96–97, 177–193.
