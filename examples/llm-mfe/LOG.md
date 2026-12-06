# Experiment log: language models inside ZTES (December 2026)

Chronological. Costs are the user's dashboard figures where given; token counts come from the records
and serve only for comparison. Instances: TSP with time windows and precedence, optima proved by
HiGHS. Raw records: `C:\oee\llm-runs\<round>` on the laptop, to be archived with the release.

| # | Round | Arms and instances | Result | Cost |
|---|---|---|---|---|
| 1 | `final`, `assist-pilot` (5–6 Dec) | llm-tour (8 cities), llm-assist (20–40 cities), free models via Groq and OpenRouter, then gpt-5.5 | the adapter works end to end; reasoning models need budgets and effort settings; prompt caching needs the developer role and a cache key at OpenAI | small |
| 2 | `organize-1` to `organize-3` | llm-organize, gpt-6.2-astra: F (one deep look), D (diagnosis at each stall), FD, Fm, D3, FD3 on n20-s1, n30-s6, n30-s13, n40-s2 | D 11/15 to the optimum, F 6/15, FD 10/15; D3 on s6 2/3, on n40 3/3; a frame leads into a basin on hard instances; 80 % of input from the cache; output is the cost | OpenAI 32.61 USD in all (1.85 M tokens) |
| 3 | `deepseek-1` | DeepSeek v4-pro with reasoning, 16k tokens | reasoning used up the budget, no answers | 0.68 USD |
| 4 | `deepseek-2` | D6n: no reasoning, STALL 6, 30 calls | s13 2/3, s6 0/3, n40 1/3; 67 % of the sets repeated | 0.30 USD |
| 5 | `deepseek-3` | D6v (6 sets per answer as a distribution, memo), D6vm (and rotating principles) | D6v 6/9, D6vm 8/9; repeated sets down to 10–12 % | about 0.20 USD |
| 6 | cloud, `/tmp/r6` | R6: the same machinery with random sets | s6 2/3, s13 3/3, n40 3/3: as good as the models, no tokens | 0 |
| 7 | `series-1` | 20 new instances of 30 cities (seeds 101–153), R6 and D6vm, 2 repetitions | R6 27/40 (gap 0.52 %), D6vm 22/40 (1.08 %); median sets to the optimum 24 and 18 | about 0.2 USD |
| 8 | probe "where" (cloud and, by mistake, again on the laptop) | same first stall of each of the 20 instances, 3 sets per answer: random, DeepSeek without and with reasoning, astra | precision equals the base (0.68) for every arm; the 0.77 of DeepSeek with reasoning did not repeat; improvement 28 % random, 32–34 % without reasoning, 38–45 % astra, 42–48 % with reasoning (larger sets) | DeepSeek about 5 USD (two passes with reasoning), astra small |
| 9 | consensus probe (cloud) | 16 parallel calls without reasoning per stall, each from another principle | votes do not predict out-of-place cities; consensus sets of 6/8/10 improve on 35/40/50 % of instances against 18/26/40 % for random sets of the same size | under 1 cent |

## Decisions

- Reasoning calls for diagnosis are dropped (round 8): expensive, no repeatable signal.
- The model is used as a massive, non-deterministic mapper without reasoning; the intelligence is the
  map–filter–reduce of ZTES with memo, votes and patterns (this directory).
- Every arm is compared with the random control R6, and claims about "where" are size-matched.
- Cost estimates from price lists were wrong by factors of 2 to 5; only dashboard figures count.
