# llm-repair: a language model proposes where to repair a stuck tour (exploratory study)

*Companion paper: Observable, Governable, Cooperative, Appendix A.1 and Table 12 (v10.72; §6.6 and Table 11 when written). Runs the example
[`llm-organize`](https://github.com/ztes-team/ztes-minimal/tree/db8926cf5f105823a6933811b73055a5a445cb97/examples/llm-organize)
of ZTES Minimal (external services; developed on a branch since merged into `main`). Status:
**exploratory, not preregistered.** The arms were added as the runs showed what to ask next, and
the control after the first comparisons; the experiment log is [LOG.md](LOG.md). The preregistered
experiment with a language model as proposer is a different one: [`llm-propose`](../llm-propose/DESIGN.md).*

**What this study asks.** When a local search with time windows and precedence is stuck, can a
language model say which cities to take out and put back? ZTES builds, repairs, remembers and judges;
the model is asked only at a stall, as an external service whose answer is recorded and replayed
without it. A control answers the same requests with random sets through the same machinery, so the
difference between an arm and the control is what the model adds.

## 1. Instances

Random TSPs with time windows and precedence, made by `generator.py`: cities are integer points in a
square, the distances are rounded and perturbed into an asymmetric matrix, windows of half-width 100
to 300 are placed around the arrival times of a random reference tour, and three or four precedence
pairs agree with it. Four instances of `llm-organize` (n20-s1, n30-s6, n30-s13, n40-s2, in ZTES
Minimal) and the series of twenty instances of 30 cities in [`instances/series-n30/`](instances/series-n30/README.md) (seeds 101–153,
the selection rule in `generator.py`), all with optima proved by HiGHS. `generator.py --check`
regenerates every file of the series from its seed (also `tests/test_llm_repair.py`). Optima are
read only by `live.py` of ZTES Minimal and by `analysis.py`, never by a specification.

## 2. Arms

| Arm | What changes |
|---|---|
| Z | no model: local search only |
| F, Fm | a deep look at the instance once (high or medium reasoning), then ZTES |
| D, D3 | a diagnosis at every stall (STALL 2 or 3), one set per answer |
| FD, FD3 | both (FD3 also R = 12) |
| D6n | many quick diagnoses without reasoning: STALL 6, CALLS 30 |
| D6v | D6n with K = 6 sets per answer, written as a distribution with a probability each; STALL 4 |
| D6vm | D6v, each diagnosis told a different principle to look at first |
| R6 | the control: D6v with `random_sets.py` of ZTES Minimal in place of a model, no tokens |

Models: gpt-6.2-astra (OpenAI), deepseek-v4-pro and deepseek-v4-flash (DeepSeek). The job lists of
every round are in `jobs/`.

## 3. Measures

Proved optimum reached; gap at the end; sets and repairs until the optimum; tokens; share of sets
named again at the same tour (known); for the probes, at the same first stall of each instance of the
series, the share of improving sets and the precision, the share of the cities of a set whose
predecessor or successor differs from the optimum, against the same share in the whole stuck tour.

## 4. Results

Proved optimum reached, by round, arm and instance (runs; all replay without the service):

| Arm | Model | n20-s1 | n30-s13 | n30-s6 | n40-s2 | Tokens per run |
|---|---|---|---|---|---|---|
| Z | — | — | 0/1 | 0/1 | 0/1 | 0 |
| F | astra | 3/3 | 3/4 | 0/4 | 0/4 | 6–16 k |
| D | astra | 3/3 | 4/4 | 2/4 | 2/4 | 18–43 k |
| FD | astra | 3/3 | 4/4 | 2/4 | 1/4 | 17–67 k |
| D3 | astra | — | — | 2/3 | 3/3 | 35–45 k |
| FD3 | astra | — | — | 0/3 | 1/3 | 52–58 k |
| D6n | deepseek pro | — | 2/3 | 0/3 | 1/3 | 37–47 k |
| D6v | deepseek pro | — | 3/3 | 1/3 | 2/3 | 32–37 k |
| D6vm | deepseek pro | — | 3/3 | 2/3 | 3/3 | 35–66 k |
| **R6** | **random sets** | — | **3/3** | **2/3** | **3/3** | **0** |

On the series of twenty instances, two repetitions each:

| Arm | Optimum | Mean gap | Median sets to the optimum | Tokens |
|---|---|---|---|---|
| R6 | **27/40** | **0.52 %** | 24 | 0 |
| D6vm | 22/40 | 1.08 % | 18 | 1.25 M in all |

R6 reached the optimum more often on 6 instances, D6vm on 1, the same on 13.

Probes on the same first stall of each instance of the series (`probe_where.py`; three sets per
answer; precision is the share of the cities of a set whose predecessor or successor differs from
the optimum, against the same share in the whole stuck tour):

| Arm | Improving sets | Precision (base 0.68) | Cost |
|---|---|---|---|
| random | 28 % | 0.70 | 0 |
| deepseek pro, no reasoning | 32–34 % | 0.66–0.67 | under 0.05 USD |
| gpt-6.2-astra, medium reasoning | 38–45 % | 0.68–0.69 | small |
| deepseek pro, reasoning (32 k) | 42–48 % | 0.70–0.77 (not repeated) | about 2.5 USD per pass |
| consensus of 16 parallel calls without reasoning, top 6 / 8 / 10 cities | 35 / 40 / 50 % of instances (random sets of the same size: 18 / 26 / 40 %) | equal to the base | under one cent for 320 calls |

The full tables are in `results/` ([`arms.md`](results/arms.md), [`probes.md`](results/probes.md), `runs.csv`), regenerated by `analysis.py`.

## 5. What the study shows

1. **ZTES carries the solution at these sizes.** With the repair of ZTES, random sets reach the
   proved optimum as often as any model, and more often than DeepSeek on the series.
2. **No model knows where the tour is wrong.** On identical stuck tours the share of out-of-place
   cities in a model's sets equals their share in the tour, with or without reasoning; the one
   higher value did not repeat. An earlier impression that gpt-6.2-astra did (small sets that
   improved in 12 of 13 cases) came from the later, easier stalls it reached, and disappeared when
   all arms were asked at the same stall.
3. **Repetition was the first failure, and ZTES fixed it.** Without memo, 67 % of DeepSeek's sets
   repeated; asking for six sets as a distribution and remembering the sets tried at a tour brought
   this to 4–17 % and raised the optimum rate from 3/9 to 8/9 (D6n to D6vm).
4. **Reasoning is the cost, and here it buys nothing measurable.** Output and reasoning tokens are
   what is paid; the cached prefix is nearly free. Many parallel calls without reasoning cost
   almost nothing, and the cities they name most often form sets that repair the stuck tour more
   often than random sets of the same size, although not more often out of place: a hint (20
   instances) that the model proposes repairable, coherent sets rather than wrong cities.
5. **A frame helps on easy instances and leads into a basin on hard ones** (F and FD on s6 and n40),
   unless the repair is wide enough (FD3).

These results set the next design (Map–Filter–Emit, with the model as one cheap, non-deterministic
mapper among others): [`llm-mfe`](../llm-mfe/DESIGN.md).

## 6. Reproducing

With a checkout of ZTES Minimal (the revision pinned in `requirements.txt`) in `$ZTES` and this repository in `$STUDY`:

- one run: `python $ZTES/examples/llm-organize/live.py ARM --keys FILE --out DIR --instance FILE --provider P`
  (keys never written; `--provider random` runs the control without a key);
- a round: `python $ZTES/examples/llm-organize/batch.py jobs/<round>.json --keys FILE --root DIR` (the
  jobs name instances as `$ZTES/...` and `$STUDY/...`);
- the probe: `ZTES=... python probe_where.py --arm A --instances "instances/series-n30/*.json" --out DIR`;
- the tables: `ZTES=... python analysis.py ROOT --out results/`, where ROOT holds the rounds as the runs
  left them (the records, archived with the release).

## 7. Files

```
DESIGN.md, LOG.md       this design and the log of the rounds
instances/series-n30/   twenty instances of 30 cities with proved optima
generator.py            the generator of the instances and the selection rule of the series
jobs/                   the job lists of the rounds
probe_where.py          the probe of where
analysis.py             every table of §4 from the records
results/                arms.md, probes.md, runs.csv
```
