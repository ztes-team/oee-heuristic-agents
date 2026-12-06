# A series of 30 cities

Twenty instances of the generator of the instances of `llm-organize` in ZTES Minimal
(`instance(seed, 30, 100, 300, 4)`: the same family as its n30-s6 and n30-s13), seeds 101 to 153: the first twenty whose greedy tour is feasible,
whose optimum HiGHS proves within 300 s, and at which the local search of ZTES alone stops at least
2 % above that optimum (`ztes_local`). The reference is read by `live.py` of ZTES Minimal and by `analysis.py`
only, never by a specification.
