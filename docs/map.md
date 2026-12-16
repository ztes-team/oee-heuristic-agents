# Map of the work: four papers, two repositories

*The same page is in both repositories:
[ZTES Minimal](https://github.com/ztes-team/ztes-minimal/blob/main/docs/map.md) ·
[OEE Heuristic Agents](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/map.md).*

The OEE calculus says how a system runs: every step is a candidate that a proposer (ontology ω)
offers and a criterion τ judges on the record so far, and every admitted step is appended to one
record that can be checked again. **ZTES Minimal** executes the calculus. **OEE Heuristic Agents**
writes heuristic search in it and measures what that shows.

```mermaid
flowchart LR
  subgraph papers [Papers]
    BP["Base paper<br/>the calculus: Axiom 0, R1, R2"]
    SY["Systems 2026<br/>the substrate"]
    FU["FUEE 2026<br/>evolutive consensus"]
    CP["Companion paper<br/>heuristic agents"]
  end
  subgraph ztes [ZTES Minimal]
    Z0["Z₀ and the record<br/>admission, replay, workers"]
    LANG["specifications<br/>JSON + Python subset"]
    SVC["external services<br/>LLM, quantum, GPU"]
    ZEX["examples and experiments<br/>of the base paper"]
  end
  subgraph oee [OEE Heuristic Agents]
    LAB["laboratories<br/>executed in ZTES"]
    PRE["prespecified experiments<br/>native, ZTES replay of a sample"]
    EXP["exploratory studies<br/>external proposals"]
    EV["evidence index<br/>data, command, output"]
  end
  BP --> Z0
  SY --> Z0
  FU --> LAB
  LANG --> Z0
  Z0 --> ZEX
  Z0 --> LAB
  Z0 --> PRE
  SVC --> EXP
  LAB --> CP
  PRE --> CP
  EXP --> CP
  EV --> CP
```

The companion paper [*Observable, Governable, Cooperative*](https://doi.org/10.5281/zenodo.25294588) is a Zenodo preprint.
Section and table numbers for that paper refer to the [16 December 2026 version](https://doi.org/10.5281/zenodo.25294589).

## Where is what

| You want | ZTES Minimal | OEE Heuristic Agents |
|---|---|---|
| the idea in one walk | [guided tour](https://github.com/ztes-team/ztes-minimal/blob/main/docs/tour.md): one invocation from proposal to admission | [one decision](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/one-decision.md): one cooperative choice from the record to the paper |
| the terms | [glossary](https://github.com/ztes-team/ztes-minimal/blob/main/docs/glossary.md): record, abstraction, ω, τ, R1, R2 | [glossary](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/glossary.md): warrant, certificate, anomaly, fresh report, arms |
| to write a system | [writing a system](https://github.com/ztes-team/ztes-minimal/blob/main/docs/writing-a-system.md) · [language reference](https://github.com/ztes-team/ztes-minimal/blob/main/docs/language.md) | the laboratories as examples, smallest first: [`vns`](https://github.com/ztes-team/oee-heuristic-agents/blob/main/examples/vns/DESIGN.md) |
| how the substrate works | [the substrate](https://github.com/ztes-team/ztes-minimal/blob/main/docs/substrate.md) · [distribution](https://github.com/ztes-team/ztes-minimal/blob/main/docs/distribution.md) | — |
| outside services | [external services](https://github.com/ztes-team/ztes-minimal/blob/main/docs/external-services.md): the boundary and its record | studies that use them: [`llm-repair`](https://github.com/ztes-team/oee-heuristic-agents/blob/main/examples/llm-repair/DESIGN.md) |
| where the data are | — | [DATA-AVAILABILITY.md](https://github.com/ztes-team/oee-heuristic-agents/blob/main/DATA-AVAILABILITY.md): every deposit of both repositories, its revision, license and limitations |
| to check a result | [REPRODUCING](https://github.com/ztes-team/ztes-minimal/blob/main/REPRODUCING.md): every result of the base paper | [evidence index](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/evidence-index.md): every main result of the companion paper |

## Three kinds of result

A number in the companion paper comes from one of three places, and the examples say which:

* **executed in ZTES**: the run is a record that replays (the laboratories, the boundary records of
  the external services);
* **native**: ordinary code that checks its own certificates (the main TSP runs, the SAT searches);
* **native, with ZTES replay of a sample**: a bounded part executed again in ZTES and compared
  decision by decision ([tsp-replay](https://github.com/ztes-team/oee-heuristic-agents/blob/main/examples/tsp-replay/README.md),
  the four first-use prefixes of ksat-sym).

OEE Heuristic Agents installs ZTES Minimal as a package at the revision pinned in its
`requirements.txt`; the two together are the executable supplement of the papers.
