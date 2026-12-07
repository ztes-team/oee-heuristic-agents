# The laboratories in brief

*One page per laboratory of release 1.0.3, in the order of the [README](../README.md#laboratories-release-103);
each ends with a link to its design, where the derivation and the measurements are.*

## vns: variable neighborhood search by cooperating searchers

Three searchers run VNS on fri26 (26 cities). A step is a shake in the k-th neighborhood, an
improving 2-opt move, or the certificate of a local optimum, and each is an admitted event: the
descent, the change of neighborhood and the rounds are not loops in a body, and k is read from the
record. The criterion admits any step of VNS, not only the one the strategy chose (D2).

In the plan the searchers cooperate synchronously: each shakes the incumbent of the round it has
finished and waits for it, so every lineage has the same history under every fair schedule of the
workers (Theorem K). Version 2 of the three searcher ontologies makes the cooperation asynchronous (the best
optimum certified so far, as it stands): the same criteria, and another valid course under each
schedule. These are the two classical forms of cooperative parallel VNS (replicated shaking, and
cooperation through a central memory); here the master process is replaced by a horizon. With seed
7 the incumbent goes 1,004, 985, 937, the last found by searcher 3 from a tour of searcher 1; over
forty seeds each form reaches the optimum in 22.

The 2-opt neighborhood is symmetric: the inverse of a shake is an improving move of the shaken tour,
and in about half of the rounds the descent takes it and certifies the very tour it shook (the
indicator `returns`: 14 of 30 with seed 7). Version 3 adapts VNS to the asymmetric space of
execution: the neighborhood of a tour is resolved against the record, and the descent does not take
a move to a tour the finished rounds have recorded while another improving move exists. The
criterion is unchanged, the history of every lineage is still the same under every fair schedule, and over forty seeds the
optimum is reached in 28 instead of 22. Version 4 with criterion v2 adds a certificate relative to
the record (every shorter neighbor is already recorded), an upper set of the prefix order: over
forty seeds the returns fall from about 15 per run to 2 in all, both shakes that cancelled, at
the same quality. The design, the derivation of the result and the
measurements are in [`examples/vns/DESIGN.md`](../examples/vns/DESIGN.md).

## vns-atsp: the same on an asymmetric instance

On ftv38 (39 cities) a tour and the same cycle read backwards have different lengths, so 2-opt,
which reverses a segment, does not fit. The neighborhood exchanges two adjacent segments, which
keeps the direction of every arc it does not cut; the abstractions, bindings, plan and criteria are
those of `vns`. With seed 2 the synchronous form stops at 1,547 (11 ‰ above the optimum) and the
asymmetric neighborhood reaches 1,532 (1 ‰), with 15 returns instead of 20. See
[`examples/vns-atsp/DESIGN.md`](../examples/vns-atsp/DESIGN.md).

## vns-tw: time windows, precedence and a recorded environment

On ftv38 every city gets a time window and ten pairs of cities a precedence. A city reached after
its window closes is late, and no change after it can repair that (False, an upper set of the
prefix order); a city visited before one it must follow is premature (Not Yet). Every step records
which of the two stops its tour, and the repair cuts before it. The travel times vary by scenario:
the boundary `world` records 20 seeds, `scenario` the travel times of each, once (the searchers read
them from the record), a tour must be on time in all but 2 of the scenarios, and
the boundary `audit` records one more seed for 1,000 scenarios the search never sees. The
deterministic optimum (3,415) is on time in 457 of these; the sample-average optimum (3,492) in all
20 scenarios of the world but only 898 of the audit, so the sample overstates the probability it
estimates. Over 20 seeds the asymmetric neighborhood (v3) reaches the sample-average optimum in 8
runs, v1 in 1. The algorithm, the schedule of the workers and the environment are three sources of
chance in one record: for the synchronous forms the share of the schedule is exactly 0, for the
asynchronous form it is measured. See [`examples/vns-tw/DESIGN.md`](../examples/vns-tw/DESIGN.md).

## vns-hk: the cities prove the incumbent optimal

The searchers of `vns` keep their tours; beside them, every city of fri26 is an abstraction with a
potential. In each round an abstraction `tree` records the minimum 1-tree under the potentials,
and its weight minus twice their sum is a lower bound on every tour. Each city then moves its own
potential, up if its degree in the tree was above 2, down if it was a leaf, by a step aimed at the
incumbent of the searchers. The criterion of a city admits any move in that direction, since every
potential gives a valid bound; that of the tree admits any minimum 1-tree. In round 18 the bound is
936.10, and the abstraction `proof` records that no tour is shorter than the incumbent, 937. Every
horizon is complete before it is read, so the 33 workers give the same history of every lineage
under every fair schedule (Theorem K). Aimed at the starting tour instead (ontology v2 of the cities, the same
criteria), the bound needs 330 rounds. See [`examples/vns-hk/DESIGN.md`](../examples/vns-hk/DESIGN.md).

## vns-adaptive: an agent changes the form of the search

In the other examples a form of the searchers is put in force by the experimenter, before the
searchers start. Here one more abstraction, `adapt`, decides after every round whether to change
it, from the returns the record holds since the current form came into force. Past a tolerance of
two its candidate carries the next form: first ontology v2 of the three searchers (the asymmetric
neighborhood, criteria unchanged), then criterion v2 and the ontology v3 bound to it (the
certificate relative to the record). Its criterion is the authority. It admits keeping the form at
any time, and the next form, carried exactly, only past the tolerance and on the returns the record
gives; it admits nothing else. With seed 7 the forms change from rounds 3 and 7, and the incumbent
reaches 937 in round 4. Over seeds 1–40 the agent ends shorter than its starting form in 7 seeds and
longer in 2, but not shorter than the best fixed form chosen in hindsight. The searchers wait for the
decision of each round, so a change is at the same position of every lineage under every fair schedule.
See [`examples/vns-adaptive/DESIGN.md`](../examples/vns-adaptive/DESIGN.md).

## CPTL as the exact reference case

The companion paper uses CPTL to connect structural inference, policy change and measured
execution cost; the base paper lists it in §8.9 and Table 8. A local proof rules out the greedy trial and supplies the evidence for
activating a new route ontology. The same two-state recurrence gives the optimum in the native and
ZTES runs. The [case study](../examples/cptl/DESIGN.md) gives the proof, replay commands and benchmark.

## sat4

The two-clause example of §7.1 of the base paper records a branch conflict,
checks a resolution proof from the original clauses, and reuses the derived clause during a governed
retry. The [design](../examples/sat4/DESIGN.md) gives the evidence for each decision, the expected SAT
witness and the replay commands.

## ksat: k-SAT as evolutive consensus

Every clause of a CNF formula is an abstraction, and its criterion is the authority over that
clause alone. The formula is then the composite criterion τ = τ₁ ∧ … ∧ τₘ of evolutive consensus in
the sense of the FUEE paper (Section 8; DOI 10.2298/FUEE2604723R,
[the article on the journal's site](https://casopisi.junis.ni.ac.rs/index.php/FUElectEnerg/article/view/14966)).

The search runs in rounds over the shared record:
- each clause reports the literal it forces or its conflict;
- `decide` branches;
- `learn` derives a clause by resolution and brings it in as a new abstraction, together with a
  new version of `round` that reads it;
- `adapt` changes the decision policy once, on the evidence of the conflicts.

A model is admitted only when every clause has voted for it, each vote an admission under its own
criterion. Otherwise the record ends in a resolution refutation, checked at every step and again by
replay. `scripts/ksat_system.py` writes the system of any DIMACS formula (the systems of
[PHP(4,3)](../examples/ksat/php43/DESIGN.md) and of [a random 3-CNF](../examples/ksat/random20/DESIGN.md)
are written by it), and the [design](../examples/ksat/DESIGN.md) gives the abstractions, the criteria
and the measurements.

## Forms by a governed change, in Python

The other forms are the same plan with a governed change of the three searchers before phase 3.
τ_root records the versions of a specification without gaps, so a form records the versions
before its own in the same change:

```python
from ztes.substrate.store import MemoryStore
from ztes.system import workers
from ztes.system.system import System

def form(*keys):
    govern = [f"search_{i}/{key}" for key in keys for i in (1, 2, 3)]
    return [{"phase": 1}, {"phase": 2}, {"govern": govern}, {"phase": 3}, {"kpi": True}]

asynchronous = form("ontology.v2")
asymmetric = form("ontology.v2", "ontology.v3")
relative = form("ontology.v2", "ontology.v3", "criterion.v2", "ontology.v4")     # vns only

System("examples/vns").run(MemoryStore(), plan=asymmetric)                     # under the agenda
workers.run(System("examples/vns"), MemoryStore(), plan=asynchronous)         # by workers: the course depends on the schedule
```
