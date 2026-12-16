# Parameters of the prespecified experiments

Every setting of `tsp-anomaly`, `tsp-coop` and the small `ksat-sym` study, with where it is fixed in the
code and how it was chosen. No parameter of these experiments was tuned on their main runs. The values
come from three sources: constants of the earlier `tsp-zero` prototype, fixed before its own main runs
("tsp-zero"); a pilot of the design, before the freeze ("pilot"); or a choice of the design, made before
any run ("design"). Changes after a pilot are dated amendments in each `DESIGN.md`.

The [bounded ZTES comparison](../examples/tsp-replay/README.md) followed the analyses.
Its 20,000 operations per short run were chosen then from `tests/test_tsp_engine.py`.
The amended design fixes the 54 configurations and leaves the small budget unspecified.

## tsp-anomaly (`protocol/tsp_engine.py`, `examples/tsp-anomaly/run_main.py`)

| Parameter | Value | Meaning | Source |
|---|---|---|---|
| `B` | 10^8 operations | budget of every run; an operation is a candidate judgment, a draw in Z0 or a move judged by GVNS | pilot (Amendment 1) |
| `GOOD` | 10 | best recorded tours kept for G13 | tsp-zero |
| `BETA` | 4 | G13 multiplies an arc's weight by (GOOD + BETA · s) / GOOD, s = tours of the archive containing it | tsp-zero |
| `GAMMA` | 4 | G12 divides an arc's weight by (u + GAMMA · f) / u, u = uses, f = failed uses | tsp-zero |
| `SUPPORT_G13` | 2 | Z4a, Z4: G13 acts only on arcs in at least two archived tours | tsp-zero |
| `USES_G12`, `RATE_G12` | 20, 1/2 | Z4a, Z4: G12 acts only after 20 uses and a failure rate of at least 1/2 | tsp-zero |
| `SATURATION` | 50,000 | Z4b, Z4: cities chosen without a new incumbent before the change of abstraction (G15) | tsp-zero |
| `LONG` | 4/5 | Z5: an arc is "long" above the 80th percentile of its row; the uncertified unit excludes long arcs | design |
| `SNAPSHOT` | 10^5 operations | interval between snapshots of the library | design |
| `BLOCK` | 1,000 decisions | block of the sampling of window selectivity (C6) | design |
| GVNS `K_MAX`, `MAX_LEVEL`, `SHAKE_TRIES` | 30, 8, 1,000 | the reference VNS of Mladenović et al. (2013): largest shake in the optimization phase, largest shake level of the feasibility phase before a restart, attempts to find a feasible relocation per shake step; deviations listed in `protocol/gvns.py` | literature (k_max), design |
| Instances | 5 window seeds × (9 half-widths + none) | `family2.py`; windows around a drawn reference tour of ftv38, 10 precedence pairs per seed | design |
| Seeds | Q1: 10 draw seeds; Q2: 6 | draw seeds per instance and arm | design |

## tsp-coop (`protocol/tsp_coop_engine.py`)

| Parameter | Value | Meaning | Source |
|---|---|---|---|
| `K` | 3 | constructors taking serial turns | design |
| `CHECKS` | 2 | city checks before each draw | design |
| `EVERY` | 5 | PR gives both checks to the circular rule at every fifth decision | design |
| Openings | 50,000 per run | budget in decision openings, failed attempts included | design |
| Start tour | 3,786 | verified initial incumbent | Amendment 1, after the first pilot (start 4,825) |
| Gate | median ≥ 5 joint changes per run over six runs | condition for testing HC1 | Amendment 1 |
| Seeds | pilots 901–906, main 1–38 | | design |

The [first-improvement comparison](../examples/tsp-coop/README.md) uses the opening
number, with the budget of 50,000 assigned to a run without an improvement. The planned
operation count is a different measure.

## ksat-sym, small study (`examples/ksat-sym/small/PROTOCOL.md`)

| Parameter | Value | Meaning | Source |
|---|---|---|---|
| Limits | 50,000 conflicts or two hours | per run | design |
| Recognizer | 100,000 nodes, 12 nonidentity permutations | bound of the search for permutations (R) | design |
| Inputs | PHP(4,3), PHP(5,4), relabeling seeds 1 and 2 | four anonymous formulas, hashed in `FREEZE.json` | design |

## Settings explored before the final runs

Every setting tried before a main run, the runs spent on it and what it fixed. No setting was
searched over a grid, and none was changed after the main runs began, except where the row says so.
The [ledger of runs](all-runs.md) gives the outcomes.

| Study | What was tried | Runs | What it fixed |
|---|---|---|---|
| tsp-zero | A0 and A1 at 10⁶ evaluations, draw seeds 1–3 | 6 | native execution, the first feasible tour and the gap at the budget as targets, the budget of 10⁶ evaluations (Amendment 1) |
| tsp-anomaly | every arm and GVNS at 10⁸ operations, window seed 100, half-widths 250 and 750, draw seeds 901–903; one run of Z1 under three interpreters; a multi-commodity flow formulation for the exact method (600 s) | 60, and the GVNS pilot runs | B = 10⁸ (read at 10⁷, 3·10⁷ and 5·10⁷ as anytime values), the decision rule of H2–H3b, the exact method HiGHS with the formulation of tsp-zero (Amendment 1); the constants marked "tsp-zero" above come from that study, unchanged |
| tsp-coop | RR and PR from a tour of 4,825, seeds 901–903; then from 3,786, seeds 904–906 | 6 + 6 | the start tour 3,786 and the gate of HC1 (Amendment 1); the gate then failed, so HC1 is descriptive |
| ksat-sym, small study | — (limits and recognizer bound set by the design and frozen before the target runs) | 0 | — |
| tsp-replay | the engine tests' budget of 20,000 operations, after the analysis | 0 | the small budget the design had left open |

## Randomness

For the native TSP protocol, `protocol/rng.py` takes the first eight bytes of SHA-256 over
`[seed, stream, agent, decision, index]` (rule C2). Integer arithmetic turns the draw into a choice.
A replay regenerates the draw from this key. The four examples in
[`fresh_mask_witnesses.jsonl`](../examples/tsp-coop/fresh_mask_witnesses.jsonl) also store it as
`u64`. The per-run summaries omit the individual draws. Reconstructing a choice also requires
the eligible candidates in order and their weights.

## Exploratory studies

The studies of external services (language models, GPU solvers, quantum processors) and of rule
revision were exploratory: arms were added after earlier results, as the companion paper states
(Appendix A). Their settings are in each study's `DESIGN.md` or protocol; they were not tuned
systematically.
