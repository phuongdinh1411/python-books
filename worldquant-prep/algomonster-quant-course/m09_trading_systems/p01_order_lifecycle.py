"""Order Lifecycle State Machine.

Source: https://algo.monster/problems/quant_ps_order_lifecycle (C++ original)

Problem
-------
Track every order's state and the net position. Each command prints one line.

    NEW id B|S qty   -> PENDING                (ERROR id DUPLICATE_ID if id exists)
    ACK              PENDING -> ACKED
    REJECT           PENDING -> REJECTED                         (done)
    FILL id qty      ACKED/PARTIAL -> PARTIAL | FILLED
                     CANCEL_PENDING -> CANCEL_PENDING | FILLED (a fill racing a cancel)
    CANCEL_REQ       ACKED/PARTIAL -> CANCEL_PENDING
    CANCEL_ACK       CANCEL_PENDING -> CANCELLED                 (done)
    CANCEL_REJECT    CANCEL_PENDING -> PARTIAL if filled > 0, else ACKED
    STATUS id / OPEN / POSITION

Legal events print "id STATE filled/qty". Errors are checked in this order:
UNKNOWN_ORDER, then "ERROR id EVENT IN STATE", then OVERFILL. An error
changes nothing.

C++ -> Python
-------------
A transition table as a dict, `{(state, event): handler}`, is the idiomatic
Python state machine (Enum states would be the production refinement). The
domain point is language independent: an order is exposure until it reaches a
terminal state, and fills can race cancels.

Approach
--------
A legality table checked before any mutation. Every op is O(1); OPEN sorts
the ids of open orders.
"""

from __future__ import annotations

import sys

DONE = {"FILLED", "REJECTED", "CANCELLED"}
LEGAL = {
    "ACK": {"PENDING"},
    "REJECT": {"PENDING"},
    "FILL": {"ACKED", "PARTIAL", "CANCEL_PENDING"},
    "CANCEL_REQ": {"ACKED", "PARTIAL"},
    "CANCEL_ACK": {"CANCEL_PENDING"},
    "CANCEL_REJECT": {"CANCEL_PENDING"},
}


def process_commands(commands: list[str]) -> list[str]:
    orders: dict[int, list] = {}  # id -> [side, qty, filled, state]
    position = 0
    out: list[str] = []

    def line(oid: int) -> str:
        _, qty, filled, state = orders[oid]
        return f"{oid} {state} {filled}/{qty}"

    for cmd_line in commands:
        p = cmd_line.split()
        cmd = p[0]
        if cmd == "OPEN":
            ids = sorted(i for i, o in orders.items() if o[3] not in DONE)
            out.append("OPEN " + (" ".join(map(str, ids)) if ids else "NONE"))
            continue
        if cmd == "POSITION":
            out.append(f"POSITION {position}")
            continue
        oid = int(p[1])
        if cmd == "NEW":
            if oid in orders:
                out.append(f"ERROR {oid} DUPLICATE_ID")
            else:
                orders[oid] = [p[2], int(p[3]), 0, "PENDING"]
                out.append(line(oid))
            continue
        if oid not in orders:
            out.append(f"ERROR {oid} UNKNOWN_ORDER")
            continue
        o = orders[oid]
        if cmd == "STATUS":
            out.append(line(oid))
            continue
        if o[3] not in LEGAL[cmd]:
            out.append(f"ERROR {oid} {cmd} IN {o[3]}")
            continue
        if cmd == "ACK":
            o[3] = "ACKED"
        elif cmd == "REJECT":
            o[3] = "REJECTED"
        elif cmd == "FILL":
            q = int(p[2])
            if q > o[1] - o[2]:
                out.append(f"ERROR {oid} OVERFILL")
                continue
            o[2] += q
            position += q if o[0] == "B" else -q
            if o[2] == o[1]:
                o[3] = "FILLED"
            elif o[3] != "CANCEL_PENDING":
                o[3] = "PARTIAL"
        elif cmd == "CANCEL_REQ":
            o[3] = "CANCEL_PENDING"
        elif cmd == "CANCEL_ACK":
            o[3] = "CANCELLED"
        elif cmd == "CANCEL_REJECT":
            o[3] = "PARTIAL" if o[2] else "ACKED"
        out.append(line(oid))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """8
NEW 7 B 300
ACK 7
FILL 7 100
CANCEL_REQ 7
FILL 7 50
CANCEL_ACK 7
FILL 7 20
POSITION
"""
SAMPLE_OUT = """7 PENDING 0/300
7 ACKED 0/300
7 PARTIAL 100/300
7 CANCEL_PENDING 100/300
7 CANCEL_PENDING 150/300
7 CANCELLED 150/300
ERROR 7 FILL IN CANCELLED
POSITION 150
"""

EXTRA_CASES = [
    (
        "7\nNEW 1 S 10\nNEW 1 B 5\nSTATUS 9\nFILL 1 5\nACK 1\nFILL 1 11\nOPEN\n",
        "1 PENDING 0/10\nERROR 1 DUPLICATE_ID\nERROR 9 UNKNOWN_ORDER\nERROR 1 FILL IN PENDING\n"
        "1 ACKED 0/10\nERROR 1 OVERFILL\nOPEN 1\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
