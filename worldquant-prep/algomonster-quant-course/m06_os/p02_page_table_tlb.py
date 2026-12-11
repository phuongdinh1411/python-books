"""Page Table and TLB Simulator.

Source: https://algo.monster/problems/quant_ps_page_table_tlb (C++ original)

Problem
-------
Translate virtual addresses through an LRU TLB and a page table, with
demand paging and huge pages. Input: page_size, frame_count, tlb_size,
huge_ratio, command count, commands.

    MAP vpn pfn / UNMAP vpn     edit the page table (and always drop vpn's TLB entry)
    ACCESS vaddr                TLB_HIT paddr | TLB_MISS paddr | SEGFAULT vaddr,
                                or a fault line first:
                                MINOR_FAULT|MAJOR_FAULT vpn pfn [EVICT victim]
    TLB                         "TLB vpn:pfn ..." MRU -> LRU (Hvpn:pfn for a
                                huge page), or "TLB empty"
    RESERVE vpn count           make pages valid but not resident
    MAP_HUGE vpn pfn            map huge_ratio pages; locked, never evicted
    STATS                       "STATS hits=a misses=b minor=c major=d evictions=e"

A fault takes the lowest free frame, or else evicts the LRU resident page,
which goes to disk so its next fault is MAJOR. Page recency is separate from
TLB recency, and a TLB hit still counts as a page use.

C++ -> Python
-------------
Python code meets this through `mmap`, NumPy `memmap`, and the first-touch
cost of big arrays: `np.zeros` returns lazily zeroed pages, so the minor
faults happen on first write. That's why benchmarks pre-touch buffers, and
why latency-critical services `mlock` or use huge pages (THP).

Approach
--------
OrderedDicts for both LRU orders, and a lazy min-heap of free frames.
Each op is O(log F) amortized.
"""

from __future__ import annotations

import heapq
import sys
from collections import OrderedDict


def process_commands(page_size, frame_count, tlb_size, huge_ratio, commands) -> list[str]:
    pt: dict[int, int] = {}  # resident vpn -> pfn (ordinary pages)
    valid: set[int] = set()
    on_disk: set[int] = set()
    huge: dict[int, int] = {}  # first vpn -> first pfn
    owner: list[object] = [None] * frame_count  # frame -> vpn | "H" | None
    free_heap = list(range(frame_count))
    tlb: OrderedDict[tuple[str, int], int] = OrderedDict()  # LRU -> MRU
    recency: OrderedDict[int, None] = OrderedDict()  # resident ordinary pages, LRU -> MRU
    st = dict(hits=0, misses=0, minor=0, major=0, evictions=0)
    out: list[str] = []

    def free_frame(f: int) -> None:
        owner[f] = None
        heapq.heappush(free_heap, f)

    def take_free() -> int | None:
        while free_heap:
            f = heapq.heappop(free_heap)
            if owner[f] is None:
                return f
        return None

    def touch_page(vpn: int) -> None:
        recency.pop(vpn, None)
        recency[vpn] = None

    def tlb_add(key, pfn) -> None:
        if len(tlb) >= tlb_size:
            tlb.popitem(last=False)
        tlb[key] = pfn

    def unmap(vpn: int) -> None:
        if vpn in pt:
            free_frame(pt.pop(vpn))
        tlb.pop(("P", vpn), None)
        recency.pop(vpn, None)

    for line in commands:
        p = line.split()
        cmd = p[0]
        if cmd == "MAP":
            vpn, pfn = int(p[1]), int(p[2])
            if vpn in pt and pt[vpn] != pfn:
                free_frame(pt[vpn])
            pt[vpn] = pfn
            owner[pfn] = vpn
            valid.add(vpn)
            tlb.pop(("P", vpn), None)
            touch_page(vpn)
        elif cmd == "UNMAP":
            vpn = int(p[1])
            unmap(vpn)
            valid.discard(vpn)
            on_disk.discard(vpn)
        elif cmd == "RESERVE":
            valid.update(range(int(p[1]), int(p[1]) + int(p[2])))
        elif cmd == "MAP_HUGE":
            vpn, pfn = int(p[1]), int(p[2])
            huge[vpn] = pfn
            for f in range(pfn, pfn + huge_ratio):
                owner[f] = "H"
        elif cmd == "ACCESS":
            vaddr = int(p[1])
            vpn, off = divmod(vaddr, page_size)
            hbase = vpn - vpn % huge_ratio
            if hbase in huge:
                key, pfn = ("H", hbase), huge[hbase]
                paddr = pfn * page_size + (vaddr - hbase * page_size)
                if key in tlb:
                    tlb.move_to_end(key)
                    st["hits"] += 1
                    out.append(f"TLB_HIT {paddr}")
                else:
                    tlb_add(key, pfn)
                    st["misses"] += 1
                    out.append(f"TLB_MISS {paddr}")
                continue
            key = ("P", vpn)
            if key in tlb:
                tlb.move_to_end(key)
                touch_page(vpn)
                st["hits"] += 1
                out.append(f"TLB_HIT {tlb[key] * page_size + off}")
                continue
            if vpn not in valid:
                out.append(f"SEGFAULT {vaddr}")
                continue
            if vpn not in pt:  # page fault
                frame = take_free()
                evict = ""
                if frame is None:
                    victim = next(iter(recency))
                    frame = pt[victim]
                    unmap(victim)
                    owner[frame] = None
                    on_disk.add(victim)
                    st["evictions"] += 1
                    evict = f" EVICT {victim}"
                kind = "MAJOR" if vpn in on_disk else "MINOR"
                on_disk.discard(vpn)
                st["major" if kind == "MAJOR" else "minor"] += 1
                pt[vpn] = frame
                owner[frame] = vpn
                out.append(f"{kind}_FAULT {vpn} {frame}{evict}")
            touch_page(vpn)
            tlb_add(key, pt[vpn])
            st["misses"] += 1
            out.append(f"TLB_MISS {pt[vpn] * page_size + off}")
        elif cmd == "TLB":
            if not tlb:
                out.append("TLB empty")
            else:
                items = [f"{'H' if k[0] == 'H' else ''}{k[1]}:{v}" for k, v in reversed(tlb.items())]
                out.append("TLB " + " ".join(items))
        elif cmd == "STATS":
            out.append("STATS " + " ".join(f"{k}={v}" for k, v in st.items()))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    ps, fc, ts, hr, n = (int(x) for x in lines[:5])
    return "".join(x + "\n" for x in process_commands(ps, fc, ts, hr, lines[5 : 5 + n]))


SAMPLE_IN = """4096
8
2
4
10
MAP 2 5
MAP 7 1
ACCESS 8292
ACCESS 8200
ACCESS 12288
ACCESS 28700
MAP 0 3
ACCESS 40
TLB
ACCESS 8192
"""
SAMPLE_OUT = """TLB_MISS 20580
TLB_HIT 20488
SEGFAULT 12288
TLB_MISS 4124
TLB_MISS 12328
TLB 0:3 7:1
TLB_MISS 20480
"""

# Own case: 2 frames; three reserved pages -> two minor faults, then an
# eviction, then a major fault when the evicted page comes back.
EXTRA_CASES = [
    (
        "16\n2\n4\n2\n6\nRESERVE 0 3\nACCESS 0\nACCESS 16\nACCESS 32\nACCESS 0\nSTATS\n",
        "MINOR_FAULT 0 0\nTLB_MISS 0\nMINOR_FAULT 1 1\nTLB_MISS 16\n"
        "MINOR_FAULT 2 0 EVICT 0\nTLB_MISS 0\nMAJOR_FAULT 0 1 EVICT 1\nTLB_MISS 16\n"
        "STATS hits=0 misses=4 minor=3 major=1 evictions=2\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
