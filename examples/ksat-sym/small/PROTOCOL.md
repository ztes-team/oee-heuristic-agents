# Does an agent discover a symmetry and use its image during search?

Local, prospective design for a small native experiment, 8 December 2026. The authors' family,
the construction in Proposition 3 and earlier baseline PHP examples were known. The outcomes of
these runs had not been seen when this design was fixed. This study does not test asymptotic
growth or replace the larger design in the parent directory.

## Instances and arms

Use the repository's pigeonhole CNF, with one positive clause per pigeon and pairwise negative
clauses for collisions in each hole. For 3 and 4 holes, use one more pigeon than holes. For
each size use renaming seeds 1 and 2. Starting with the ascending variables, use
`random.Random(seed).shuffle` to rename variables, then shuffle the clause list with the same
generator. Sort literals within each clause by absolute variable ID to remove original order.
The three arms of a triple receive byte-identical CNFs. Run in size, then seed, then B/R/G order.

* **B.** Deterministic CDCL with ordinary resolution learning.
* **R.** Run a generic automorphism search in a separate interpreter. The only payload is
  the anonymous signed clause list and the variable count. The recognizer may use no family
  label, index map, generator list or outside service. Use sign-labelled incidence refinement,
  with individualization and backtracking. Seek witnesses for successively fixed earlier base
  variables; try target IDs in ascending order. Bound the search by 100,000 nodes and 12
  different nonidentity bijections. Check every admitted bijection against the whole input.
* **G.** Supply adjacent swaps of pigeons, then adjacent swaps of holes, conjugated through the
  renaming. Check these permutations against the same input. G and R can produce different
  symmetry sets; differences in their conflict counts also reflect the symmetries supplied.

Each distinctive ordinary nonempty learned clause is eligible for one image under each admitted
permutation, in admission order. Suppress tautologies and already present clauses. Propagation
scans clauses in insertion order, with a falsified clause taking priority over units. Use the
same repository v1 decision rule and first-UIP resolution analysis in all arms. No restarts,
breaking clauses or model-specific branching. End on a checked complete SAT assignment, a checked
empty refutation clause, 50,000 conflicts or two hours per run. Retain and report any failures or
limits. Times are descriptive; record recognition, validation and solver work separately.

## Two controls

1. R on the satisfiable square PHP with three pigeons and three holes, renaming seed 1. Check the
   returned model clause by clause against the original anonymous input.
2. On the same square input, submit the conjugated swap of the first two variables of pigeon 1
   as the first claimed automorphism. Run the normal admission check and an independent checker.
   Both must reject it, identify the offending image, and admit no derived orbit clause. This is
   an injection at the certificate boundary, so rejection can precede any solver step.

## Criteria and evidence

Recognition is the first admitted nonidentity variable permutation whose action preserves the
entire signed clause set. A first use requires a *new* orbit clause and either a propagation
with that clause as its actual reason, a conflict with it as the falsified clause, or its
presence in the checked ancestry of the final empty clause. Publication by itself does not qualify.
Record the source clause and proof, permutation ID, image, and one-based event numbers for
publication and use. Count direct uses and final-proof ancestry separately. Preselect the first
R run in the specified order with a verified use for the worked example. If no R run qualifies,
report that outcome. Evaluate all four R runs separately without significance tests.

Verify signed permutations, every resolution step and orbit image, named propagation/conflict
events on their exact trails, and final verdicts independently of the recognizer and the solver.
For a first direct use, optionally inspect whether another clause already forces the same literal
at that prefix. This local observation does not estimate a change in total solver runtime.
As a secondary descriptive comparison, compute the closure of the admitted R and G permutations
on each common input, up to 10,000 distinct elements, and compare the two closures when complete.
This analysis takes place after both arms have run and supplies no information to R.
Save all inputs, traces, resource counters, controls and digests. Freeze code and input hashes
before the first target outcome. Log any subsequent correction and which results had been seen.
Native proof replay and any separate ZTES checks must be identified by their actual coverage.
