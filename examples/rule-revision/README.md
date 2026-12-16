# Learning a routing rule from checked moves

This is the executable supplement to the repair-rule example in Section 6.6 and Appendix A.1 of *Observable, Governable, Cooperative*. A proposer can suggest a rule for the next move. A checker measures its effects and a separate criterion decides whether to replace the current rule. The examples retain the original proposals, the evidence available at each decision and the outcomes of the attempted moves.

## What changed on one tour?

On the five-city tour `CADBE`, city B had no time left before its deadline. The current rule, P1, chose the right neighbor because the incoming arc cost more than the outgoing arc. The attempted swap left the tour at length 32. Swapping with the left neighbor gave `CABDE` at length 27.

After seeing this and five other pairs of checked moves, the deterministic ZTES learner and all five independent language-model calls without a hint selected the same rule, P2. It tries a right swap only if the incoming arc costs more **and the remaining time slack is positive**. Otherwise it tries a left swap. The language supplied to both proposers could express 83 rules. The six observations gave P2 the unique highest development score. An attempted swap is kept only if the tour respects every deadline and is strictly shorter. [Six observations](five-city-revision/packet.json) · [Native synthesis trace](five-city-revision/native.jsonl) · [Outcomes by tour](five-city-revision/TURE.txt)

## Results and scope

| Stage | Evidence and result |
|---|---|
| Four-city context study | Fifteen fresh model calls compared three views of the same history. A further five calls saw the parent and the tour without a score or history. The subsequent budget, certificate and memoization studies reused the recorded rules. [Four-city study and tables](four-city-study.txt) |
| First five-city instance, initial rule | Ten fresh calls, five with and five without an unordered feature-pair hint, all returned P1. The hint did not change the selected rule in these calls. [Prompts](five-city-llm-run/prompts) · [Scores](five-city-llm-run/scores.json) |
| Same instance, revised rule | One native ZTES synthesis and five new calls without a hint returned P2. On six development starts the total shortening was 51 for P2 and 46 for P1. On ten validation starts both shortened by 51, so the original strict criterion retained P1. [Individual proposals](five-city-revision/runs) · [Evaluation](five-city-revision/results.json) |
| Retrospective change of activation criterion | A tie on validation shortening was resolved in favor of fewer attempts that missed a deadline. This would have activated P2 and increased total shortening from 56 to 61 on the 30 previously scored test starts. [Counterfactual decision](five-city-revision-tiebreak/gate-results.json) |
| Prospective transfer to a new instance | Both activation criteria were fixed before drawing the instance. P2 already won on validation shortening, 12 to 11. Both criteria activated it and achieved the same total shortening of 59 across 30 test tours. P1 alone achieved 56. The three-unit difference came from one tour, `BCEAD → BCAED`. [Protocol](five-city-prospective/PROTOKOL.txt) · [Decision before test](five-city-prospective/decision.json) · [Test outcomes](five-city-prospective/test.json) |

The five-city tests allow one attempted swap per rule and starting tour. Positive shortening is the decrease from that starting tour after feasibility checks. The prospective comparison used six development, ten validation and thirty disjoint test starts. Instance eligibility included enough starts where the rules could choose different directions, decided before evaluating either move. The two rules and both criteria were transferred as specified. Repeated calls on one instance measure agreement on the same evidence.

## Verify the saved evidence

From the repository root, with Python 3.12 or later:

```sh
python -B examples/rule-revision/verify.py
```

The verifier works offline using the Python standard library. It checks the public call records, scores the archived answers and checks the activation and transfer results. It writes its temporary outputs outside the checkout. Each study directory also retains its own scripts and detailed records.

For event-by-event verification of the second native ZTES synthesis, pass a new output directory:

```sh
python -B examples/rule-revision/five-city-revision/native.py --output-dir replayed-synthesis
```

The bundled kernel snapshot ([ztes-replay-lab](ztes-replay-lab/README.md)) and its MIT license accompany the native records. The archived language-model answers are replay inputs. They can be checked without a model account or fresh inference. Public transport records use a unique label per call in place of the private session identifier. Local host paths and diagnostic stderr are omitted from the published evidence. The domain prompts, response text, rule bodies, feasibility checks and scientific results retain their original bytes.
