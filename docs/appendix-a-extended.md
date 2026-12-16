Extended version of Appendix A of the companion paper (15 December 2026), with the service costs and additional tests that the paper leaves out. Section and table numbers (A.1, A.2, Tables 12–14) are those of the paper; some headings are worded differently. Citations are author-year as in the paper.

# Appendix A. Exploratory Studies of External Proposals

These cases follow a proposed repair, rule, assignment or tour from an external service to its admission check. The boundary event establishes which response is available under the service criterion. A domain judgment can then establish, for example, that a proposed tour is feasible and shorter. Each comparison applies to the controls and resource budgets reported for that case.

## A.1 A Language Model as a Proposer

In llm-organize, the model can propose an initial ordering of cities and, at a stall, a set of at most ten cities to remove. ZTES reinserts the cities in three orders, descends and accepts only a feasible, shorter tour. A set already tried on that tour is skipped. The history determines when a call is eligible. The admitted response supplies the proposal, which remains available for replay (Radenković, Prokhorov, et al. 2026b). R6 uses the same repair procedure with random proposals, drawing either individual cities or a contiguous stretch of the tour with equal probability.

The 192 runs were exploratory. We added arms in response to earlier results and introduced the random control after the first comparisons. Four instances had 20–40 cities, and a separate series had twenty 30-city instances. Each had an asymmetric cost matrix, windows and precedence constraints consistent with a reference tour. HiGHS supplied optima for analysis only. Table 12 shows the main comparisons. The remaining arms, generator, probes and analysis are in the OEE Heuristic Agents repository (Radenković, Prokhorov, et al. 2026a).

Table 12. A language model as proposer of repairs, against random sets through the same machinery. s6, s13 and n40 are instances of 30, 30 and 40 cities; the series has twenty instances of 30 cities, two seeds each.

| Arm | Proposer | Instances | Runs | Proved optimum reached | Mean gap | Tokens per run |

|---|---|---|---|---|---|---|

| D | gpt-6.2-astra, one set per stall | s6, s13, n40 | 12 | 8 | 0.83% | 33,000 |

| D3 | gpt-6.2-astra, one set, three failures allowed | s6, n40 | 6 | 5 | 0.38% | 40,000 |

| D6n | deepseek-v4-pro without reasoning, one set | s6, s13, n40 | 9 | 3 | 2.37% | 44,000 |

| D6vm | deepseek-v4-pro without reasoning, six sets as a distribution, memo, a principle per diagnosis | s6, s13, n40 | 9 | 8 | 0.26% | 45,000 |

| R6 | random sets (control) | s6, s13, n40 | 9 | 8 | 0.26% | 0 |

| D6vm | as above | series | 40 | 22 | 1.08% | 31,000 |

| R6 | random sets (control) | series | 40 | 27 | 0.52% | 0 |

On the three instances common to D6vm and R6, both arms reached the optimum equally often. On the twenty-instance series, the random control reached it more often on six instances and the model on one (two-sided sign test, p = 0.125). At the same first stall, 0.66–0.70 of the cities in the proposed sets had a different neighbor in the optimal tour, close to 0.68 in the stuck tours. A value of 0.77 in one reasoning probe did not recur. The D6vm arm combined several proposals per call (J. Zhang et al. 2026) with memory of previous proposals and a principle for diagnosis. Table 12 therefore cannot attribute D6vm’s improvement over D6n to any single change.

The gpt-6.2-astra runs cost USD 32.61 in total. For deepseek-v4-pro, one pass of the reasoning probe cost about USD 2.50. A separate probe used 320 calls without reasoning for under one cent. On twenty instances, sets of the six, eight or ten most frequently named cities repaired the tour in 35%, 40% and 50% of cases, compared with 18%, 26% and 40% for random sets of the same sizes. This exploratory comparison has not been replicated.

**Learning from a missed repair**

On CADBE the parent rule’s right swap left the length at 32. A left swap gave CABDE at 27. From this and five other pairs of checked moves, ZTES and all five independent model calls without an ontology hint selected the same revision from the permitted rules. For the city with least time slack, it tries the successor if the incoming arc costs more than the outgoing arc and slack is positive. Otherwise it tries the predecessor. On a new instance both prespecified activation criteria selected the revision. With one swap attempt per held-out tour, total shortening rose from 56 to 59 across 30 tours. One tour accounted for the gain. The full experiment and offline verification instructions are in examples/rule-revision/README.md in the companion repository.

## A.2 Quantum and GPU Services

The quantum processor and GPU solver use the same boundary as the language model. Each record contains the service input, its digest, the output and its provenance. The service specifications and tests, including those for cloud-native and FPGA services, are in the ZTES Minimal repository (Radenković, Prokhorov, et al. 2026b).

### A.2.1 A Quantum Processor at a Located Stall

In quantum-sat-core, WalkSAT (Selman et al. 1994) runs on a 60-variable, 252-clause formula. After two 50-flip segments without improvement, unsatisfied clauses and their neighbors identify a 12-variable core. With the outside assignment fixed, one QAOA layer (Farhi et al. 2014) and a uniform control each supply 256 samples in the same job. A proposal is accepted only if it reduces the number of unsatisfied clauses in the full formula. Enumeration of all 4,096 core assignments gives the exact minimum. If the residual is unsatisfiable, every model must satisfy at least one removed outside literal. Their disjunction can then be admitted as a learned clause with its refutation.

Small cores make exact checking practical and limit circuit depth. Unstructured oracle search permits at most a quadratic speed-up in queries (Bennett et al. 1997). Other quantum algorithms exploit problem structure (Aaronson 2008). Under specified noise models, classical methods can match the objective values of sufficiently deep noisy optimization circuits (Stilck França and García-Patrón 2021). Bounded-depth QAOA has approximation limits for MaxCut on some regular graphs (Bravyi et al. 2020). On tested non-native graph problems, hardware performance declined with size but remained above random sampling (Harrigan et al. 2021). A city-by-position TSP encoding uses (N − 1)² logical binary variables after one city is fixed (Lucas 2014).

The scaling study used four complete 3-CNFs with 10, 12, 14 or 16 variables and one to four satisfying assignments each. One QAOA layer and the uniform control ran in the same job on IBM Heron processors in December 2026 (Table 13).

Table 13. Quantum proposals. For QAOA and uniform sampling, core results count stalls where the best of 256 samples reached the exact local minimum. In the 16-variable-core study, the classical greedy control had 256 objective evaluations per stall. Scaling results give the fraction of the noiseless QAOA advantage over uniform sampling retained on hardware, measured in mean unsatisfied clauses per shot (2,000 shots).

| Experiment | Processors | Two-qubit gates | Result |

|---|---|---|---|

| core, 2 instances, 8 stalls | Kingston, Marrakesh | 79–190 | QAOA at the minimum at 8 of 8 stalls; uniform at 4 of 8 |

| core, simulator, 20 instances, 89 stalls | — | — | QAOA 89 of 89; uniform 16 of 89 |

| core of 16, 15 instances, 60 stalls | Marrakesh, Kingston, Fez | 142–600 | QAOA, one layer, 34 of 60; two layers 26 of 60; uniform 1 of 60; classical greedy descent, 256 evaluations, 46 of 60 |

| scale, 10 variables | Marrakesh, Kingston, Fez (two runs) | 333–340 | 0.56–0.63 |

| scale, 12 variables | as above | 469–490 | 0.35–0.54 |

| scale, 14 variables | as above | 711–748 | 0.15–0.36 |

| scale, 16 variables | as above | 849–914 | 0.19–0.38 |

Both 12-variable-core walks solved their full formula, at segments 8 and 21. Each observed stall yielded a learned clause of 18–29 literals. With one walk per processor, these runs give no estimate of an end-to-end speed gain. In the 60-stall campaign on larger cores, a second QAOA layer doubled the gate count and reached the exact minimum less often than one layer (paired McNemar test, p = 0.048). Classical greedy descent reached the minimum most often (Table 13). Its budget of 256 objective evaluations and the quantum budget of 256 shots measure different work.

On the four scaling formulas, QAOA left fewer clauses unsatisfied per shot than uniform sampling on each processor (one-sided Mann–Whitney, p < 10⁻¹⁰). The retained advantage generally fell as gate counts rose, with substantial variation across processors and repeated jobs. Dynamical decoupling and Pauli twirling did not improve it. The records replay without the processor. The instance generator, records and analyses are in the ZTES Minimal repository.

Period finding illustrates a different use of this boundary. It underlies quantum algorithms for factoring and discrete logarithms (Shor 1997). Regev analyzes a different circuit construction (Regev 2025). Gidney estimates the physical resources for RSA-2048 under specified hardware and error-correction assumptions (Gidney 2025). A returned factor or logarithm has a short classical check, by multiplication or exponentiation. This is a possible application beyond the SAT experiments.

### A.2.2 A GPU Routing Solver Beyond Its Size Limit

The GPU adapter supplies tours returned by NVIDIA cuOpt (NVIDIA 2026) as boundary inputs. For time-window routing the criterion checks windows and precedence. For TSPLIB it checks the permutation and recomputes length with the specified metric. Replay rechecks the judgments on the saved tours without a GPU. Table 14 reports the December 2026 runs.

On the time-window benchmarks of Dumas et al. (1995) and Gendreau et al. (1998), compiled by López-Ibáñez and Blum (2010), repeated starts with different city numberings reached more best-known tours. The comparison combines renumbering with unequal resources. Six parallel five-second calls allow 30 aggregate GPU-seconds against ten for a single call. On TSPLIB (Reinelt 1991), the best of four T4 numberings stayed within 1% of the optimum on the tested instances through u1817. On the larger T4 inputs in Table 14, the solver returned no shorter tour. The size at which this occurred varied by GPU. The runs did not establish its cause.

For usa13509, recursive bisection gave eight parts small enough for the T4. A tour through their centroids set the order, and nearby endpoints joined the eight open paths. Two further rounds optimized stretches across and along the seams, holding their endpoints fixed. The criterion rejected 13 of 32 proposed replacements because they were longer. Each accepted replacement established a shorter joined tour at the point of admission. Across 48 calls, the final length was 20,428,412 against an optimum of 19,982,859 (2.23% above optimum).

Table 14. GPU routing results. Entries report counts reaching the best-known value, gaps to the optimum or whether the initial tour improved. Each returned tour was checked. The limit n/10 s allows one tenth of a second per city.

| Experiment | Instances | Call | Result |

|---|---|---|---|

| TSPTW, 100 customers | Dumas, Gendreau, 40 | 20 s each | 37 of 40 at the best known |

| TSPTW, 150 and 200 customers | Dumas, 25 | 30 s each | 23 of 25 at the best known |

| Renumbered calls | 25 hard instances | one call of 10 s; six of 5 s in parallel | 17; 22 of 25 at the best known |

| TSPLIB, T4 | kroA200 to u1817 | n/10 s, best of four numberings | 0.00–0.98% |

| TSPLIB, T4 | pcb3038 to rl5915 | n/40 and n/10 s | unimproved, 37–74 times the optimum |

| Size limit | first k cities of pcb3038; pcb3038, rl5915 | 60 s on a T4; n/40 s on an L4 and an A100 | T4 improved the initial tour at 2,200 cities and returned it unchanged at 2,400. At 3,038 cities the gaps were 5.9% (L4) and 4.0% (A100). Both returned unchanged tours at 5,915. |

| usa13509, eight parts | 13,509 cities | open paths, 170 s, best of two | 2.81% |

| usa13509, two rounds of windows | as above | 200 s, best of two, kept only if shorter | 2.40%; 2.23% |

The usa13509 record identifies which local proposals shortened the assembled tour. Determining the cost of checking at this scale requires timing proposal generation, transfers and admission under matched resource budgets. Adaptive splitting (Section 7.2) and comparison with dedicated TSP solvers remain open.
