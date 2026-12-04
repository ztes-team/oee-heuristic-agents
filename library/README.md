# The library of general units: design (step 0)

*Companion paper: Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus (v10, §§2.8–2.9). Used by [`tsp-repr`](../examples/tsp-repr/DESIGN.md), [`tsp-zero`](../examples/tsp-zero/DESIGN.md), [`ksat-sym`](../examples/ksat-sym/DESIGN.md) and [`llm-propose`](../examples/llm-propose/DESIGN.md). Status: preregistered design, written before any code or run.*

**What this library is.** The executable form of §2.8 of the paper. The taxonomy does not give recipes. It gives the patterns and anti-patterns that NP-hard problems have in common, the general units. A run recognizes a general unit in its concrete model and builds the particular units of the instance upon it. The library therefore holds only general units. Each comes with two things: how it is recognized in a model (the witness and its check), and what may be built upon it. It holds no instance data and no unit of any one instance.

**What it is not.** The library is not a solver, and no unit in it decides on its own what to try next. The examples decide what to propose (ω). The library supplies the checks that their criteria use (τ) and the definitions that their indicators compute.

## 1. Recognition and warrant

A recognition is an admitted event: an abstraction proposes that a general unit holds in this model, with a witness, and its criterion admits the proposal only if the witness checks. The warrant of the recognition decides what may be built upon it (Proposition 1 of the paper):

| Warrant | What decides it | What may be built upon it |
|---|---|---|
| certified | a check that replay repeats (arithmetic on integers, a permutation that maps the clause set onto itself, a resolution chain) | exclusions: the unit may prune |
| empirical | support in the record (frequency, lift, a residual below a threshold) | orderings and weights only; never an exclusion |
| conventional | a threshold fixed by a person in `system.json` | a change of control (when to change abstraction), never an exclusion |

A search whose exclusions are all certified keeps an optimum (Proposition 2). Contextual exclusions, which depend on the incumbent, are judged again whenever a better incumbent is admitted.

## 2. The units

| ID | General unit | Kind | Recognized by (witness, check) | Warrant | Built upon it | Used by |
|---|---|---|---|---|---|---|
| G1 | Symmetry of the instance | pattern | a permutation of the variables (or cities); the criterion checks that it maps the clause set (or matrix) onto itself | certified | orbit clauses (analogy); breaking clauses | N3, N4 |
| G2 | Symmetry of the problem (rotation and reflection of a tour) | pattern | none needed: a canonical form, predefined | certified | start at city 0; one direction where the matrix is symmetric | N1, N2 |
| G3 | Arc infeasible by windows | anti-pattern | earliest service at i + d(i, j) > latest time at j, in integer arithmetic | certified | excluded arcs | N2, N4 |
| G4 | Precedence | anti-pattern | q before an unvisited p, for a pair [p, q] | certified | excluded extensions | N2, N4 |
| G5 | Prefix that cannot be repaired | anti-pattern | a late arrival at the last city of a prefix (false in the prefix order) | certified | excluded prefixes | N2 |
| G6 | State reached twice | anti-pattern | the same key (visited set, last city, arrival time) with a prefix no shorter and no earlier | certified, pattern level | dominated prefixes (structural memoization) | N1, N2 |
| G7 | Prefix that cannot beat the incumbent | anti-pattern | length + a valid bound on the completion ≥ incumbent | certified, contextual | excluded prefixes, judged again after each new incumbent | N1, N2 |
| G8 | Relaxation with multipliers | pattern | a recorded bound with its multipliers, in exact integer arithmetic | certified | lower stream L; goal (U − L)·1000 ≤ L; arc elimination when the bound with the arc forced in exceeds U | N1, N2 (optional) |
| G9 | Improvable pair of edges | anti-pattern | both reconnections shorter: d(a,b) + d(c,d) < d(a,c) + d(b,d) and d(a,d) + d(b,c) < d(a,c) + d(b,d), in the instance's own distances | certified per pair | excluded edge pairs | N1 |
| G10 | Distances from points in the plane | pattern | classical multidimensional scaling, recorded as integer coordinates with their residual | empirical | candidate crossing pairs and hull order, each checked by G9 before it may prune | N1 |
| G11 | Order of the convex hull | pattern | the hull of the coordinates | certified in the exact plane; empirical under rounded distances | an ordering of constructions only | N1 |
| G12 | A failure that repeats | anti-pattern | diagnoses combined by derivation (certified) or by anti-unification (empirical) | either | mined units, ranked by compression | N2, N3 |
| G13 | Arcs shared by good tours (big valley) | pattern | support in the best recorded tours | empirical | weights of the constructors, never exclusions | N1, N2 |
| G14 | Conflict → learned clause | anti-pattern | a resolution chain from clauses in the record | certified | clause abstractions brought in under R1 | N3 (from `ksat`) |
| G15 | Saturation (a KPI, not a property of the instance) | control signal | new admitted units per invocation against the growth of Pending | conventional threshold | a change of abstraction by the agent | N2 |

The table is the same as in the plan of experiments. Adding a unit requires a row here, a test in `tests/test_general.py` and a note in `CHANGELOG.md`. A unit that only one example needs belongs in that example's `lib.py`, not here (open question Q9: the scope is G1–G15).

## 3. The helpers

Each unit is a small set of pure functions in `library/general.py`. Every helper obeys the rules of the ZTES language (no while, no lambda, no nested def, only the safe built-ins), which `tests/test_general.py` checks.

| Unit | Helpers | What the helper returns |
|---|---|---|
| G1 | `maps_onto_itself(clauses, perm)`, `swap_perm(nvars, pairs)`, `image_of_clause(perm, clause)` | whether the permuted clause set equals the clause set; the permutation that swaps the given pairs of variables; the orbit clause σ(C) |
| G2 | `canonical(walk, symmetric)` | the rotation that starts at city 0 and, for a symmetric matrix, the smaller of the two directions |
| G3 | `arc_infeasible(A, B, D, i, j)` | A[i] + D[i][j] > B[j], with A the opening of the windows |
| G4 | `violates_precedence(pairs, visited, q)`, `precedence_closure(pairs, N)`, `arc_against_precedence(must, i, j)` | some pair [p, q] with p not yet visited; the transitive closure of the pairs; whether arc (i, j) puts i before a city that must precede it |
| G5 | `service_times(A, D, prefix)`, `late_prefix(A, B, D, prefix)` | the start of service at each city of a prefix; whether its last city is late |
| G6 | `state_key(prefix)`, `dominates(x, y)` | the key (visited set as a bit mask, last city); x = [mask, last, length, time] no longer and no later than y on the same key |
| G7 | `completion_bound(D, prefix, N)`, `cannot_beat(length, bound, incumbent)` | a valid lower bound on the completion of a prefix; length + bound ≥ incumbent |
| G8 | `goal_reached(U, L)` | (U − L)·1000 ≤ L; the relaxation itself stays in the example that uses it (`vns-hk`) |
| G9 | `improvable_pair(D, a, b, c, d)`, `segments_cross(P, a, c, b, d)` | both strict inequalities of the unit; whether two segments cross, used only to propose candidates |
| G10 | `rounded_distance(P, i, j, scale)`, `residual(D, P, scale)`, `residual_within(D, P, scale, units)` | the TSPLIB rounding in integers; [sum of absolute differences, number of pairs]; whether the mean is at most `units` |
| G11 | `hull_order(P)` | the vertices of the convex hull counterclockwise (Andrew's monotone chain, integer orientation tests) |
| G12 | `resolve(c1, c2, v)`, `anti_unify(diagnoses)` | the resolvent, or None; the least general generalization of a set of diagnoses (Plotkin 1970) |
| G13 | `support(i, j, tours)`, `lift(i, j, good, every)` | the number of tours using arc (i, j); its lift as a rational [num, den] |
| G14 | reused from `examples/ksat/lib.py` | the check of a resolution chain |
| G15 | `saturated(new_units, invocations, pending_growth, num, den)` | fewer than num/den new units per invocation over a window while Pending grows |

**Rules for the helpers.**

- No helper contains an unbounded loop: every loop runs over a fixed finite set (the cities, the clauses, the pairs of edges, the members of a group). This is the rule of every `lib.py` in this repository.
- Every quantity a criterion compares is an integer or a recorded rational. Floating point may appear only where an ontology proposes, and its result enters the record rounded (the coordinates of G10, the multipliers of G8).
- A helper never reads the record. The abstraction reads the record through its bindings and passes values to the helper, so the helper can be tested alone.

## 4. One source, many copies

ZTES gives each specification only the helpers in the `lib.py` next to its `system.json`. The library is therefore kept once, in `library/general.py`. `scripts/sync_general.py` copies the helpers that each example uses into its `lib.py`, between two marker lines (`# --- general units: begin` and `# --- general units: end`), and writes the list of units copied into a header comment. `tests/test_general.py` checks two things: each unit against definitions written in the test, on small cases worked by hand, and that every copy equals the source.

## 5. Files

```
library/general.py            the helpers of G1–G15, once
library/README.md             this file
scripts/sync_general.py       copies the helpers each example uses into its lib.py, between marker lines
tests/test_general.py         each unit against hand-worked cases; every copy equals the source
```

## References

- Crawford, J.M.; Ginsberg, M.L.; Luks, E.M.; Roy, A. Symmetry-breaking predicates for search problems. *KR'96*, 148–159.
- Dumas, Y.; Desrosiers, J.; Gelinas, E.; Solomon, M.M. An optimal algorithm for the traveling salesman problem with time windows. *Operations Research* 1995, 43, 367–371.
- Flood, M.M. The traveling-salesman problem. *Operations Research* 1956, 4, 61–75.
- Held, M.; Karp, R.M. A dynamic programming approach to sequencing problems. *Journal of SIAM* 1962, 10, 196–210.
- Plotkin, G.D. A note on inductive generalization. *Machine Intelligence 5*, 1970, 153–163.
- Torgerson, W.S. Multidimensional scaling: I. Theory and method. *Psychometrika* 1952, 17, 401–419.
