# Small ksat-sym experiment

Four anonymous CNFs are each given to B (learning alone), R (generic recognition) and G
(supplied generators). The satisfiable control and the forged-certificate challenge use the
same fifth CNF. The archive includes the exact inputs and the full traces. In each run JSON,
permutation admissions P1, P2, … precede solver events S1, S2, …, numbered from one within
their respective lists. Clause IDs are shared by the original formula and all its derivations.

[Design](PROTOCOL.md) · [Frozen source and input manifest](FREEZE.json) ·
[Results](results/RESULTS.md) · [Machine-readable analysis](results/summary.json)

## Work to the first use of symmetry (Proposition 3)

The four studies below use two variable renamings of PHP(4,3) and two of PHP(5,4).
The endpoint is the first solver event at which the image of a learned clause under
a verified permutation supplies the reason for a propagation or conflict. Work is
counted in executed CPython instructions. The transfer studies rotate each formula
as the sole training source and use each of the other three as a target.

| Study | What changes | Evidence |
|---|---|---|
| [Recognizer comparison](recognizer-comparison/PROTOCOL.md) | Generic incidence-graph search versus a recognizer given the PHP schema | [Eight runs, costs and first uses](recognizer-comparison/results/verification.json) |
| [Schema transfer](schema-transfer/PROTOCOL.md) | ZTES builds the schema using a supplied language for describing partitions | [Twelve transfers and controls](schema-transfer/results/summary.json) |
| [Vocabulary transfer](language-transfer/PROTOCOL.md) | ZTES also builds the partition vocabulary using fixed expression rules | [Learned and supplied vocabulary](language-transfer/results/summary.json) |
| [Grammar and criterion transfer](metarule-transfer/PROTOCOL.md) | ZTES also learns an expression grammar and an acceptance predicate from source-clause reconstruction | [Four arms, costs and semantic checks](metarule-transfer/results/summary.json) |

In the last study all 12 transfers with both objects learned reached the endpoint.
A reader can trace [one transfer](metarule-transfer/results/learn_both/h3-s1_to_h4-s1.json)
to event 33. With C51 present the native solver reports a conflict. With only C51
withheld at the same assignment it propagates −15 from C5. The [ZTES witness
record](metarule-transfer/results/learn_both/h3-s1_to_h4-s1-witness.json.gz)
replays the chain to that event. The predicate accepted all 16 nontrivial equivalence
relations on one to four elements and 1,501 additional relations. For example, it accepts
the four rows {1,2}, {3,4}, {3,4}, {1,2}, although rows 2 and 4 each omit their own
index and the relation therefore fails reflexivity. The supplied
incidence operations, candidate properties and reconstruction objective delimit
what was learned. The last study's summary reports source preparation, source
learning, target preparation and work to the first use separately.

### Checking the supplement

From the repository root, the first command checks the saved files against the
three transfer studies' publication manifests (57, 113 and 225 files). The second
independently checks the native proofs, first uses and same-assignment interventions
for the eight recognizer runs.

```text
python -B examples/ksat-sym/small/verify_archives.py
python -B examples/ksat-sym/small/recognizer-comparison/verify_results.py
```

For ZTES replay and fresh experiments, use the package pinned in
[requirements-witness.txt](requirements-witness.txt): [ZTES Minimal v0.1.2
at the study commit](https://github.com/ztes-team/ztes-minimal/tree/dc2e6e058575aef7392612a7d8803b57402155ca),
which `ztes_witness.py` checks by its SHA-256. Install it in a separate virtual environment with
`python -m pip install -r examples/ksat-sym/small/requirements-witness.txt`.
The frozen runs used 64-bit Windows CPython 3.12.16 with assertions enabled
and `PYTHONHASHSEED=0`. The two later study drivers check the complete interpreter
build string in their freeze files. A matching installation of ZTES can also be
provided through `PYTHONPATH`. With the recorded environment, the following commands audit
the archived targets from the repository root.

```text
python -B examples/ksat-sym/small/language-transfer/run_study.py audit --out examples/ksat-sym/small/language-transfer/results
python -B examples/ksat-sym/small/metarule-transfer/study_meta.py audit --out examples/ksat-sym/small/metarule-transfer/results
```

The study guides give run commands for generating fresh outputs in each case.
[recognizers](recognizer-comparison/README.md), [schema](schema-transfer/README.md),
[vocabulary](language-transfer/README.md), [grammar and criterion](metarule-transfer/README.md).

## Work to a fully checked refutation

For the same 12 directed transfers, ZTES either learned the grammar and filter or received
the same two objects. Both arms derived the vocabulary and symmetry schema. The total counts
executed CPython instructions for the source, transfer, map admission and native solver
through its verdict, plus a fresh independent check through the empty clause. Each target
had the same proof in both arms. With runtimes prepared, learning added a median of 178,881.5
instructions on a PHP(4,3) source and 328,219.5 on a PHP(5,4) source. The
[paired results](complete-proof/results.json) also give totals including setup.

From the repository root, run the [verification script](complete-proof/measure.py) with the
exact Windows CPython 3.12.16 build in [the study manifest](metarule-transfer/freeze.json)
and assertions enabled. It checks the archived inputs and traces, rechecks all 24 proofs,
and compares the recomputed totals and every other result field with the saved JSON.

```text
python -B examples/ksat-sym/small/complete-proof/measure.py --check
```

On any other CPython 3.12 or later, [verify_proofs.py](complete-proof/verify_proofs.py) checks
everything except the recount of instructions: the archives against their SHA-256, the 24 proofs
by the independent checker, the saved proof fields and costs, and the sums and medians built on
the saved instruction counts (`tests/test_complete_proof.py` runs it).

```text
python -B examples/ksat-sym/small/complete-proof/verify_proofs.py
```

## Finding

On both renamings of PHP(4,3) and both renamings of PHP(5,4), the blind recognizer found
permutations whose images of learned clauses became reasons for propagation or conflict and
appeared in the checked final refutation. In the first prespecified R example, the permutation
mapped the learned clause C23, `x1 ∨ x6 ∨ ¬x10`, to C35, `x1 ∨ x6 ∨ ¬x11`. At solver event 36
the current assignments falsified all three literals of C35. With that image withheld at the
same prefix, the solver's next action was to propagate `¬x12` from C15. This identifies a local
effect of the discovered symmetry. The comparison covers two formula sizes and two renamings
per size. Although R encountered fewer conflicts than B on all four inputs, the standalone
recognition time plus solver time exceeded B's solver time in all four measured runs.

From the repository or archive root, use Python 3.12 or later. The native experiment has no
third-party Python dependencies.

```text
python examples/ksat-sym/small/study.py verify
python examples/ksat-sym/small/study.py run --out fresh-small-runs
python examples/ksat-sym/small/study.py verify --out fresh-small-runs
```

The first command checks the saved traces against their frozen inputs, rechecks each proof
independently, and rederives the recognizer output and deterministic solver events. Running
the study again writes to a new output directory. Wall and processor times are measurements
of a particular run and are excluded from deterministic equality checks.

Regenerate the tables from the supplied records using
`python examples/ksat-sym/small/analyze.py --out fresh-small-report`.
Before the runs, the protocol, code and inputs were frozen in the local Git commit
`f67c75ab24def87cc8629e244c384d55260c9a46` on the base revision
`d951221690f371c56143ec69ab7ba37366499ae7`. That commit is not in the public history: the
study reached the repository as one patch (release `jair-v10.62`). The freeze is checked by
[FREEZE.json](FREEZE.json), which records the SHA-256 of every frozen file; the files in this
directory match it.

## ZTES checks of the observed uses

The [ZTES witness records](results/ztes) rejudge supplied native decisions, resolutions, symmetry
images and trail updates through the first directly used orbit clause of each R main run. They
identify the source and image, validate every permutation on the original formula and check
the named conflict or unit at its actual trail. Full ZTES replay here refers to each of these
witness records. The 12 complete search runs were native.

With the pinned package installed, run this command from the repository root.
Users of the original standalone ZIP can instead add its `vendor/ztes-pinned`
directory to `PYTHONPATH`.

```powershell
python examples/ksat-sym/small/ztes_witness.py --result examples/ksat-sym/small/results/h3-s1-R.json --event-index 35 --out witness-check.json --record witness-record.json.gz
```

Here the bridge accepts a zero-based array index: 35 identifies event S36 in the paper's
one-based convention. The byte digest of the uncompressed canonical record can be compared
with the saved verification report. Both output paths must be new.
