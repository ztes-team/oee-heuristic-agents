# One decision, from the record to the paper

This page follows one decision of the cooperation study from the stored ZTES event to the sentence
of the paper that reports it: opening 1,851 of the round-robin run with seed 1, the first example
of Table 10 and of Section 6.4. See the [glossary](glossary.md) and the
[guided tour of ZTES Minimal](https://github.com/ztes-team/ztes-minimal/blob/main/docs/tour.md).

```
python -B examples/tsp-replay/show_decision.py RR-1-2000 1851
```

The command reads the event from the [archive](../examples/tsp-replay/records), recomputes
the four choices and replays the record through this event.

## 1. The record and the event

The record `RR-1-2000` has 2,003 events. Event 0 is genesis. Events 1 and 2 admit the two
specifications of the one abstraction, `decision`: its criterion τ and its ontology ω. Every later
event is one opening of the constructors: event 1,853 is opening 1,851.

```
record RR-1-2000: 2003 events; opening 1851 is event 1853
  ontology  a23bcfd97bd2…  (event 2, decision/ontology.v1, proposes)
  criterion 1ead516fd559…  (event 1, decision/criterion.v1, admits)
  prev      b5587c340b31…  (address of event 1852)
```

The coordinate names the versions in force (by the addresses of their specifications) and the
address of the event before it, so the record is a chain: a changed or missing event breaks every
link after it. This is Axiom 0 (§2.1). The proposal and judgment both used the prefix through event 1,852
(1,853 events counting genesis). The criterion accepted the candidate, so event 1,853 was appended.

## 2. The state the constructor is in

```
constructor 2, its decision 617, attempt 69
prefix of 32 cities, ending at 2: length 3103, service time 3987
incumbent 3786
```

Three constructors take serial turns (§5.3); this is the 617th decision of constructor 2. Its
partial tour has visited 32 of the 39 cities of ftv38. The best complete tour known, the
**incumbent**, costs 3,786.

## 3. Rules exclude, and say why

```
cuts (city, unit, premise):
    3 G5d  [18, 58]
   10 G5d  [18, 105]
   25 G5d  [18, 197]
   35 G5d  [10, 186]
   36 G4   [3, 36]
   27 G7   585
candidates after the rule checks: [18, 27]
```

The recorded cuts identify each rule and its evidence. G5d removes city 3 because going
there first would make city 18 late. G4 removes 36 because 3 must precede it. Cities 18
and 27 remain after these checks. With both reports, G7 also excludes 27 (see below).
To certify each cut, the criterion in force at the proposal prefix must check the
evidence with a sound test for the stated goal and scope (Proposition 4.3).

## 4. Two cities report

```
reports published at this opening: [[18, [[27, 173]]], [25, [[18, 92], [27, 92]]]]
fresh reports (city, opening): [[18, 1851], [25, 1851]]
```

The round-robin policy asked cities 18 and 25 for their bound contributions. For each
relevant candidate, the report gives the minimum cost of entering the reporting city
if that candidate is visited next. City 18 reports 173 for candidate 27; city 25 reports 92 for candidates 18 and 27. Both
reports are **fresh**. They arrived after this constructor’s previous decision, are
first read here and tighten a relevant bound. The native procedure distinguishes two
city agents. In the ZTES reproduction, event 1,853 of the single `decision` lineage
contains both reports and the choice. The four-way test measures their joint effect
on one decision (§6.4). On fri26, events 683 and 926 are separately
admitted in distinct lineages and together justify the optimality verdict at event
927 (§4.7, Definition 4.9).

At other openings, a fresh report may have been published on an intervening turn.
The [display examples](../examples/tsp-replay/README.md#inspecting-individual-openings)
also cover earlier publications and more than two fresh reports.

## 5. The four-way test

```
draw r = 11910859836314732410  (index = r · |eligible| >> 64)
world            bound(18) bound(27)   eligible   choice
neither report        3645      3577   [18, 27]   27
only 18               3645      3743   [18, 27]   27
only 25               3691      3623   [18, 27]   27
both reports          3691      3789   [18]       18
recorded choice 18; joint change: True
```

The bound includes the prefix cost, the arc to the candidate, and the best available
incoming cost for each remaining city and the return to the depot. Each term uses the
visible report when available and the static minimum otherwise. Without the reports, the bound for city 27 is 3,577.
City 18’s report
raises it to 3,743, city 25's to 3,623, both together to 3,789, above the incumbent of 3,786. Only
then does G7 exclude 27. The **draw** is fixed across the four evaluations. Rule C2 takes the first
eight bytes of the SHA-256 digest of the compact JSON array
`[1,"construct",2,617,0]` (seed, stream, constructor, decision, draw index) as a
big-endian unsigned integer. With neither report and with each alone the choice is 27.
Together the reports exclude 27 and change the choice to 18. This is the first
row of Table 10 and one of the [202 native joint changes](../examples/tsp-coop/README.md)
(§6.2.3, Table 11).

## 6. What the replay shows, and what it does not

```
replay of the record through this event: OK
```

Verification replay (R2) rechecks the stored candidate at its original prefix under
the criterion then in force. Full replay here also regenerates each candidate with
the active ontology. The criterion recomputes the transition and checks the prefix and its
cost, the incumbent, each G6 dominance and the choice among the eligible cities. The criterion
shares the transition code with the ontology, so replay shows that the record is the run of these
specifications; that it is the run of the native study is shown separately, by comparing every
event with the native engine run again from the same inputs
([tsp-replay](../examples/tsp-replay/README.md), §5.6). Replay does not show that the incumbent is
optimal, nor does it extend to the full native runs, whose 202 joint changes remain native counts.

## Where this is in the paper

| Here | Paper |
|---|---|
| ω proposes, τ admits, the chain of events | §2.1, Axiom 0 |
| cuts with certificates | §4.3, Proposition 4.3; units G4, G5d, G7 in Table 7 |
| both reports and the choice in one event | §6.4 |
| separately admitted premises on fri26 | §4.7, Definition 4.9 |
| the four worlds at a fixed state and draw | §6.4, Table 10 |
| the count of joint changes | §6.2, Table 11 (native) |
| decision replay in ZTES | §5.6 |
