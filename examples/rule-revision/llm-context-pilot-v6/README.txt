Final four-city test (four-city-study.txt, B.5 and Table 19): causal reuse of an order-specific bound

The preceding supplements and all frozen LLM answers are included as originally released. This is a local Python replay on the same ten admissible tours of each of two related matrices, with no new LLM proposal or benchmark instance. The distinct prospective experiment described in section 7.2.1 of the manuscript has not been run. protocol.txt states the final test and its accounting assumptions.

Each ten-start batch opens an empty dictionary scoped to a single immutable matrix and checker regime. Its key is the exact ordered retained sequence. Each stored record holds the bound, scope, order, and source start. On a hit the scope and order are validated and a compatible prior witness is selected afresh before making a decision. Four starts have identical narrow and wide actions and skip the memo. Three original input witnesses are revalidated once per matrix. This is a cold-batch bound memo, with no decisions, other matrices, inferred symmetries or repair solutions reused.

Results per matrix:
  Four cold bounds: C before D (14 matrix reads), D before C (14), B before D (15), B before C (15).
  Two hits: CBAD reuses the record from BACD, stays narrow; DBAC reuses BADC, widens.
  58 matrix reads to compute bounds + 15 to validate input witnesses = 73 actual decision reads. The prior cost was 101. Six associative probes plus four insertions cost 10 extra units if each is charged at one matrix-read equivalent. The total is 73+6p+4w at prices p,w; 83 units in the unit-price case. The price convention is separate from physical reads and measured time.
  With 600 pooled units, strict improvement over always wide needs 108 repair checks and an overhead of at most 60. Memoization permits 105 attempts even at zero memo price (expected 11.108468/11.066107) and 103 at unit prices (11.246633/11.202164). Always wide has 120 (10.917669/10.865105), and the original uncached certificate policy has 99 (11.529976/11.481218). Actual fixed-12 outcomes and the two widening decisions per matrix agree with the prior implementation.
  On this host, paired median elapsed memo/uncached ratios are 0.97/0.90 (interquartile ranges include 1); memo/always-wide ratios are 1.50/1.54. Fixed-12 timing includes cold allocation, validity checks, misses, hits, inserts, rechecking witnesses and repair in each batch. Process-time and elapsed-time raw samples are supplied. The expected lengths above are uniform candidate-order averages, while execution time was measured on the fixed common SHA ordering.

From the unzipped parent directory run:
  python llm-context-pilot-v6/memo.py
This reproduces summary.csv, events.csv and memo.json, including the exact pooled results, bound provenance and fixed-12 repair traces. It verifies agreement with prior phases and that an unpermitted matrix scope is rejected. To take a fresh host-specific timing sample in a separate copy, run:
  python llm-context-pilot-v6/timing_memo.py
The recorded timing_memo.json preserves 15 paired randomized rounds and 256 ten-start batches per policy, matrix and round. Re-timing writes a new timing file.
