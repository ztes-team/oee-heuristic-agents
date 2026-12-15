# Inducing a reusable symmetry schema on one signed CNF

## Scope and prior knowledge

This is a retrospective follow-up on the same four anonymous inputs. The input family, four earlier generic (R) and supplied-schema (S) outcomes, and the manuscript's reconstruction argument were known when the grammar was designed. The unit of observation is a renamed formula, with two names at each of two sizes. We freeze this document, the implementation, the reference inputs and the pinned runtime before invoking induction on these four files. No model calls or external training data.

## What the learner receives and can express

An empty schema library starts each training fold. The source input contains only the signed clauses and declared variable count; no family name, generator, row or column, target formula, target outcomes or solver trace enters training. Generic primitives group by polarity, form connected components, test complete uniform subset families within blocks and test intersections of partitions. Arity can denote a whole block or a fixed observed size, with the dimension-free whole-block description preferred when both fit. The learner can describe a single partition as well as intersecting partitions. The intersection structure, polarity-to-descriptor assignment and subset sizes come from data. The grammar, preference among equivalent descriptions, certification and permutation-ordering procedures are supplied. A fit licenses checked permutations, not a SAT or UNSAT verdict, nor an inferred relation between the sizes of the two partitions. Failure to fit is a result and the target may not revise the source schema.

## Folds and controls

Use each of the four old target files once as the only training source. Apply its frozen, instance-free schema to each of the other three, starting each target with an empty local state. Twelve directed transfers include four to the other renaming at the same size and eight across sizes. The solver never runs on a training source to select a schema. Target labels are only for the runner and analysis. Target maps and rules must come from the admitted schema; a parameterized target that does not match must yield no maps. Reuse the original solver, maximum of 12 checked nonidentity maps, admission, and 50,000-conflict cap. As post-run controls, deny the learned rule, perturb a retained target relation, and check independent proof/replay without using their outcomes to select a rule.

## Work convention

The unit is the CPython 3.12 executed instruction, hash seed 0, assertions enabled, using the previous experiment's meter. The first direct use is the first actual propagation or conflict justified by an image of a learned clause under an admitted permutation. An admitted schema, a map or a published image alone cannot meet the endpoint. Training and each independent target start in fresh interpreter processes. Count separately:

* **D**, the work of preparing the source ZTES system, reading the decoded anonymous formula, discovering, checking, recording and obtaining the schema.
* **T**, the work of preparing a target ZTES system, importing the recorded abstract schema, constructing and validating its target maps, the common solver admission, and the unchanged solver through its first direct event.
* **D + T**, a cold source–target pair, with discovery charged in full. For the three distinct targets reached from one source report **D + sum(T)** and the mean per target **D/3 + mean(T)**. These totals describe three independent target states sharing only one training cost. Missing direct events are censored, never assigned zero work.

A source that produces no schema retains its paid D and all three transfers are reported as unavailable. We do not count them as successful or amortize them.

Also provide the online counts with instance-independent ZTES preparation identified, and a separately measured native function-level comparison against frozen R and S in their own original pipeline. Compare within matched execution boundaries. If orchestration differs, absolute counts are disclosed, with no attribution of their difference solely to recognition. Offline deterministic replay, full independent proof checking and checks of a supplied first-use prefix are reported as verification; they occur after the measured solver event. Module imports, JSON file decoding, disk serialization and offline verification are outside online totals in all arms. Counts are implementation-dependent and do not expand individual C-level operations.

## Evidence and reproduction

Persist the source and target records, carried schema and its source address, target permutations, full native solver events, direct reason and work by phase. Recheck against the original input fingerprints, replay the source and target record, and verify the complete native refutation. Where a direct use occurs, rejudge its reason and antecedent using the pinned ZTES witness checker. Reproduce deterministic outputs in fresh processes and report any discrepancy. Duplicated targets across folds are paired reuse cases, not independent test samples. This study can establish transfer of an operational symmetry schema within the stated grammar. It cannot identify the unique generative theory of PHP from one example.
