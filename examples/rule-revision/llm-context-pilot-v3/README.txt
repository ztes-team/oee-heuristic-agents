Matched reinsertion budget, four-city-study.txt B.2 / Table 16

This supplement contains both original sampling phases and the deterministic budget re-analysis. No new model calls were used. llm-context-pilot-v1 and llm-context-pilot-v2 contain the original model answers. llm-ontology-context-example.json is the unchanged four-city instance, development starts and DBAC probe. In llm-context-pilot-v3, protocol.txt describes the comparison fixed after the full-neighbourhood scores in Table 15 were known. The rules themselves were generated under the original scoring contract. All four groups were rescored as returned, preserving repeated answers, without a new activation/selection step. The parent has only four distinct candidates per start and is evaluated separately at B=1..4.

One trial costs one unit whether its tour is feasible or not. If the start is drawn, it also costs a unit; the incumbent is already available as a fallback. Per rule and start the operational replay examines twelve distinct compatible orders, always using the same fixed hash priority. The separate exact calculation averages over uniformly ordered candidate permutations (all equally likely subsets of the required size in each compatible pool). This counts all tried subsets analytically; the many subsets are not additional model proposals.

Expected B=12 outcomes, per arm:
  History supplied       Dev gain     Probe length    Probability of probe length 7
  No feedback              13.17          11.60                    50%
  Aggregate score          12.64          11.60                    50%
  Three linked trials      13.37          16.16                    30%
  Full history             13.37          16.16                    30%
Each mean includes five archived proposals. Lower probe length is better; the development gain is the length reduction per start averaged over three starts. Linked minus no-feedback is +4.561229 for probe length, -20 percentage points for reaching 7 and +0.20 for development gain. These directions hold for every B from 1 through 12 on this case. The linked view also receives the parent score; the score-only comparison has the same probe-length baseline here. The no-feedback arm was collected as a follow-up to the other arms. In the fixed hash-order replay the two focal arms reached probe lengths 7/23 in counts 5/0 and 3/2 respectively.

Run from the directory containing the three subdirectories, with Python 3.9 or later:
  python llm-context-pilot-v3/budget.py

This reproduces results.json and summary.csv locally from the archived input and answer bytes. results.json includes per-proposal exact subset counts and expected values at each budget, and the 80 concrete traces of twelve reinsertion checks each. summary.csv lists arm means as exact rational numbers. Original cost, feasibility and tie rules are unchanged. All computations here run locally outside the ZTES kernel.
