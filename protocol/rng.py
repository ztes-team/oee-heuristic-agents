"""Counter-based random streams (protocol-common, C2).

A draw is the first 64 bits of SHA-256 over the compact JSON array [run seed, stream name, agent,
decision index, draw index], an integer 0 <= r < 2**64. A choice among candidates in increasing index with integer
weights returns the first candidate k with r * W < 2**64 * (w_1 + ... + w_k), W the sum of the
weights: the inverse of the cumulative distribution in integer arithmetic, the same on every
machine. The same r drives the decision at the same index in every arm and every recomputation.
"""
import hashlib
import json

SPAN = 1 << 64


def key(seed, stream, agent, decision, index=0):
    """The bytes hashed for one draw: the compact JSON array [seed, stream, agent, decision, index]
    in UTF-8, with no spaces, BOM or newline."""
    return json.dumps([int(seed), str(stream), agent, int(decision), int(index)],
                      separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def draw(seed, stream, agent, decision, index=0):
    """The integer r of one draw, 0 <= r < 2**64: the first eight bytes of SHA-256 of key(),
    big-endian."""
    return int.from_bytes(hashlib.sha256(key(seed, stream, agent, decision, index)).digest()[:8], "big")


def choose(r, weights):
    """Index of the candidate chosen by r among integer weights (all >= 0, sum > 0)."""
    if not 0 <= r < SPAN:
        raise ValueError("r out of range")
    total = 0
    for w in weights:
        if not isinstance(w, int) or w < 0:
            raise ValueError("weights must be non-negative integers")
        total += w
    if total <= 0:
        raise ValueError("weights sum to zero")
    target = r * total
    acc = 0
    for k, w in enumerate(weights):
        acc += w
        if target < SPAN * acc:
            return k
    raise AssertionError("unreachable: the cumulative weight reaches the total")


def uniform_index(r, m):
    """Index chosen by r among m candidates of equal weight."""
    return choose(r, [1] * m)
