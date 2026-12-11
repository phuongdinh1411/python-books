"""Profile Aggregator (self vs total time, the call tree, and a diff).

Source: https://algo.monster/problems/quant_ps_profile_aggregator (C++ original)

Problem
-------
Input lines are folded stacks ("f1;f2;...;fn count") or queries. Shares are
in tenths of a percent: tenths = (2000*x + T) // (2*T), printed as "12.5%".

    TOP k       "TOP k samples=T", then "name self self% total total%" ordered
                by (-self, -total, name). A recursive frame counts once
                toward its total
    TREE p      "TREE p samples=T", then the preorder prefix tree; children
                sorted by (-total, name); a node at depth d is prefixed with
                2*d dots; a node whose total share is < p is pruned with its
                subtree. Line: "{dots}name total total% self"
    BASELINE    "BASELINE samples=T", then start an empty profile
    DIFF p      "DIFF p before=B after=T", then functions whose |self-share
                change| >= p, ordered by (-|change|, name):
                "name bself bshare aself ashare +x.y%|-x.y%"

C++ -> Python
-------------
This is what `py-spy record --format raw`, `perf script | stackcollapse` and
flame graphs consume. cProfile's `tottime`/`cumtime` are exactly self/total
(cumtime also counts each recursive frame once). `pstats` gives the TOP view
and speedscope or snakeviz give the TREE view.

Approach
--------
Per profile: a Counter of whole stacks. TOP and DIFF fold that into per-name
self/total. TREE builds a trie of prefixes on demand.
"""

from __future__ import annotations

import sys
from collections import Counter


def _share(x: int, total: int) -> int:
    return (2000 * x + total) // (2 * total) if total else 0


def _fmt(tenths: int) -> str:
    return f"{tenths // 10}.{tenths % 10}%"


def _flat(stacks: Counter) -> tuple[dict[str, int], dict[str, int]]:
    self_c: dict[str, int] = {}
    total_c: dict[str, int] = {}
    for stack, c in stacks.items():
        self_c[stack[-1]] = self_c.get(stack[-1], 0) + c
        for f in set(stack):
            total_c[f] = total_c.get(f, 0) + c
            self_c.setdefault(f, 0)
    return self_c, total_c


def _walk(level: dict, depth: int, T: int, pmin: int, out: list[str]) -> None:
    """Preorder; children by (-total, name); prune a subtree below pmin tenths."""
    for name in sorted(level, key=lambda n: (-level[n][0], n)):
        total, self_, kids = level[name]
        sh = _share(total, T)
        if sh < pmin:
            continue
        out.append(f"{'..' * depth}{name} {total} {_fmt(sh)} {self_}")
        _walk(kids, depth + 1, T, pmin, out)


def process_commands(commands: list[str]) -> list[str]:
    cur: Counter = Counter()
    base: Counter | None = None
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "TOP":
            k = int(p[1])
            T = sum(cur.values())
            out.append(f"TOP {k} samples={T}")
            s, t = _flat(cur)
            for f in sorted(s, key=lambda f: (-s[f], -t[f], f))[:k]:
                out.append(f"{f} {s[f]} {_fmt(_share(s[f], T))} {t[f]} {_fmt(_share(t[f], T))}")
        elif p[0] == "TREE":
            pmin = int(p[1])
            T = sum(cur.values())
            out.append(f"TREE {pmin} samples={T}")
            root: dict = {}  # name -> [total, self, children]
            for stack, c in cur.items():
                level = root
                for i, f in enumerate(stack):
                    node = level.setdefault(f, [0, 0, {}])
                    node[0] += c
                    if i == len(stack) - 1:
                        node[1] += c
                    level = node[2]

            _walk(root, 0, T, pmin, out)
        elif p[0] == "BASELINE":
            out.append(f"BASELINE samples={sum(cur.values())}")
            base, cur = cur, Counter()
        elif p[0] == "DIFF":
            pmin = int(p[1])
            B, T = sum(base.values()), sum(cur.values())
            out.append(f"DIFF {pmin} before={B} after={T}")
            bs, _ = _flat(base)
            as_, _ = _flat(cur)
            rows = []
            for f in set(bs) | set(as_):
                b, a = bs.get(f, 0), as_.get(f, 0)
                bsh, ash = _share(b, B), _share(a, T)
                ch = ash - bsh
                if abs(ch) >= pmin:
                    rows.append((-abs(ch), f, b, bsh, a, ash, ch))
            for _, f, b, bsh, a, ash, ch in sorted(rows):
                out.append(f"{f} {b} {_fmt(bsh)} {a} {_fmt(ash)} {'+' if ch > 0 else '-'}{_fmt(abs(ch))}")
        else:
            stack_s, count = line.rsplit(" ", 1)
            cur[tuple(stack_s.split(";"))] += int(count)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """9
TOP 3
handle_update;parse_message;memcpy 31
handle_update;parse_message 7
handle_update;book.apply;unordered_map::find 29
handle_update;book.apply;vector::push_back 12
handle_update;book.apply 3
handle_update;strategy.on_update 15
handle_update 3
TOP 7
"""
SAMPLE_OUT = """TOP 3 samples=0
TOP 7 samples=100
memcpy 31 31.0% 31 31.0%
unordered_map::find 29 29.0% 29 29.0%
strategy.on_update 15 15.0% 15 15.0%
vector::push_back 12 12.0% 12 12.0%
parse_message 7 7.0% 38 38.0%
handle_update 3 3.0% 100 100.0%
book.apply 3 3.0% 44 44.0%
"""

# Own case: TREE prunes below 20.0%, then a diff after the fix (b drops).
EXTRA_CASES = [
    (
        "9\nmain;a 6\nmain;b 3\nmain;c 1\nTREE 200\nBASELINE\nmain;a 6\nmain;b 1\nmain;c 1\nDIFF 50\n",
        "TREE 200 samples=10\nmain 10 100.0% 0\n..a 6 60.0% 6\n..b 3 30.0% 3\n"
        "BASELINE samples=10\nDIFF 50 before=10 after=8\n"
        "b 3 30.0% 1 12.5% -17.5%\na 6 60.0% 6 75.0% +15.0%\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
