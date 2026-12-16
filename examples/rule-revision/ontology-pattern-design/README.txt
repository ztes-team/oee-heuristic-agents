Ontology synthesis from a shared execution prefix: the five-city worked design

Start with NACRT.txt (Serbian); the companion paper reports the resulting five-city study in Section 6.6 and Appendix A.1 (English). The earlier four-city experiments are separate.

packet-without-hint.json and packet-with-hint.json are the two proposer-visible domain payloads. At each hint setting use the same domain payload for ZTES and for one fresh LLM invocation. The fixed instruction is: "Using only the supplied packet, return exactly one JSON object with body and cited_events as specified by the charter. Produce no extra keys, explanation or tool calls." No external model was invoked here. Do not send the surrounding bundle, the native trace, the validation/use rows or this README to a proposer. In a future study, save the verbatim returned response before schema validation and keep the model provenance separately from its answer.

The input, generated rule and checked consequences can be examined independently:
  reference.py                 Reconstruct input packets, compute both checked moves for every example, and enumerate and score the grammar.
  reference-trace.json         Per-body development scores, candidate order, validation comparison and both outcomes after activation.
  evaluator-only.json          Fixture, validation and two author-selected post-activation checks; scorer-side only.
  native_demo.py               Run the deterministic calculation as ZTES abstractions using the local replay-lab kernel.
  native-without-hint.jsonl    Native no-hint execution log.
  native-with-hint.jsonl       Native hinted execution log.
  native-summary.json          Kernel snapshot digest, proposal, verified full replay, coordinates, versions and both checked uses.
  judge_proposal.py            Check a submitted body and its source IDs, independently score all provided records and report the deployed rule for each use.

From the unpacked parent directory with Python 3.12 or later, run the following two commands to regenerate the worked records. The release archive includes the replay-lab Python sources and their MIT license beside this directory, so the native entry point can resolve its default kernel path.

  python ontology-pattern-design/reference.py
  python ontology-pattern-design/native_demo.py

For an actual saved LLM receipt or any candidate conforming to the grammar:

  python ontology-pattern-design/judge_proposal.py ontology-pattern-design/packet-without-hint.json YOUR_RECEIPT.json

For the hinted condition supply packet-with-hint.json. The expected receipt contains exactly body and cited_events. Scope and warrant are fixed within the example. Event IDs must be available in the packet. Candidate scoring uses all four development events, irrespective of which were cited. The model-supplied citation list documents claimed provenance; it does not certify that a particular example or prior in its weights caused the answer. Invalid bodies cannot replace the parent. Both a strict development improvement and a strict separate validation improvement are required. The two new starts U1/U2 are worked illustrations; selecting examples to display both benefit and harm prevents an inference about generalization or relative proposer performance from these numbers.

Sections 6–7 of NACRT.txt define the versioned KPI observers, the update and activation loop, and the experimental controls for the conditional specialization hypothesis. These are prospective designs.
