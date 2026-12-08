# Analysis of tsp-anomaly and tsp-coop

Source: native; ZTES check: open.

## Confirmatory

| Hypothesis | Pairs or runs | Wins / losses / ties | p (Holm) | Verdict |
|---|---|---|---|---|
| H1 warrant | 1480 runs, 116848744427 certificates | invalid 0 | — | rejected |
| H2 Z3 vs Z2 | 60 | 52 / 8 / 0 | 1.562e-08 | supported |
| H3a Z4a vs Z3 | 60 | 31 / 29 / 0 | 0.8974 | no reliable difference at this budget |
| H3b Z4b vs Z3 | 60 | 30 / 4 / 26 | 1.233e-05 | supported |
| H5 negative control | 60 runs | lost the optimum in 39 | — | supported |
| H-W1 | 45 + 5 instances | rho -0.6229 | 2.44e-06 | supported |
| H-W2 250_vs_100 | 50 | 34 / 2 / 14 | 3.882e-08 | — |
| H-W2 250_vs_750 | 50 | 20 / 27 / 3 | 0.3817 | — |
| H-W2 (both) | | | | not supported |
| HC2 warrant (coop) | 76 runs | invalid 0 | — | supported |
| HC1 (coop) | 3800000 openings | 234 joint changes; 0.06158 per 1,000 (upper 95 % 0.07) | — | not decidable at this rate |
| coop secondary first_improvement, PR vs RR | 38 | 24 / 13 / 1 | 0.1977 | no reliable difference at this budget |
| coop secondary final_tour, PR vs RR | 38 | 23 / 14 / 1 | 0.1977 | no reliable difference at this budget |

## Described, by arm and half-width

| Arm, width | Runs | Median gap % | No tour | Reached optimum | KM median ops to optimum | Median primal integral |
|---|---|---|---|---|---|---|
| GVNS|250 | 30 | 0 | 0 | 30 | 10157 | 1.44e-05 |
| GVNS|750 | 30 | 0 | 0 | 30 | 196999 | 0.000129 |
| Z0|250 | 30 | — | 30 | 0 | — | 1 |
| Z0|750 | 30 | — | 30 | 0 | — | 1 |
| Z1-W|250 | 30 | — | 30 | 0 | — | 1 |
| Z1-W|750 | 30 | — | 30 | 0 | — | 1 |
| Z1|100 | 50 | 0 | 0 | 50 | 1482 | 7.44e-06 |
| Z1|150 | 50 | 0 | 0 | 50 | 5437 | 1.18e-05 |
| Z1|200 | 50 | 0 | 0 | 50 | 139104 | 3.66e-05 |
| Z1|250 | 50 | 0 | 0 | 44 | 16985283 | 0.00102 |
| Z1|300 | 50 | 0 | 0 | 26 | 85643241 | 0.00482 |
| Z1|350 | 50 | 1.06 | 0 | 3 | — | 0.0167 |
| Z1|400 | 50 | 1.9 | 0 | 0 | — | 0.0237 |
| Z1|500 | 50 | 5.01 | 0 | 0 | — | 0.0558 |
| Z1|750 | 50 | 15.2 | 0 | 0 | — | 0.143 |
| Z1|None | 50 | 132 | 0 | 0 | — | 0.576 |
| Z2|250 | 30 | 0 | 0 | 28 | 5745393 | 0.0018 |
| Z2|750 | 30 | 17.9 | 0 | 0 | — | 0.156 |
| Z3|250 | 30 | 0 | 0 | 30 | 759922 | 0.000183 |
| Z3|750 | 30 | 12.8 | 0 | 0 | — | 0.121 |
| Z4a|250 | 30 | 0 | 0 | 30 | 896847 | 0.000764 |
| Z4a|750 | 30 | 8.73 | 0 | 0 | — | 0.11 |
| Z4b|250 | 30 | 0 | 0 | 30 | 759922 | 0.000183 |
| Z4b|750 | 30 | 3.67 | 0 | 3 | — | 0.043 |
| Z4|100 | 50 | 0 | 0 | 50 | 1482 | 7.44e-06 |
| Z4|150 | 50 | 0 | 0 | 50 | 3419 | 1.18e-05 |
| Z4|200 | 50 | 0 | 0 | 50 | 38597 | 3.56e-05 |
| Z4|250 | 50 | 0 | 0 | 50 | 977056 | 0.00105 |
| Z4|300 | 50 | 0 | 0 | 50 | 1096517 | 0.000438 |
| Z4|350 | 50 | 0 | 1 | 49 | 2388274 | 0.00131 |
| Z4|400 | 50 | 0 | 0 | 46 | 4816797 | 0.00292 |
| Z4|500 | 50 | 0 | 0 | 36 | 8199639 | 0.0068 |
| Z4|750 | 50 | 5.15 | 0 | 7 | — | 0.0569 |
| Z4|None | 50 | 89.7 | 0 | 2 | — | 0.493 |
| Z5|250 | 30 | — | 30 | 0 | — | 1 |
| Z5|750 | 30 | 14.1 | 6 | 0 | — | 0.134 |
