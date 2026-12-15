# One decision, from the record to the paper

This page follows one decision of the cooperation study from the stored ZTES event to the sentence
of the paper that reports it: opening 1,851 of the round-robin run with seed 1, the first example
of Table 10 and of Section 6.4 (*A changed decision*). Terms are explained in the
[glossary](glossary.md); the calculus in the
[guided tour of ZTES Minimal](https://github.com/ztes-team/ztes-minimal/blob/main/docs/tour.md).

```
python -B examples/tsp-replay/show_decision.py RR-1-2000 1851
```

prints every number below from the record in
[`examples/tsp-replay/records`](../examples/tsp-replay/records), recomputes the four worlds and
replays the record up to the event (two seconds).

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
link after it. This is Axiom 0 at work (§2.1 of the paper): ω proposed the payload from the prefix of
1,852 events, τ judged it on that prefix, and the event was appended because τ was true.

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

Each excluded city carries the unit that excluded it and its premise, its **certificate**. G5d
removes city 3 because going there first would make city 18 late (the shortest path from 3 to 18
is 58); G4 removes 36 because 3 must precede it; G7 removes 27 when its bound reaches the
incumbent (585 is the sum of the bound terms). This is the **warrant rule** (Proposition 1): a unit
may exclude only with a certificate that the criterion checks at this prefix. Cities 18 and 27
pass the window and precedence rules; G7 is decided below, with and without the new reports.

## 4. Two cities report

```
reports published at this opening: [[18, [[27, 173]]], [25, [[18, 92], [27, 92]]]]
fresh reports (city, opening): [[18, 1851], [25, 1851]]
```

The round-robin policy asked cities 18 and 25 for their bound contributions. A report is the
cheapest arc by which the city can still be entered if the constructor goes to a given candidate
next. City 18 reports 173 for candidate 27; city 25 reports 92 for candidates 18 and 27. Both
reports are **fresh**: admitted since this constructor's previous decision and read here first. A
report is itself evidence of another lineage, published in the same record (cooperative use,
Definition 6).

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

The bound of a candidate is the cost of going to it plus, for every city still to enter, the best
known cost of entering it: the city's report where there is one, its cheapest incoming arc otherwise. Without the two reports city 27 is bounded by 3,577; city 18's report
raises it to 3,743, city 25's to 3,623, both together to 3,789, above the incumbent of 3,786. Only
then does G7 exclude 27. The **draw** is fixed (rule C2: the first eight bytes of SHA-256 over seed,
stream, constructor and decision), so the choice depends on the evidence alone: in the first three
worlds it falls on 27, in the fourth on 18. Neither report alone changes the choice, both together
do. That is a **joint change**, one of the 202 in the main study (§6.2, Table 11) and the first
row of Table 10.

## 6. What the replay shows, and what it does not

```
replay of the record through this event: OK
```

Replay (R2) re-derives every candidate from its prefix with the version in force and judges it
again. Here the criterion recomputes the transition and checks its invariants: the prefix and its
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
| cuts with certificates | §4.3, Proposition 1; units G4, G5d, G7 in Table 7 |
| reports from other lineages | §4.7, Definition 6 |
| the four worlds at a fixed state and draw | §6.4, Table 10 |
| the count of joint changes | §6.2, Table 11 (native) |
| decision replay in ZTES | §5.6 |
