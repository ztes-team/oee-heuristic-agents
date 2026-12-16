# Cooperative decisions on ftv38

Read the [original design and dated correction](DESIGN.md) with this guide to
Sections 5.3.3, 5.6, 6.2.3 and 6.4 and Tables 10–11 of the [Zenodo preprint](https://doi.org/10.5281/zenodo.25294589). The historical
table of 8 December reports the first mask and a broader interpretation of HC2.
The protocol and the deposited records retain their original contents.

## Evidence and scope

* **HC1.** The pilot median was 3 joint changes per run, below the threshold of 5.
  The comparison is descriptive. Of 234 changes under the first mask, 201 survived
  restoration of earlier contributions. One more was detected. The corrected count
  is 202 of 225,808 eligible openings in 3,800,000 native decisions. An eligible opening
  has fresh reports from at least two distinct cities. Each qualifying opening counts
  once, even if several pairs change the choice. PR exceeded RR
  in 20 of 38 pairs, fell below it in 13 and tied in 5.
* **HC2.** The checker found no invalid exclusions in 91,341,540 checks. These checks
  cover the contributions used for G7 exclusions. Independent verification of every
  published contribution remains open.
* **Replay.** In [the worked decision](../../docs/one-decision.md), two reports and
  a choice share one event. A four-way intervention tests their joint effect.
  The [ZTES comparison](../tsp-replay/README.md) covers four cooperative prefixes
  (58,148 openings, including a pilot prefix) and the separate P3 control. The full
  3.8 million openings were counted natively.

## Secondary outcomes

The [design, §5](DESIGN.md#5-hypotheses) specified **operations** to first improvement
and final tour length. The [engine](../../protocol/tsp_coop_engine.py) stores
`first_improvement = self.openings` when the incumbent first improves. One opening
can require multiple operations. The [original analysis](../tsp-anomaly/analysis.py)
and the [recount](summarize_recount.py) use this opening index and assign the budget
of 50,000 to the two runs without improvement (RR, seeds 7 and 25). A smaller count
does not establish a saving in computational work.

| Measured outcome | PR wins / losses / ties | Two-sided sign test | Holm-adjusted p |
|---|---:|---:|---:|
| Openings to first improvement | 24 / 13 / 1 | 0.09887 | 0.19774 |
| Final tour length | 23 / 14 / 1 | 0.18774 | 0.19774 |

Each sign test omits one tied pair. The paper rounds both adjusted values to 0.20.
From the repository root, recompute the [summary](fresh_mask_summary.json) from
the [per-run results](fresh_mask_runs.jsonl) with

```bash
python -B examples/tsp-coop/summarize_recount.py
```

See `main.secondary_PR_vs_RR` for the paired tests. The [evidence index](../../docs/evidence-index.md)
also gives the replay command. The raw main log is a separate [GitHub release asset](https://github.com/ztes-team/oee-heuristic-agents/releases/download/v1.1.0/main_runs.jsonl).
