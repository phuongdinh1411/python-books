"""Randomized checks against brute-force oracles, for the problems where a
simple oracle exists. Each problem has only one official sample, so these
catch what the sample can't.

    uv run pytest worldquant-prep/algomonster-quant-course -q
"""

from __future__ import annotations

import importlib.util
import itertools
import random
from datetime import UTC, datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).parent


def _load(rel: str):
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_large_numbers_match_python_ints() -> None:
    m = _load("m10_numbers_time/p02_large_number_arithmetic.py")
    rng = random.Random(1)
    for _ in range(300):
        a, b = sorted((rng.randrange(10 ** rng.randint(1, 60)) for _ in range(2)), reverse=True)
        assert m.compute("ADD", str(a), str(b)) == str(a + b)
        assert m.compute("SUB", str(a), str(b)) == str(a - b)
        assert m.compute("MUL", str(a), str(b)) == str(a * b)


def test_price_ticks_match_fractions() -> None:
    m = _load("m10_numbers_time/p01_price_ticks.py")
    rng = random.Random(2)
    for _ in range(200):
        tick = rng.choice(["0.01", "0.005", "0.25", "5", "0.000001", "0.05"])
        t = Fraction(tick)
        prices = [
            f"{rng.choice(['', '-'])}{rng.randint(0, 999)}.{rng.randint(0, 999999):06d}" for _ in range(5)
        ]
        cmds = [f"TICKS {p}" for p in prices] + [f"ROUND {p} NEAREST_EVEN" for p in prices]
        got = m.process_commands(tick, cmds)
        for i, p in enumerate(prices):
            q = Fraction(p) / t
            assert got[i] == (str(q.numerator) if q.denominator == 1 else "OFF_TICK")
            assert int(got[5 + i].split()[0]) == round(q)  # Python's round() is banker's


def test_sliding_window_percentiles_brute() -> None:
    m = _load("m08_debug_latency/p01_sliding_window_percentiles.py")
    rng = random.Random(3)
    for _ in range(100):
        w = rng.randint(1, 6)
        cmds, window, out = [], [], []  # window: list of [id, value], oldest first
        for _ in range(60):
            r = rng.random()
            if r < 0.4:
                ids = {i for i, _ in window}
                mid = rng.choice([x for x in range(10) if x not in ids] or [99])
                if mid == 99:
                    continue
                v = rng.randint(-5, 5)
                cmds.append(f"PUSH {mid} {v}")
                window.append([mid, v])
                if len(window) > w:
                    window.pop(0)
            elif r < 0.6:
                mid, v = rng.randrange(10), rng.randint(-5, 5)
                cmds.append(f"UPDATE {mid} {v}")
                for e in window:
                    if e[0] == mid:
                        e[1] = v
            elif r < 0.75:
                mid = rng.randrange(10)
                cmds.append(f"REMOVE {mid}")
                window = [e for e in window if e[0] != mid]
            else:
                p = rng.randint(0, 100)
                cmds.append(f"QUERY {p}")
                vals = sorted(v for _, v in window)
                out.append(str(vals[max(1, (p * len(vals) + 99) // 100) - 1]) if vals else "EMPTY")
        assert m.process_commands(w, cmds) == out


def test_hash_maps_behave_like_dict() -> None:
    chained = _load("m03_data_structures/p01_chained_hash_map.py")
    open_addr = _load("m03_data_structures/p02_open_addressing_map.py")
    rng = random.Random(4)
    for _ in range(100):
        cmds, ref, out = [], {}, []
        for _ in range(80):
            k = rng.randint(-20, 20)
            r = rng.random()
            if r < 0.5:
                v = rng.randint(-99, 99)
                cmds.append(f"PUT {k} {v}")
                ref[k] = v
            elif r < 0.75:
                cmds.append(f"GET {k}")
                out.append(str(ref.get(k, "NOT_FOUND")))
            else:
                cmds.append(f"REMOVE {k}")
                ref.pop(k, None)
        assert chained.process_commands(rng.randint(1, 5), cmds) == out
        assert open_addr.process_commands(rng.choice([1, 2, 4, 8]), cmds) == out


def test_timestamps_match_datetime() -> None:
    m = _load("m10_numbers_time/p05_timestamp_normalizer.py")
    rng = random.Random(5)
    epoch = datetime(1970, 1, 1, tzinfo=UTC)
    for _ in range(300):
        dt = datetime(1900, 1, 1, tzinfo=UTC) + timedelta(seconds=rng.randrange(300 * 365 * 86400))
        if dt.year > 2199:
            continue
        off = rng.randint(-23 * 60, 23 * 60)
        local = dt + timedelta(minutes=off)
        sign = "+" if off >= 0 else "-"
        stamp = local.strftime("%Y-%m-%dT%H:%M:%S") + f".123{sign}{abs(off) // 60:02d}:{abs(off) % 60:02d}"
        expected = int((dt - epoch).total_seconds()) * 10**9 + 123_000_000
        assert m.parse_stamp(stamp) == expected


def test_shortest_cycle_brute() -> None:
    m = _load("m04_threads/p02_deadlock_detector.py")
    rng = random.Random(6)
    names = ["A", "B", "C", "D", "E"]
    for _ in range(200):
        edges = {(a, b) for a in names for b in names if a != b and rng.random() < 0.25}
        adj: dict[str, set[str]] = {}
        for a, b in edges:
            adj.setdefault(a, set()).add(b)
        best = None
        for k in range(2, len(names) + 1):
            for perm in itertools.permutations(names, k):
                if perm[0] != min(perm):
                    continue
                if all((perm[i], perm[(i + 1) % k]) in edges for i in range(k)):
                    if best is None or (len(perm), list(perm)) < (len(best), list(best)):
                        best = perm
            if best:
                break
        got = m._shortest_cycle(names, adj)
        assert (got and tuple(got)) == (best and tuple(best)), (edges, got, best)


def test_order_book_brute() -> None:
    m = _load("m09_trading_systems/p02_limit_order_book.py")
    rng = random.Random(7)
    for _ in range(150):
        cmds, out, resting = [], [], []  # resting: [id, side, price, qty], in arrival order
        for oid in range(1, 40):
            r = rng.random()
            if r < 0.15 and resting:
                victim = rng.choice(resting)[0]
                cmds.append(f"CANCEL {victim}")
                resting = [o for o in resting if o[0] != victim]
                continue
            if r < 0.25:
                cmds.append("BOOK")
                line = []
                for side, pick in (("B", max), ("S", min)):
                    ps = [o[2] for o in resting if o[1] == side]
                    if ps:
                        bp = pick(ps)
                        line.append(f"{bp} {sum(o[3] for o in resting if o[1] == side and o[2] == bp)}")
                    else:
                        line.append("NONE 0")
                out.append("BOOK " + " ".join(line))
                continue
            side, price, qty = rng.choice("BS"), rng.randint(95, 105), rng.randint(1, 5)
            cmds.append(f"NEW {oid} {side} {price} {qty}")
            while qty:
                opp = [
                    o for o in resting if o[1] != side and (o[2] <= price if side == "B" else o[2] >= price)
                ]
                if not opp:
                    break
                bp = (min if side == "B" else max)(o[2] for o in opp)
                o = next(o for o in resting if o[1] != side and o[2] == bp)
                f = min(qty, o[3])
                out.append(f"TRADE {oid if side == 'B' else o[0]} {o[0] if side == 'B' else oid} {bp} {f}")
                o[3] -= f
                qty -= f
                resting = [x for x in resting if x[3] > 0]
            if qty:
                resting.append([oid, side, price, qty])
        assert m.process_commands(cmds) == out
