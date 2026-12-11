"""Cache Coherency and MESI.

Source: https://algo.monster/courses/quant/quant_cache_coherency_mesi
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Eight threads `fetch_add` one atomic counter and it's slower than one thread.
Explain it with cache coherence."

Model
-----
* Each core has private L1/L2 caches, and **coherence** keeps every copy of a
  line consistent: at any moment a line has a single writer or many readers.
* **MESI** states per line per core:
    - **M**odified: the only copy, dirty (memory is stale);
    - **E**xclusive: the only copy, clean. It can go to M silently, with no
      bus traffic;
    - **S**hared: clean, possibly in other caches. Writing requires
      invalidating the others first;
    - **I**nvalid.
* Transitions that cost:
    - a read miss when another core holds M: that core supplies the line and
      both end in S (with a writeback in plain MESI);
    - a write to S or I: **RFO** (read-for-ownership), which invalidates every
      other copy, waits for acknowledgements, then moves to M;
    - every `fetch_add` from a different core therefore drags the line across
      the interconnect: about 40-100 ns on-socket and 100-300 ns cross-socket,
      **serialized**. Eight cores contending means each increment waits for
      the line, so throughput falls below single-threaded.
* Variants: **MOESI** (AMD; Owned lets you share a dirty line without a
  writeback), **MESIF** (Intel; Forward picks one sharer to respond).
  Snooping vs **directory** protocols (large core counts and multi-socket use
  directories or snoop filters).
* Design rules:
    - one writer per cache line (single-writer principle);
    - **per-core/per-thread counters** aggregated on read (`sharded`
      below needs only 1 RFO per core);
    - read-mostly data: keep it in S everywhere and avoid writes to its
      line (no "last accessed" stamps on hot config objects);
    - avoid false sharing (lesson 5.3).
* `p04_mesi_simulator.py` in this module simulates the full protocol.

C++ -> Python
-------------
* Pure-Python threads don't run in parallel under the GIL, but the **GIL
  itself** is a contended cache line plus a futex. That's why threads fighting
  over it scale badly.
* Coherence traffic does become real with `multiprocessing` + shared memory
  (NumPy over `shared_memory`), free-threaded 3.13t, and NumPy/numba
  releasing the GIL. The per-worker-counter rule is the same: give each
  worker its own slot, padded to 64 bytes, and sum at the end.
* The coherence-counting model below is exact for the scenarios shown.

Say it out loud
---------------
"A write needs the line in M, which means invalidating every other copy (an
RFO). A shared atomic counter makes every increment migrate the line between
cores, serialized at tens to hundreds of ns, so it scales negatively. Per-core
counters keep each line in M on one core and cost nothing until the read."

Checkpoint
----------
Q: A line is in E in core 0. Core 0 writes it. What bus traffic happens?
A: None. E to M is a silent upgrade, which is why the first writer of a
   private line pays nothing.
"""

from __future__ import annotations


class MesiLine:
    """One cache line across N cores; counts invalidations and line transfers."""

    def __init__(self, cores: int) -> None:
        self.state = ["I"] * cores
        self.invalidations = 0
        self.transfers = 0  # line supplied by another cache or by memory

    def read(self, c: int) -> None:
        if self.state[c] != "I":
            return
        others = [i for i, s in enumerate(self.state) if s != "I" and i != c]
        self.transfers += 1
        if not others:
            self.state[c] = "E"
            return
        for i in others:
            if self.state[i] in ("M", "E"):
                self.state[i] = "S"
        self.state[c] = "S"

    def write(self, c: int) -> None:
        if self.state[c] in ("M", "E"):
            self.state[c] = "M"  # silent
            return
        if self.state[c] == "I":
            self.transfers += 1
        for i, s in enumerate(self.state):
            if i != c and s != "I":
                self.state[i] = "I"
                self.invalidations += 1
        self.state[c] = "M"


def shared_counter(cores: int, increments_each: int) -> MesiLine:
    """Round-robin fetch_add on one line (the worst, and the usual, interleaving)."""
    line = MesiLine(cores)
    for _ in range(increments_each):
        for c in range(cores):
            line.write(c)
    return line


def sharded(cores: int, increments_each: int) -> tuple[int, int]:
    """One line per core: transfers and invalidations in total."""
    lines = [MesiLine(cores) for _ in range(cores)]
    for _ in range(increments_each):
        for c in range(cores):
            lines[c].write(c)
    return sum(x.transfers for x in lines), sum(x.invalidations for x in lines)


def main() -> None:
    for cores in (1, 2, 8):
        line = shared_counter(cores, 1000)
        print(f"{cores} cores x 1000 increments on ONE line: transfers {line.transfers:5}, invalidations {line.invalidations:5}")
    print("8 cores, one line each:", dict(zip(("transfers", "invalidations"), sharded(8, 1000))))
    line = MesiLine(2)
    line.read(0)
    s1 = line.state.copy()
    line.write(0)
    print("read then write on core 0 alone:", s1, "->", line.state, "| transfers", line.transfers)


def check() -> None:
    one = shared_counter(1, 100)
    assert (one.transfers, one.invalidations) == (1, 0)
    eight = shared_counter(8, 100)
    assert eight.transfers == 800 and eight.invalidations == 799
    assert sharded(8, 100) == (8, 0)
    line = MesiLine(3)
    line.read(0)
    assert line.state == ["E", "I", "I"]
    line.read(1)
    assert line.state == ["S", "S", "I"]
    line.write(2)
    assert line.state == ["I", "I", "M"] and line.invalidations == 2


if __name__ == "__main__":
    main()
