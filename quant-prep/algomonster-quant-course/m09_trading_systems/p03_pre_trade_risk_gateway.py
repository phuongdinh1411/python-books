"""Pre-Trade Risk Gateway.

Source: https://algo.monster/problems/quant_ps_pre_trade_risk_gateway (C++ original)

Problem
-------
Run the checks in order and print `ACCEPT id` or `REJECT id REASON` (the
first failing check). Input: max_order_qty, collar_ticks, position_limit,
bucket_capacity, refill_interval, command count, commands (each starts with
a time t in microseconds).

    1 SIZE      qty > max_order_qty
    2 COLLAR    |price - ref[symbol]| > collar_ticks
    3 POSITION  buy:  pos + open_buy + qty  >  limit
                sell: pos - open_sell - qty < -limit   (open buys and sells don't net)
    4 THROTTLE  the token bucket is empty (it starts full; +1 token at every
                multiple of refill_interval, capped at the capacity; only
                accepted orders spend one)

Other commands: REF symbol price, FILL id qty (moves the position and lowers
the open quantity), CANCEL id (drops the open remainder),
POS symbol -> "POS symbol position open_buy open_sell".

C++ -> Python
-------------
The C++ framing is "these checks run inline on the hot path, so they must be
O(1) and allocation free". A Python gateway applies the same logic. The
token bucket here is integer-only and lazy: compute the tokens earned since
the last check with integer division instead of running a timer, which is
the standard rate-limiter implementation (also used by aiolimiter and
similar libraries).

Approach
--------
Per symbol: [position, open_buy, open_sell]. Per order: [symbol, side, open].
The bucket is refreshed lazily from t // refill_interval. Every op is O(1).
"""

from __future__ import annotations

import sys


def process_commands(max_qty, collar, pos_limit, capacity, refill, commands) -> list[str]:
    ref: dict[str, int] = {}
    risk: dict[str, list[int]] = {}
    orders: dict[str, list] = {}
    tokens, last_k = capacity, 0
    out: list[str] = []
    for line in commands:
        p = line.split()
        t, cmd = int(p[0]), p[1]
        if cmd == "REF":
            ref[p[2]] = int(p[3])
        elif cmd == "NEW":
            oid, sym, side, price, qty = p[2], p[3], p[4], int(p[5]), int(p[6])
            k = t // refill  # refills that have arrived by time t
            tokens, last_k = min(capacity, tokens + (k - last_k)), k
            r = risk.setdefault(sym, [0, 0, 0])
            if qty > max_qty:
                reason = "SIZE"
            elif sym not in ref or abs(price - ref[sym]) > collar:  # no reference: fail closed
                reason = "COLLAR"
            elif (side == "B" and r[0] + r[1] + qty > pos_limit) or (
                side == "S" and r[0] - r[2] - qty < -pos_limit
            ):
                reason = "POSITION"
            elif tokens == 0:
                reason = "THROTTLE"
            else:
                reason = None
            if reason:
                out.append(f"REJECT {oid} {reason}")
                continue
            tokens -= 1
            r[1 if side == "B" else 2] += qty
            orders[oid] = [sym, side, qty]
            out.append(f"ACCEPT {oid}")
        elif cmd == "FILL":
            sym, side, _ = orders[p[2]]
            q = int(p[3])
            orders[p[2]][2] -= q
            r = risk[sym]
            if side == "B":
                r[0] += q
                r[1] -= q
            else:
                r[0] -= q
                r[2] -= q
        elif cmd == "CANCEL":
            o = orders.get(p[2])
            if o and o[2] > 0:
                risk[o[0]][1 if o[1] == "B" else 2] -= o[2]
                o[2] = 0
        elif cmd == "POS":
            r = risk.get(p[2], [0, 0, 0])
            out.append(f"POS {p[2]} {r[0]} {r[1]} {r[2]}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    vals = [int(x) for x in lines[:5]]
    n = int(lines[5])
    return "".join(x + "\n" for x in process_commands(*vals, lines[6 : 6 + n]))


SAMPLE_IN = """1000
100
1000000000
1000
1
9
0 REF AAPL 19011
0 REF MSFT 41250
1 NEW 1 AAPL B 19200 5000
2 NEW 2 MSFT S 41250 300
3 NEW 3 AAPL B 19200 300
4 REF AAPL 19150
5 NEW 4 AAPL B 19200 300
6 NEW 5 MSFT B 19200 300
7 NEW 6 AAPL S 19011 300
"""
SAMPLE_OUT = """REJECT 1 SIZE
ACCEPT 2
REJECT 3 COLLAR
ACCEPT 4
REJECT 5 COLLAR
REJECT 6 COLLAR
"""

# Own case: position limit 100 with open orders; bucket of 1 refilled every 10us.
EXTRA_CASES = [
    (
        "1000\n10\n100\n1\n10\n7\n0 REF A 50\n1 NEW 1 A B 50 60\n2 NEW 2 A B 50 30\n"
        "10 NEW 3 A B 50 50\n11 CANCEL 1\n20 NEW 4 A B 50 50\n21 POS A\n",
        "ACCEPT 1\nREJECT 2 THROTTLE\nREJECT 3 POSITION\nACCEPT 4\nPOS A 0 50 0\n",
    ),
    # Review regression: no REF for the symbol fails closed.
    ('1000\n10\n100\n1\n10\n1\n0 NEW 1 Z B 50 1\n', 'REJECT 1 COLLAR\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
