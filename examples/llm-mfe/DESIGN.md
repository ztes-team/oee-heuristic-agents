# llm-mfe: Map–Filter–Emit over the record, with a language model as one mapper (design, step 0)

*Status: draft for agreement before any run. Builds on `examples/llm-organize` of ZTES Minimal (the
repair, the memo, the random control R6) and on the exploratory study [`llm-repair`](../llm-repair/DESIGN.md)
(the series of twenty instances of 30 cities, the probes, the log of the rounds), summarised in §1.
Nothing here has been run.*

## 1. What the runs so far show

| Finding | Evidence |
|---|---|
| The repair of ZTES (take out up to 10 cities, put them back in three orders, local search) carries the solution at 30–40 cities. Random sets (R6) reach the proved optimum as often as any model. | series 1: R6 27/40, DeepSeek D6vm 22/40; mean gap 0.52 % against 1.08 % |
| A model asked once per stall, with or without reasoning, does not know *where* the tour is wrong: the share of out-of-place cities in its sets equals the share in the tour. | probe "where", 20 identical stuck tours, run twice: precision 0.66–0.70 against a base of 0.68 for every arm; the one higher value (0.77) did not repeat |
| Reasoning is expensive and adds nothing measurable here. | two passes of the probe with reasoning: about 2.5 USD each, 1.07 M reasoning tokens |
| Many parallel calls without reasoning are nearly free: the instance is a cached prefix, the answer short. | 320 calls (16 per stuck tour): under one cent |
| The cities most often named by those calls form sets that repair the tour more often than random sets of the same size, although they are not more often out of place. | consensus sets of 6 / 8 / 10 improve on 35 / 40 / 50 % of the instances, random sets 18 / 26 / 40 % (20 instances: a hint, not yet a result) |

So the model is not an adviser. It is a cheap, massive, **non-deterministic** source of candidates,
and the intelligence is in how ZTES maps, filters, votes and remembers.

## 2. The pattern

Map–Filter–Emit (a dataflow MapReduce) over the record, read as an Alexandrov space: prefixes of the
record ordered by extension, open sets the up-sets, which once true stay true as the record grows
(the affirmative reading of base paper §4.4.8).

| Stage | In ZTES | Monotone? |
|---|---|---|
| **Map** | ω of several mapper abstractions, each on the same horizon (the last stall), proposing candidate sets in parallel | yes: each adds candidates |
| **Filter** | memo (a set already tried at this tour), patterns that failed at this kind of place, τ of the repair | yes: a refusal leaves no event |
| **Reduce** | votes over the candidates of one stall; the incumbent `best`; the KPI | votes and KPI yes; `best` compares, the one non-monotone step |
| **Emit** | admission of the repair and, if shorter, of `best` | yes |

Map, filter and emit only add to the record, so they need no coordination among themselves (the
CALM principle of distributed systems: monotone computations are coordination-free). The one place
where coordination is needed is the comparison with the incumbent, and it is one abstraction. This is
stated as where coordination must sit, not as an absence of it.

## 3. Mappers

| Mapper | What it proposes | Cost |
|---|---|---|
| `random` | K sets: half random cities, half a random stretch (R6) | CPU only |
| `windows` | every window of w consecutive positions of the stuck tour, w in a schedule (VNS: grow after failure, reset after success) | CPU only |
| `consensus` | N parallel calls of a model without reasoning, each from a different principle (mode conditioning), K sets each; the reduce counts how many calls name each city and proposes the top m, for m in the VNS schedule | under a cent per stall for N = 16 |
| `patterns` | sets suggested by patterns of earlier records (later step, leave-one-out over the series) | CPU only |

**Non-determinism is kept on purpose.** A model at temperature 1 answers differently each time; that
spread is exploration, as random restarts and simulated annealing use it. It does not cost
reproducibility: every answer is an occurrence in the record, and replay (R2) judges the run without
calling the model. The question is not whether the spread is noise but whether, after the vote and
τ, it finds repairs that random sets do not, per unit of CPU.

**A spectral view of the tour (an idea to test, not a claim).** Along a stuck tour, the waits, the
slacks (latest start minus start) and the leg lengths are integer signals. Their spectra, computed
exactly by a number-theoretic transform as in the example `goldbach-governed-convolution` of ZTES
Minimal, show periodic structure: regularly spaced tight spots, alternating long and short legs.
Two uses:

1. as features of an instance and of a place in a tour, for the analogies of the `patterns` mapper
   (instances whose stuck tours have similar spectra may share repairs);
2. as part of the request of the `consensus` mapper, so that a call proposes a route change together
   with the spectral feature it is based on; the feature is recomputed by ZTES and the proposal is
   judged by τ like any other.

The transform itself is computed by ZTES, exactly and in microseconds. A model can be asked to
compute or estimate it, but its numbers would have to be recomputed to be trusted, so its value
would be in choosing *which* signal and *which* frequencies matter, not in the arithmetic.

## 4. Arms and measures (series of twenty instances, two repetitions)

| Arm | Mappers |
|---|---|
| R6 | random (the control) |
| W | windows with the VNS schedule |
| C8, C16, C32 | consensus with N = 8, 16, 32 calls per stall |
| WC16 | windows and consensus 16, votes merged |

Measures: proved optimum reached; repairs, sets and CPU seconds (reinsertions) until the optimum;
tokens and cost; share of known sets; for the consensus arms, the improvement rate of consensus sets
against random sets of the same size at the same stall (size-matched lift). All read from the
records; the optimum is read by the analysis only, never by a specification.

Hypotheses written before the runs:

- H1: C16 reaches the optimum with fewer repairs than R6 (median), at under one cent per run.
- H2: the lift of consensus sets over random sets of the same size is positive and grows with N up
  to a plateau.
- H3: WC16 is at least as good as the better of W and C16.

A hypothesis that fails is reported as such.

## 5. Steps

1. Mappers `windows` and `consensus` in `llm-organize` (ZTES Minimal), with the reduce by votes as an
   abstraction; the stand-in and the random control give pinned records for the tests.
2. Runs of §4 on the laptop (CPU-bound; tokens negligible).
3. Analysis script, KPI (§4), an experiment log as in `llm-repair`, summaries in this directory, raw records
   archived with the release.
4. Then the `patterns` mapper and the spectral features, leave-one-out.
