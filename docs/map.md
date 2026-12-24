# Map of the work: five papers, three repositories

*The same page is in both repositories:
[ZTES Minimal](https://github.com/ztes-team/ztes-minimal/blob/main/docs/map.md) ·
[OEE Heuristic Agents](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/map.md).*

The OEE calculus says how a system runs: every step is a candidate that a proposer (ontology ω)
offers and a criterion τ judges on the record so far, and every admitted step is appended to one
record that can be checked again. **ZTES Minimal** executes the calculus. **OEE Heuristic Agents**
writes heuristic search in it and measures what that shows. **OEE History and Creation** executes
the ontology of history and creation: Seobe and the patterns of migration, the circle dance and
Aspasia's quadrangle.

```mermaid
flowchart LR
  subgraph papers [Papers]
    BP["Base paper<br/>the calculus: Axiom 0, R1, R2"]
    SY["Systems 2026<br/>the substrate"]
    FU["FUEE 2026<br/>evolutive consensus"]
    CP["Companion paper<br/>heuristic agents"]
    OH["Ontology paper<br/>history and creation"]
  end
  subgraph ztes [ZTES Minimal]
    Z0["Z₀ and the record<br/>admission, replay, workers"]
    LANG["specifications<br/>JSON + Python subset"]
    SVC["external services<br/>LLM, quantum, GPU"]
    ZEX["examples, experiments<br/>and registered studies X1–X4"]
  end
  subgraph oee [OEE Heuristic Agents]
    LAB["laboratories<br/>executed in ZTES"]
    PRE["prespecified experiments<br/>native, ZTES replay of a sample"]
    EXP["exploratory studies<br/>external proposals"]
    EV["evidence index<br/>data, command, output"]
  end
  subgraph ohc [OEE History and Creation]
    SEO["Seobe I–V<br/>executed in ZTES"]
    PAT["patterns and their studies<br/>Z1–Z5, S-A"]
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
  Z0 --> SEO
  SEO --> OH
  PAT --> OH
  ZEX --> OH
```

The companion paper [*Observable, Governable, Cooperative*](https://doi.org/10.5281/zenodo.25294588) is a Zenodo preprint.
Section and table numbers for that paper refer to the [16 December 2026 version](https://doi.org/10.5281/zenodo.25294589).
The ontology paper, *An Ontology of History and Creation for Evolutionary AI Systems*, is in
preparation; its Table 2 draws on the registered studies of ZTES Minimal.

## Repositories

| Repository | What it holds |
|---|---|
| [ZTES Minimal](https://github.com/ztes-team/ztes-minimal) | the substrate: Z₀, the record, R1 and R2; the examples, experiments and registered studies of the base paper |
| [OEE Heuristic Agents](https://github.com/ztes-team/oee-heuristic-agents) | heuristic systems and the experiments of the companion paper, on ZTES Minimal at a pinned revision |
| [OEE History and Creation](https://github.com/ztes-team/oee-history-creation) | Seobe, the executable instance of the ontology paper, with the patterns and their studies; called `seobe` until December 2026 |

`ztes-minimal` is the only repository named after the substrate; every application of the calculus
is named `oee-<domain>`. A renamed repository keeps its old address as a redirect. This page holds
the links between the repositories, so a change of name is made here.

## Where is what

| You want | ZTES Minimal | OEE Heuristic Agents | OEE History and Creation |
|---|---|---|---|
| the idea in one walk | [guided tour](https://github.com/ztes-team/ztes-minimal/blob/main/docs/tour.md): one invocation from proposal to admission | [one decision](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/one-decision.md): one cooperative choice from the record to the paper | [README](https://github.com/ztes-team/oee-history-creation#readme): Seobe I–V in one page |
| the terms | [glossary](https://github.com/ztes-team/ztes-minimal/blob/main/docs/glossary.md): record, abstraction, ω, τ, R1, R2 | [glossary](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/glossary.md): warrant, certificate, anomaly, fresh report, arms | [concepts](https://github.com/ztes-team/oee-history-creation/blob/main/theory/concepts.md): history, creation, the patterns |
| to write a system | [writing a system](https://github.com/ztes-team/ztes-minimal/blob/main/docs/writing-a-system.md) · [language reference](https://github.com/ztes-team/ztes-minimal/blob/main/docs/language.md) | the laboratories as examples, smallest first: [`vns`](https://github.com/ztes-team/oee-heuristic-agents/blob/main/examples/vns/DESIGN.md) | — |
| how the substrate works | [the substrate](https://github.com/ztes-team/ztes-minimal/blob/main/docs/substrate.md) · [distribution](https://github.com/ztes-team/ztes-minimal/blob/main/docs/distribution.md) | — | — |
| outside services | [external services](https://github.com/ztes-team/ztes-minimal/blob/main/docs/external-services.md): the boundary and its record | studies that use them: [`llm-repair`](https://github.com/ztes-team/oee-heuristic-agents/blob/main/examples/llm-repair/DESIGN.md) | — |
| where the data are | — | [DATA-AVAILABILITY.md](https://github.com/ztes-team/oee-heuristic-agents/blob/main/DATA-AVAILABILITY.md): every deposit of both repositories, its revision, license and limitations | [Online Resource 1](https://github.com/ztes-team/oee-history-creation/blob/main/online-resource-1/README.md): inputs, records and outputs of Seobe |
| to check a result | [REPRODUCING](https://github.com/ztes-team/ztes-minimal/blob/main/REPRODUCING.md): every result of the base paper | [evidence index](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/evidence-index.md): every main result of the companion paper | [two checkers](https://github.com/ztes-team/oee-history-creation/blob/main/online-resource-1/README.md): Tables 4 and 5 of the ontology paper |
| registered studies | [X1–X4](https://github.com/ztes-team/ztes-minimal/blob/main/experiments/README.md#registered-studies-x1x4): inheritance, passage, a lineage of successors, order evidence | [prespecified experiments](https://github.com/ztes-team/oee-heuristic-agents/blob/main/docs/evidence-index.md): every main result of the companion paper | [Z1–Z5, S-A](https://github.com/ztes-team/oee-history-creation/blob/main/experiments/README.md): the patterns of the ontology paper |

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
