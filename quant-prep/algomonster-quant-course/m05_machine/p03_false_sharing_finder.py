"""False Sharing Finder.

Source: https://algo.monster/problems/quant_ps_false_sharing_finder (C++ original)

Problem
-------
Lay out a struct (the x86-64 rules, plus optional `alignas(64)` per field),
record which threads read or write each field, and report the coherence
invalidations per 64-byte line:

    STRUCT S k + k field lines, then "thread READS|WRITES field" lines
    SHARING   "struct S size N lines K", then "line L TRUE|FALSE A f B" for
              each line L, field f on L, writer A of f, and other user B of
              any field on L (TRUE if B uses f itself). Or "no sharing"
    PAD       regroup: cold fields (never written) form one group; written
              fields group by their exact set of users; groups are ordered by
              their first field. Each group's first field gets alignas(64).
              Prints "padded S size N added D" and "group f@off ...".
              The new layout replaces the old one, and the accesses are kept
    COUNTERS n size start
              per-thread counters: "line L elements a-b" for every line
              holding 2+ counters (or "no sharing"), then
              "padded stride P added D" (P = size rounded up to 64,
              D = n*(P - size))

Threads are ordered by first appearance and fields by declaration order.

C++ -> Python
-------------
Pure Python objects are scattered on the heap, so false sharing is mostly a
NumPy / shared-memory / multiprocessing concern. Per-worker counters in one
`np.zeros(n)` array written by different processes through `shared_memory`
will bounce lines. Fix it by striding them 64 bytes apart (8 float64 values)
or by giving each worker its own buffer. Free-threaded CPython (3.13t)
makes this relevant for plain objects too.

Approach
--------
Compute offsets, map each line to its fields, then enumerate findings in the
required order. Sizes are tiny (32 fields, 8 threads).
"""

from __future__ import annotations

import sys

SIZES = {
    "bool": 1, "char": 1, "int8_t": 1, "uint8_t": 1, "int16_t": 2, "uint16_t": 2,
    "int32_t": 4, "uint32_t": 4, "float": 4, "int64_t": 8, "uint64_t": 8, "double": 8,
}  # fmt: skip


def _layout(fields):
    """fields: [name, size, natural_align, aligned64] -> (offsets, sizeof)"""
    off, max_align, offs = 0, 1, []
    for _, size, nat, a64 in fields:
        a = 64 if a64 else nat
        off = (off + a - 1) // a * a
        offs.append(off)
        off += size
        max_align = max(max_align, a)
    return offs, (off + max_align - 1) // max_align * max_align


def process_commands(commands: list[str]) -> list[str]:
    out: list[str] = []
    name = ""
    fields: list[list] = []
    reads: dict[str, set[str]] = {}
    writes: dict[str, set[str]] = {}
    threads: list[str] = []
    i = 0
    while i < len(commands):
        p = commands[i].split()
        i += 1
        if p[0] == "STRUCT":
            name, k = p[1], int(p[2])
            fields, reads, writes, threads = [], {}, {}, []
            for j in range(k):
                fp = commands[i + j].split()
                a64 = fp[0] == "alignas(64)"
                if a64:
                    fp = fp[1:]
                typ, fname = fp
                size = SIZES[typ]
                if "[" in fname:
                    size *= int(fname[fname.index("[") + 1 : -1])
                    fname = fname[: fname.index("[")]
                fields.append([fname, size, SIZES[typ], a64])
            i += k
        elif p[0] == "SHARING":
            offs, sizeof = _layout(fields)
            nlines = (sizeof + 63) // 64
            out.append(f"struct {name} size {sizeof} lines {nlines}")
            on_line: list[list[int]] = [[] for _ in range(nlines)]
            for fi, (f, size, _, _) in enumerate(fields):
                for L in range(offs[fi] // 64, (offs[fi] + size - 1) // 64 + 1):
                    on_line[L].append(fi)
            found = False
            for L in range(nlines):
                users_on_line = set()
                for fi in on_line[L]:
                    f = fields[fi][0]
                    users_on_line |= reads.get(f, set()) | writes.get(f, set())
                for fi in on_line[L]:
                    f = fields[fi][0]
                    f_users = reads.get(f, set()) | writes.get(f, set())
                    for a in threads:
                        if a not in writes.get(f, ()):
                            continue
                        for b in threads:
                            if b != a and b in users_on_line:
                                kind = "TRUE" if b in f_users else "FALSE"
                                out.append(f"line {L} {kind} {a} {f} {b}")
                                found = True
            if not found:
                out.append("no sharing")
        elif p[0] == "PAD":
            _, old_size = _layout(fields)
            groups: dict[object, list[list]] = {}
            for f in fields:
                fname = f[0]
                if writes.get(fname):
                    key = frozenset(reads.get(fname, set()) | writes[fname])
                else:
                    key = "cold"
                groups.setdefault(key, []).append(f)
            fields = []
            for g in groups.values():  # dict order = order of each group's first field
                for j, f in enumerate(g):
                    fields.append([f[0], f[1], f[2], j == 0])
            offs, sizeof = _layout(fields)
            out.append(f"padded {name} size {sizeof} added {sizeof - old_size}")
            pos = 0
            for g in groups.values():
                items = [f"{f[0]}@{offs[pos + j]}" for j, f in enumerate(g)]
                pos += len(g)
                out.append("group " + " ".join(items))
        elif p[0] == "COUNTERS":
            n, size, start = int(p[1]), int(p[2]), int(p[3])
            shared = []
            first_line, last_line = start // 64, (start + n * size - 1) // 64
            for L in range(first_line, last_line + 1):
                lo = max(0, (64 * L - start) // size)
                hi = min(n - 1, (64 * L + 63 - start) // size)
                if hi > lo:
                    shared.append(f"line {L} elements {lo}-{hi}")
            out += shared or ["no sharing"]
            stride = (size + 63) // 64 * 64
            out.append(f"padded stride {stride} added {n * (stride - size)}")
        else:  # thread READS|WRITES field
            t, op, f = p
            if t not in threads:
                threads.append(t)
            (writes if op == "WRITES" else reads).setdefault(f, set()).add(t)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """26
STRUCT Counters 2
int64_t a
int64_t b
t1 WRITES a
t2 WRITES b
SHARING
STRUCT PaddedCounters 2
alignas(64) int64_t a
alignas(64) int64_t b
t1 WRITES a
t2 WRITES b
SHARING
STRUCT TopOfBook 5
int64_t bid
int64_t ask
uint64_t seq
uint32_t updates
uint32_t orders_sent
feed WRITES bid
feed WRITES ask
feed WRITES seq
feed WRITES updates
strategy READS bid
strategy READS ask
strategy WRITES orders_sent
SHARING
"""
SAMPLE_OUT = """struct Counters size 16 lines 1
line 0 FALSE t1 a t2
line 0 FALSE t2 b t1
struct PaddedCounters size 128 lines 2
no sharing
struct TopOfBook size 32 lines 1
line 0 TRUE feed bid strategy
line 0 TRUE feed ask strategy
line 0 FALSE feed seq strategy
line 0 FALSE feed updates strategy
line 0 FALSE strategy orders_sent feed
"""

# Own case: PAD on TopOfBook gives the three groups from the statement, then
# 8-byte counters starting at offset 60 (counter 0 straddles lines 0 and 1).
EXTRA_CASES = [
    (
        "16\nSTRUCT TopOfBook 5\nint64_t bid\nint64_t ask\nuint64_t seq\nuint32_t updates\n"
        "uint32_t orders_sent\nfeed WRITES bid\nfeed WRITES ask\nfeed WRITES seq\n"
        "feed WRITES updates\nstrategy READS bid\nstrategy READS ask\n"
        "strategy WRITES orders_sent\nPAD\nSHARING\nCOUNTERS 9 8 60\n",
        "padded TopOfBook size 192 added 160\ngroup bid@0 ask@8\ngroup seq@64 updates@72\n"
        "group orders_sent@128\nstruct TopOfBook size 192 lines 3\n"
        "line 0 TRUE feed bid strategy\nline 0 TRUE feed ask strategy\n"
        "line 1 elements 0-8\npadded stride 64 added 504\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
