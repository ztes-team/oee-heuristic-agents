# tsp-zero pilot records

This deposit supports the pilot discussed in Sections 5.3 and 6.2 of the companion paper.
It covers all 660 job keys in the native drivers. **346 rows were supplied by the authors.
The other 314 are new native reruns for missing keys.** A row summarizes a run.
The 660 jobs include repeated settings for comparison and tracing.

| Series | Supplied | Rerun | Total |
|---|---:|---:|---:|
| Instance, half-width 750 | 180 | 0 | 180 |
| Window family | 93 | 307 | 400 |
| A4, shared and traced | 36 | 4 | 40 |
| A4-iso, isolated | 37 | 3 | 40 |
| **All jobs** | **346** | **314** | **660** |

[batch.py](../../examples/tsp-zero/batch.py) specifies 180 instance jobs and four variants
(A0, A1, A3, A1-) at five widths with 20 seeds. The original table in
[DESIGN.md](../../examples/tsp-zero/DESIGN.md) §8 lists three family variants. The 100
A1- jobs required for H-W explain the difference between 480 there and 580 in the analysis note.
[parallel.py](../../examples/tsp-zero/parallel.py) specifies 40 traced A4 jobs and 40 isolated
jobs under Amendment 2. The [six design pilot runs](../../examples/tsp-zero/pilot/pilot_A0_A1_seeds1-3.json)
are separate.

## Where each row came from

* [Supplied batch](supplied/tsp_zero_runs.jsonl) and [supplied comparison](supplied/tsp_zero_parallel.jsonl)
  preserve the files as received. The family covers seeds 1–4 and the first 13 settings of seed 5.
  In the comparison, both arms cover seeds 1–18 at k = 3 and 6, plus A4-iso at k = 3 for seed 19.
  Six A4-iso records use the earlier `cross` and `composite` fields, all zero. The analysis
  reads the revised provenance fields only on A4.
* [Batch supplement](rerun/tsp_zero_runs.jsonl) and [comparison supplement](rerun/tsp_zero_parallel.jsonl)
  contain only the missing jobs. The original drivers resumed copies of the supplied files at
  1,000,000 evaluations per job. The new rows are stored in driver order, independent of worker
  completion order. The comparison supplement covers A4 at both k for seeds 19–20 and A4-iso
  at k = 3 for seed 20 and k = 6 for seeds 19–20.
* [The manifest](manifest.json) records SHA-256 digests of the four files, the runtime and
  the source and input digests. The matching source files at `e126ab9` are byte-identical
  to those in `fbd0077`, the revision introducing the analysis. The digests identify the files
  in this deposit. No archived digest is available to authenticate the missing historical rows.

## Verify and export

Run from the repository root with Python 3.12 or later. The checker uses the standard library.

```sh
python -B examples/tsp-zero/check_records.py
python -B examples/tsp-zero/check_records.py --out ../tsp-zero-complete
python -B scripts/zero.py --runs ../tsp-zero-complete/tsp_zero_runs.jsonl --parallel ../tsp-zero-complete/tsp_zero_parallel.jsonl
```

The first command checks both plans by set, variant, k, seed, width and budget. It verifies
file digests, curves, reference values, G6/G7 attribution totals and overlapping settings,
then runs the unchanged [analysis](../../scripts/zero.py) and compares its
[output](analysis.txt). The export creates a **new** directory. Each merged file starts with
the supplied bytes. `sources.csv` maps each one-based output line to its source file and line.
An empty width means no windows. The historical section and figure numbers in the analysis
script belong to the pilot draft.

To repeat only the missing computations, start with a fresh directory and copies of both
supplied files. These commands perform the native search and take substantially longer.

```sh
mkdir ../tsp-zero-repeat
cp results/tsp-zero/supplied/*.jsonl ../tsp-zero-repeat/
python -B examples/tsp-zero/batch.py --out ../tsp-zero-repeat/tsp_zero_runs.jsonl --workers 4
python -B examples/tsp-zero/parallel.py --batch --out ../tsp-zero-repeat/tsp_zero_parallel.jsonl --workers 4
python -B examples/tsp-zero/check_records.py --compare ../tsp-zero-repeat
```

## Window family

H-W predicted that median yield would fall as the half-width increased. At 100, 250, 500
and 750 it was 0.9993, 0.9816, 0.9991 and 0.9992. The increase after 250 goes against
that prediction. With windows, A1 found a feasible tour in all 80 runs and A1- in none.
For every censored A1- run the analysis uses the budget in place of the unknown time to
a first tour. The yields therefore depend on that cutoff. Without windows, both variants
found their first tour after 38 evaluations in every seed. The difference in recognition
counts (16 versus 13) gives the yield −3/38.

## What the comparison shows

The traced A4 and instance records agree in all 40 pairs, including the first feasible tour,
improvement curve and final best length. A3 and A4 with k = 1 agree in 20 pairs.
At half-width 750, A0, A1 and A3 agree across the instance and family in 60 pairs.

| Constructors | Improvements using another constructor's contribution, supplied A4 traces | With reruns | A4 shorter | A4-iso shorter | Two-sided p |
|---:|---:|---:|---:|---:|---:|
| 3 | 303/313 | 342/352 (97.16%) | 11 | 9 | 0.8238 |
| 6 | 287/301 | 308/323 (95.36%) | 6 | 14 | 0.1153 |

The supplied A4 traces cover 18 seeds per k. The completed comparisons use 20 paired seeds
per k with no ties. The two-sided sign tests give no significant advantage for either arm at
the 0.05 level. The supplied main A4 and isolated records alone give 10–9 and 6–12.
Even the most one-sided completions of the missing pairs give p ≥ 0.8238 and p ≥ 0.1153,
respectively.

These counts identify provenance. The [tsp-coop study](../../examples/tsp-coop/DESIGN.md)
examines how withholding a report changes a choice. The ZTES event-by-event comparison
planned for tsp-zero seeds 1–3 remains open. This deposit is independent of the
[main log for the later studies](../../docs/evidence-index.md#the-raw-run-log).
