"""Executes every code block in max-subarray-variants.md and checks it against brute force.

The cheatsheet is prose, so its code would otherwise go untested. Blocks that need
`sortedcontainers` are skipped when it isn't installed.
"""

import importlib.util
import pathlib
import random
import re

import pytest

GUIDE = pathlib.Path(__file__).with_name("max-subarray-variants.md")
HAS_SORTED = importlib.util.find_spec("sortedcontainers") is not None


def _load() -> dict:
    ns: dict = {}
    for block in re.findall(r"```python\n(.*?)```", GUIDE.read_text(), re.S):
        if "sortedcontainers" in block and not HAS_SORTED:
            continue
        exec(block, ns)
    return ns


NS = _load()


def _subarrays(a):
    return [a[i:j] for i in range(len(a)) for j in range(i + 1, len(a) + 1)]


def _cases(n_cases=400, lo=-3, hi=3, max_len=7, seed=0):
    rng = random.Random(seed)
    return [[rng.randint(lo, hi) for _ in range(rng.randint(1, max_len))] for _ in range(n_cases)]


def test_classic():
    for a in _cases():
        assert NS["max_subarray"](a) == max(map(sum, _subarrays(a)))


def test_circular():
    for a in _cases():
        n = len(a)
        rotations = [a[i:] + a[:i] for i in range(n)]
        # a circular subarray is a contiguous run of some rotation, of length 1..n
        brute = max(sum(r[:k]) for r in rotations for k in range(1, n + 1))
        assert NS["max_circular"](a) == brute, a


def test_product():
    for a in _cases():
        brute = max(eval("*".join(map(str, s))) for s in _subarrays(a))
        assert NS["max_product"](a) == brute, a


def test_non_adjacent():
    from itertools import combinations, pairwise
    for a in _cases(max_len=6):
        n = len(a)
        brute = max(
            [0] + [sum(a[i] for i in c) for k in range(1, n + 1) for c in combinations(range(n), k)
                   if all(j - i > 1 for i, j in pairwise(c))]
        )
        assert NS["max_non_adjacent"](a) == brute, a


def test_one_deletion():
    for a in _cases():
        brute = max(
            max(sum(s) for s in _subarrays(a)),
            max([sum(s) - min(s) for s in _subarrays(a) if len(s) > 1], default=float("-inf")),
        )
        assert NS["max_with_deletion"](a) == brute, a


def test_exactly_k():
    for a in _cases():
        for k in range(1, len(a) + 1):
            assert NS["max_sum_k"](a, k) == max(sum(a[i:i + k]) for i in range(len(a) - k + 1))


@pytest.mark.skipif(not HAS_SORTED, reason="needs sortedcontainers")
def test_sum_at_most_k():
    for a in _cases():
        for k in range(-3, 4):
            sums = [sum(s) for s in _subarrays(a) if sum(s) <= k]
            assert NS["max_sum_no_more_than_k"](a, k) == max(sums, default=float("-inf"))


@pytest.mark.skipif(not HAS_SORTED, reason="needs sortedcontainers")
def test_mod_m():
    for a in _cases(lo=0, hi=9):
        for m in range(1, 7):
            assert NS["max_sum_mod_m"](a, m) == max(sum(s) % m for s in _subarrays(a))


def test_2d():
    rng = random.Random(1)
    for _ in range(100):
        r, c = rng.randint(1, 4), rng.randint(1, 4)
        g = [[rng.randint(-3, 3) for _ in range(c)] for _ in range(r)]
        brute = max(
            sum(g[i][j] for i in range(t, b + 1) for j in range(lft, rgt + 1))
            for t in range(r) for b in range(t, r) for lft in range(c) for rgt in range(lft, c)
        )
        assert NS["max_sum_2d"](g) == brute


def test_count_max():
    for a in [[0, 0], [1, -1, 1], *_cases()]:
        sums = [sum(s) for s in _subarrays(a)]
        assert NS["count_max_subarrays"](a) == sums.count(max(sums)), a
