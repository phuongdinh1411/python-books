"""Processes, Threads, and IPC.

Source: https://algo.monster/courses/quant/quant_processes_threads_ipc
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"The feed handler and the strategy run as separate processes. How do you move
updates between them with the lowest latency, and what do you give up
compared with threads?"

Model
-----
* **Process**: its own address space, file descriptors and failure domain.
  A crash or memory corruption stays inside it. **Thread**: shares the address
  space, so communication is cheap but a stray write corrupts everyone.
  Trading systems often split processes along failure and deployment
  boundaries (feed handler, strategy, gateway, risk), then connect them with
  **shared memory**.
* IPC options, roughly fastest first:
    1. **Shared memory ring** (`shm_open` + `mmap`, or hugetlbfs files): an
       SPSC ring (lesson 4.5) in a shared mapping. **No syscalls per
       message**, zero copies beyond the ring write, about 100-300 ns
       cross-core. The consumer busy-polls. This is the standard
       feed-to-strategy transport (Aeron IPC, Chronicle Queue and custom
       rings follow this design).
    2. **Unix domain sockets / pipes**: kernel-mediated, a syscall per
       send/recv, copies into kernel buffers and back. Several µs, and they
       wake blocked readers.
    3. Message queues (POSIX mq), and TCP over loopback: more overhead.
    4. Signals: for control only, never data.
* Shared-memory design details: fixed-size POD messages (no pointers,
  because addresses differ per process, so use offsets), a version or header
  for layout compatibility, a sequence number per slot so a reader can detect
  overruns, crash recovery (who resets the ring?), and placement on the
  consumer's NUMA node.
* `fork()` duplicates the address space with COW (lesson 6.2), and
  `fork` in a multithreaded process copies only the calling thread (locks held
  by others stay locked forever). Use `posix_spawn` or exec soon after fork.

C++ -> Python
-------------
* `multiprocessing.shared_memory.SharedMemory` + NumPy (or `struct` on
  `shm.buf`) is the shared-memory transport. `shm_roundtrip` below writes
  fixed-size records into a shared ring by sequence number and reads them
  back through a second handle, the same mechanics another process uses.
* `multiprocessing.Queue`/`Pipe` **pickle** every message (pickling plus a
  pipe write plus a feeder thread), which costs tens of µs. Fine for
  coordination, not for ticks. `pickle_cost` shows the per-message bytes.
* Processes are also how Python gets CPU parallelism around the GIL. Use the
  "spawn"/"forkserver" start methods for safety (the default moved off "fork"
  on Linux in 3.14 because fork-with-threads is unsafe).

Say it out loud
---------------
"Processes for isolation, threads for cheap sharing. Between processes the
fastest path is an SPSC ring in shared memory: fixed-size POD records, offsets
instead of pointers, sequence numbers to detect overruns, and a busy-polling
reader, so there are no syscalls per message. Sockets and pipes cost syscalls
and copies; they're fine for control traffic."

Checkpoint
----------
Q: Why can't you put a `std::string` or `Order*` in a shared-memory ring?
A: They hold pointers into the writer's heap and address space, which mean
   nothing (or something else) in the reader. Store fixed-width POD fields
   and offsets relative to the segment base.
"""

from __future__ import annotations

import pickle
import struct
from multiprocessing import shared_memory

RECORD = struct.Struct("<QqiI8s")  # seq, price, qty, flags, symbol: 32 bytes, POD
SLOTS = 64


def shm_roundtrip(n: int = 200) -> list[tuple]:
    """Writer handle publishes records; a second handle (as another process would) reads them."""
    shm = shared_memory.SharedMemory(create=True, size=SLOTS * RECORD.size)
    try:
        reader = shared_memory.SharedMemory(name=shm.name)  # attach by name
        out = []
        try:
            for seq in range(1, n + 1):
                slot = (seq - 1) % SLOTS
                RECORD.pack_into(shm.buf, slot * RECORD.size, seq, 19_000 + seq, 100, 0, b"AAPL")
                got = RECORD.unpack_from(reader.buf, slot * RECORD.size)
                assert got[0] == seq, "reader saw a stale or overwritten slot"
                out.append(got)
            return out
        finally:
            reader.close()
    finally:
        shm.close()
        shm.unlink()


def overrun_detected(writer_ahead_by: int) -> bool:
    """The reader expects seq s in slot s % SLOTS. If the writer lapped it, the seq doesn't match."""
    expected = 5
    actual_in_slot = expected + (SLOTS if writer_ahead_by >= SLOTS else 0)  # seq expected+SLOTS reuses the slot
    return actual_in_slot != expected


def pickle_cost() -> tuple[int, int]:
    rec = {"seq": 1, "price": 19_010, "qty": 100, "symbol": "AAPL"}
    return len(pickle.dumps(rec, protocol=pickle.HIGHEST_PROTOCOL)), RECORD.size


def main() -> None:
    recs = shm_roundtrip()
    print("shared-memory ring: read back", len(recs), "records; last =", recs[-1])
    print("writer lapped the reader -> overrun detected:", overrun_detected(SLOTS + 1))
    p, r = pickle_cost()
    print(f"one tick as a pickled dict: {p} B (plus pickling CPU) vs fixed POD record: {r} B")


def check() -> None:
    recs = shm_roundtrip(150)
    assert len(recs) == 150 and recs[-1][:3] == (150, 19_150, 100)
    assert RECORD.size == 32
    assert overrun_detected(SLOTS) and overrun_detected(SLOTS + 1) and not overrun_detected(SLOTS - 1)
    p, r = pickle_cost()
    assert p > r


if __name__ == "__main__":
    main()
