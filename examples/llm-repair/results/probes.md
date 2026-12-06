## Probe of where

| probe | arm | answers | sets | improved % | mean size | precision | base | improved % at 8-10 cities | completion tokens |
|---|---|---|---|---|---|---|---|---|---|
| where (laptop) | astra | 20 | 60 | 45 | 8.4 | 0.69 | 0.68 | 47 | 13695 |
| where (laptop) | deepseek-none | 40 | 120 | 34 | 6.7 | 0.67 | 0.68 | 51 | 2945 |
| where (laptop) | deepseek-think | 40 | 87 | 48 | 8.8 | 0.70 | 0.68 | 54 | 1071368 |
| where (laptop) | random | 40 | 120 | 28 | 6.4 | 0.70 | 0.68 | 39 | 0 |
| where (cloud) | astra | 20 | 60 | 38 | 8.4 | 0.68 | 0.68 | 37 | 13634 |
| where (cloud) | deepseek-none | 40 | 119 | 32 | 6.6 | 0.66 | 0.68 | 46 | 2943 |
| where (cloud) | deepseek-think | 40 | 78 | 42 | 8.4 | 0.77 | 0.68 | 52 | 1067294 |
| where (cloud) | random | 40 | 120 | 28 | 6.4 | 0.70 | 0.68 | 39 | 0 |
| consensus (cloud) | deepseek-none-modes | 320 | 942 | 31 | 6.6 | 0.68 | 0.68 | 46 | 23582 |

## Consensus of parallel calls

| set of m cities | consensus of 16 calls improves | a random set improves (mean of 8 draws) |
|---|---|---|
| 6 | 7/20 (35 %) | 18 % |
| 8 | 8/20 (40 %) | 26 % |
| 10 | 10/20 (50 %) | 40 % |

| calls naming the city | cities | out of place |
|---|---|---|
| 0-5 | 47 | 0.57 |
| 6-9 | 248 | 0.70 |
| 10-16 | 285 | 0.68 |
