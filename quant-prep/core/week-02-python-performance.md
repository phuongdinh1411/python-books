# Week 2: high-performance Python and bounded-memory systems

[Guide index](guide.md) · [Previous: storage](week-01-storage-lakehouse.md) · [Next: ingestion](week-03-ingestion-correctness.md)

**Preparation checkpoint:** combine this cost model with [request/session ownership and integration tests](backend-data-foundations.md#2-fastapi-and-async-sqlalchemy-define-ownership). Local monotonic-deque and rolling-rank exercises expose the same ordering/state-size assumptions; see the [coding guide](quant-research-coding.md#3-rolling-windows-ordering-and-state-size). In the eight-week route, split these checkpoints across foundation Weeks 1–2.
For runtime/version assumptions, use the shared [environment and version matrix](guide.md#environment-and-version-matrix).

## In 60 seconds

- **Measure before tuning:** find the expensive stage end to end. Amdahl: speeding 80% of the time up 4× gives only `1 / (0.2 + 0.8/4) = 2.5×` overall.
- **Objects versus columns:** a list of dicts is pointers, headers, and hash lookups; typed columnar buffers let native loops run. Vectorizing can still allocate large temporaries.
- **"Zero-copy" must name a boundary:** Arrow slices and memory-mapped IPC can share buffers; decoding Parquet, network transport (Flight), casts, and rechunking allocate. A tiny slice can keep a huge buffer alive.
- **Match the primitive to the bottleneck:** `asyncio` for many I/O waits, threads for blocking SDKs and GIL-releasing native kernels, processes (or, from 3.14, subinterpreters) for pure-Python CPU work, shared memory for large read-only arrays.
- **Bound each resource separately:** tasks, queue items, queue bytes, batch bytes, and state. A semaphore limits concurrent operations, not buffered payloads.
- **Memory numbers measure different things:** `tracemalloc` sees Python allocations, RSS counts resident pages, PSS apportions shared pages, and the cgroup is what the container is charged. A rising RSS graph alone does not prove a leak.
- **Streamable versus blocking:** filters, projections, and sums stream in bounded memory; global sorts, high-cardinality group-bys, and large hash joins need partitioning or spill.

**Do not confuse**

| Pair | Difference |
|---|---|
| Semaphore vs bounded queue | Caps operations in flight vs caps items waiting; neither caps bytes |
| `asyncio.gather()` vs `TaskGroup` | First error propagates while sibling tasks keep running vs siblings are cancelled and errors arrive as an `ExceptionGroup` |
| Arrow IPC vs Flight vs C Data Interface | Serialization format vs network transport service vs in-process pointer handoff |
| RSS vs PSS vs cgroup memory | Resident pages, shared counted fully vs shared pages apportioned vs what the container limit enforces |
| Free-threaded build vs newer CPython | A separate build (3.13+, officially supported from 3.14) vs the default build, which still has a GIL |

**Priority:** Must: Sections 1, 4, 5, 6 · Should: 2, 3, 7 · Later: Flight services and free-threaded extension work

> **Say this in the interview:** "I find the expensive stage by measuring, then bound tasks, queue bytes, and state separately. 'Zero-copy' only means something once I name the boundary and the buffer."

## 1. Begin with the cost model

A slow data pipeline can be constrained by:

- Python dispatch, object creation, and reference counting.
- CPU-heavy parsing, decompression, arithmetic, or serialization.
- Memory bandwidth and poor cache locality.
- Network/storage latency or bandwidth.
- Lock contention, oversubscription, and task coordination.
- Algorithmic growth: an accidental quadratic operation dominates clever tuning.

Measure the end-to-end pipeline, then isolate the expensive stage. Optimize equivalent computations on representative data. Include skew, missing values, decimals, timestamps, and corrections; a synthetic numeric array is not a full ingestion workload.

**Amdahl's law:** if 80% of elapsed time is optimizable and becomes 4× faster, total speedup is `1 / (0.20 + 0.80/4) = 2.5×`. A 4× faster inner loop does not imply a 4× faster service.

## 2. Objects, locality, and vectorization

A Python list contains references to objects. A list of dictionaries adds hash lookups, pointer indirection, object headers, and many allocations. A typed column stores values in contiguous buffers, improving sequential access and allowing optimized native loops.

Pandas `iterrows()` produces row-oriented Series objects and can coerce per-row types. `apply()` often invokes Python callbacks, but its behavior depends on axis, function, dtype, and engine. It is not inherently identical to a vectorized native kernel.

Vectorization removes per-row Python dispatch for suitable operations; it can still allocate large temporaries. Replacing one Python loop with five full-length arrays may be fast but exceed the RAM budget. Consider fused expressions, lazy query plans, chunking, and reductions.

Example: calculate `sum(price_units * quantity)` and `sum(quantity)` in batches, then combine the sums. Do not materialize a full list of tick dictionaries just to compute VWAP.

Practise this hands-on in the [pandas/NumPy drills](pandas-numpy-drills.md): drill 6 vectorizes loops and checks them against the loop, and drill 7 shrinks dtypes and aggregates a CSV in chunks.

## 3. Arrow: a format, and where it copies

Arrow defines typed in-memory columnar layouts. Primitive nullable arrays typically have a validity bitmap plus value buffer. Variable-width strings use offsets and a data buffer, with a validity bitmap when needed. Nested types add child arrays/buffers. [Source: Arrow columnar specification](https://arrow.apache.org/docs/format/Columnar.html).

A `RecordBatch` is a set of equal-length arrays sharing a schema. A table may contain chunked columns. Chunk boundaries affect whether downstream code can consume existing buffers or must combine/rechunk them.

### Where copies occur

| Boundary | Can avoid a value-buffer copy? | Important qualification |
|---|---|---|
| Arrow slice | Often | Retains backing allocation; a tiny slice can keep a huge buffer alive |
| Arrow to NumPy | Sometimes | Compatible primitive dtype, null policy, contiguity, writable requirements |
| Arrow to pandas | Sometimes | Representation/extension dtype matters; not universal |
| Arrow to Polars/DuckDB | Sometimes | Supported types/layout and operation semantics matter |
| Memory-mapped Arrow IPC | Often for suitable buffers | Metadata decoding, page faults, and ownership still exist |
| Compressed Parquet to Arrow | Not generally | Decompression and decoding typically create arrays |
| Arrow Flight between machines | Not end-to-end zero-copy | Network transport and receiving buffers still cost resources |
| Rechunk/sort/cast/aggregate | Often allocates | Shared input buffers do not eliminate new output/state |

"Zero-copy" should name a specific boundary and buffer. It does not mean zero allocation, zero network cost, or zero working memory.

**Lifetime rule:** the consumer must not outlive the owner of shared memory. Do not close/unlink a shared segment while a worker still uses it. Read-only sharing is simpler than concurrent mutation. Arrow's format does not coordinate application-level writes.

### IPC versus Flight

- **IPC:** serialization/container conventions for Arrow schemas and batches, including stream and file forms.
- **Flight:** a service/transport framework for moving Arrow data, typically over gRPC.
- **C Data Interface / C Stream Interface:** native interoperability boundaries that can exchange arrays/streams with ownership callbacks without serializing the values.

These solve different problems. See [Arrow IPC](https://arrow.apache.org/docs/format/Columnar.html#serialization-and-interprocess-communication-ipc), [Flight](https://arrow.apache.org/docs/format/Flight.html), and [C Data Interface](https://arrow.apache.org/docs/format/CDataInterface.html).

## 4. Concurrency: match the primitive to the bottleneck

| Work | First candidate | Why / risk |
|---|---|---|
| Many HTTP requests with async clients | `asyncio` | Overlap waits; must bound concurrency and response buffers |
| Blocking SDK calls | Small thread pool | Avoid blocking event loop; cancellation may not stop in-flight calls |
| Pure-Python CPU transformations on ordinary CPython | Process pool | Parallel bytecode; serialization/startup cost |
| Same, on Python 3.14+, with isolated workers | `InterpreterPoolExecutor` (subinterpreters) | One GIL per interpreter; cheaper than processes but data is still copied between interpreters, and many C extensions do not support subinterpreters yet |
| Native numeric kernels releasing the GIL | Thread pool, or the library's own threads | Library thread pools can oversubscribe CPUs |
| Large local read-only arrays shared by workers | Shared memory / mmap | Ownership, cleanup, layout, and synchronization are explicit |
| Multi-node task graph | Ray/Dask or other orchestrator | Data movement, retries, scheduler overhead, and resource admission |

### Event loop mechanics

An event loop runs ready callbacks/tasks and waits for I/O readiness/timers. A coroutine only lets peers run when it suspends. `async def` does not make a blocking parser or ordinary HTTP client nonblocking.

Use `TaskGroup` for related task lifetimes, timeouts around bounded operations, and `try/finally` for cleanup. The difference from `gather()` matters on failure: with default arguments, `gather()` propagates the first exception but leaves the other awaitables running, while a `TaskGroup` cancels the remaining tasks, waits for them, and raises an `ExceptionGroup` (handle it with `except*`). Do not swallow cancellation as a normal retry. Use retry budgets and jitter so a vendor outage does not generate an unbounded retry storm.

**Bound the entire path:** a semaphore limits concurrent requests, not necessarily the number of already-created tasks, queued payloads, or accumulated results. A bounded queue and bounded producer/task creation are separate controls. See [asyncio queues](https://docs.python.org/3/library/asyncio-queue.html) and [TaskGroup](https://docs.python.org/3/library/asyncio-task.html#task-groups).

### Runnable: backpressure and related-task cleanup

This is a small in-memory demonstration, not an HTTP ingestion service. The numeric sentinel is safe because valid inputs are nonnegative; real payloads need an explicit tagged message protocol.

```python
# runnable
import asyncio

async def exercise() -> None:
    queue: asyncio.Queue[int] = asyncio.Queue(maxsize=4)
    total = 0

    async def produce() -> None:
        for value in range(20):
            await queue.put(value)
        await queue.put(-1)

    async def consume() -> None:
        nonlocal total
        while True:
            value = await queue.get()
            try:
                if value == -1:
                    return
                total += value
                await asyncio.sleep(0)  # Demonstrate cooperative suspension.
            finally:
                queue.task_done()

    async with asyncio.timeout(2):
        async with asyncio.TaskGroup() as group:
            group.create_task(produce())
            group.create_task(consume())
        await queue.join()
    assert total == 190

asyncio.run(exercise())
```

With several consumers, provide one stop message per consumer or a documented shutdown protocol. If a consumer fails, `TaskGroup` cancels peers; the demo avoids waiting on `queue.join()` after that failure. Production code must decide whether unprocessed work is replayed from durable input or rejected.

### Processes and shared memory

Passing a large list into a process pool often serializes it. A shared-memory design instead passes a segment name, dtype/layout, shape, and slice boundaries. Each worker attaches to the same bytes.

Questions to answer before implementing:

1. Who creates, closes, and unlinks the segment?
2. Can workers mutate it? If so, what prevents races and false sharing?
3. Is the result small enough to return, or does it need separate shared output?
4. Does the process start method import the worker function safely?
5. What happens if a worker dies or the owner exits early?

Use importable module-level workers and an `if __name__ == "__main__"` entry point. Do not assume fork behavior across operating systems or Python releases. See [shared memory](https://docs.python.org/3/library/multiprocessing.shared_memory.html).

### Free-threaded CPython

Optional free-threaded builds exist from Python 3.13, where they were experimental; [PEP 779](https://peps.python.org/pep-0779/) made them officially supported, but still optional, in 3.14. The default 3.14 build still has a GIL, so 3.14 is not automatically "nogil" just because it is newer. Build support and runtime GIL state are different questions. Unsupported C extensions may re-enable the GIL. [Source: Python free-threading guide](https://docs.python.org/3/howto/free-threading-python.html).

### Subinterpreters

Python 3.14 adds `concurrent.interpreters` ([PEP 734](https://peps.python.org/pep-0734/)) and `concurrent.futures.InterpreterPoolExecutor`. Each interpreter has its own GIL ([PEP 684](https://peps.python.org/pep-0684/)), so pure-Python work runs in parallel on the default build, with process-like isolation inside one process. Objects are not shared: arguments and results are copied or passed through queues, so the serialization cost resembles a process pool with lower startup. Extension modules must explicitly support multiple interpreters; many scientific libraries do not yet, so verify every import before choosing this over processes.

### Evaluating free-threading

Evaluate extension compatibility, lock contention, single-thread overhead, memory behavior, and actual multicore throughput. Compound business invariants still need locks/ownership even if built-in containers have internal synchronization. "The GIL protected my cache" was never a sufficient transaction protocol.

## 5. Memory: distinguish several measurements

- **Python allocations:** visible to tools such as `tracemalloc`; native buffers can be outside this view.
- **RSS:** resident pages attributed to a process, including shared pages.
- **PSS:** apportions shared pages; useful when comparing several processes.
- **Cgroup memory:** what the container is charged, potentially including file cache and shared-memory/tmpfs usage.
- **Allocator retention/fragmentation:** freed objects need not immediately reduce RSS.
- **True leak:** unreachable-but-retained native allocations or unintentionally live references growing over time.

A rising RSS graph alone cannot identify the cause. Compare steady repeated workloads, allocation stacks, live references, and native memory. A native library's cache may plateau; a growing queue may not.

### Tool selection

| Tool | Use | Limitation to remember |
|---|---|---|
| `cProfile` | Python call-level timing/counts | Instrumentation overhead; native internals are opaque |
| `py-spy` | Sampling Python stacks, often on a running process | Permissions/platform support; not a full allocation profiler |
| Memray | Allocation tracking including native allocations when configured | Profiling overhead and supported platforms |
| Scalene | Python/native CPU and memory attribution | Verify platform/version support and interpretation |
| `perf`, `vmstat`, `iostat` | CPU/cache/I/O/system pressure | OS-specific permissions and counters |
| Engine profiler | Scan/operator timings, spill and row counts | Metrics differ across engine versions |

Sources: [Memray](https://bloomberg.github.io/memray/), [py-spy](https://github.com/benfred/py-spy), [Scalene](https://github.com/plasma-umass/scalene).

## 6. Design a 10 GB workload under a 2 GiB limit

First specify what "10 GB" means: generated CSV bytes, compressed Parquet bytes, or decoded Arrow data. These have very different working-set implications.

Example planning budget, to be measured rather than trusted:

| Component | Budget |
|---|---:|
| Interpreter, libraries, and service baseline | 250 MiB |
| Input batches: 4 × 32 MiB | 128 MiB |
| Transform output and temporary arrays | 256 MiB |
| Engine working state | 700 MiB |
| Network/parser buffers | 150 MiB |
| Headroom and charged cache | 564 MiB |
| **Total** | **2,048 MiB** |

A queue bound expressed only in batch count is insufficient when batches vary in byte size. Track byte estimates and reject/split oversized inputs. The table is not proof that an engine memory setting covers all allocations.

### Streamable versus blocking operations

**Naturally bounded:** filter/project, batchwise validation, sums/counts, incremental writes.

**Potentially unbounded:** global sort, high-cardinality group-by, large hash join, collecting a lazy frame into memory, retaining every batch, or an exact global deduplication set.

For blocking operations, use partitioned processing, external sort/spill, bounded state, or an engine that supports the operation out of core. Spilling trades RAM for disk space, disk bandwidth, and latency; it is not free.

DuckDB supports many larger-than-memory operations but has documented limits. Set a conservative engine budget and a measured spill directory; total container memory can exceed the engine's buffer budget. Polars streaming behavior is operator/version dependent: inspect the executed plan rather than assuming every lazy query streams. [Sources: DuckDB tuning](https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads.html), [Polars streaming](https://docs.pola.rs/user-guide/concepts/streaming/).

### SQL sketch: bounded result, potentially large input

```sql
-- SQL sketch: DuckDB; supply input files and a writable spill directory.
SET memory_limit = '700MB';
SET temp_directory = '/work/spill';
SET threads = 2;

SELECT instrument_id,
       sum(price_units * quantity) AS notional_units,
       sum(quantity) AS total_quantity
FROM read_parquet('/work/input/*.parquet')
GROUP BY instrument_id;
```

Verify integer/decimal overflow behavior for the engine's types. This groups by a bounded instrument population, but the state and multiplication representation still matter. Do not turn the result into millions of Python objects unnecessarily.

## 7. Typed SDK design

A researcher-friendly interface should make costly and correctness-sensitive choices visible:

```text
query(dataset, snapshot_id, knowledge_cutoff, instrument_ids,
      event_range, columns, batch_byte_budget) -> batch stream
```

This is an API sketch; it does not define a complete implementation.

- **Protocols:** express structural interfaces for readers, catalogs, and sinks; support test doubles without a giant inheritance hierarchy.
- **Pydantic:** useful for runtime validation at request/configuration boundaries. Static annotations alone do not validate vendor bytes.
- **Context managers:** own connections, streams, cancellation scopes, and buffers.
- **Typed exceptions:** distinguish invalid query, permission denial, unavailable snapshot, transient source failure, and corrupt data.
- **Explicit execution:** distinguish query construction from query execution and materialization.
- **Budget controls:** row/byte limits, timeout, cancellation, resource class, and tenant quota.

Avoid silently changing `latest` during a long run. Resolve a release/snapshot once and include it in result metadata. Ensure cache keys include entitlement scope and point-in-time policy. Decorators should preserve signatures and should not hide retries of non-idempotent operations.

## 8. Lab procedure

1. Generate synthetic data in bounded batches, recording actual input bytes and schema.
2. Implement a baseline and a batch/columnar alternative with identical outputs.
3. Validate on 100K rows before generating the large dataset.
4. Run inside a disposable container with a real 2 GiB cgroup limit; record swap policy, `/dev/shm`, and disk limits. Do not change limits on unrelated workloads.
5. Process at least 10 GB of the explicitly named input representation without collecting all rows.
6. Sample peak cgroup memory, RSS, throughput, queue depth/bytes, and spill bytes.
7. Slow the sink and confirm input throughput falls instead of memory growing indefinitely.
8. Inject a malformed batch and a worker failure. Verify durable progress/replay semantics and cleanup.
9. Compare exact counts/aggregates and documented numeric tolerances, if floats are used.
10. Write the bottleneck diagnosis and the measured improvement; retain a no-optimization baseline.

Avoiding OOM is only part of success: the output must also be correct, cancellation must clean up resources, and the queue/state must remain bounded over a long run. This lab is proposed, not a benchmark already performed.

## 9. Interview questions and answer cues

Answer aloud first, then open the cue.

1. **Why can zero-copy increase memory retention?**
   <details><summary>Answer cue</summary>

   A small view can keep the owner's entire backing buffer alive.

   </details>

2. **Why do 16 workers become slower than 4?**
   <details><summary>Answer cue</summary>

   Serialization, memory bandwidth, disk/network contention, native thread oversubscription, or scheduler overhead.

   </details>

3. **Why can an async service block?**
   <details><summary>Answer cue</summary>

   CPU work or blocking calls run on the event-loop thread; cooperative scheduling does not preempt them.

   </details>

4. **Why does `gc.collect()` not fix every RSS problem?**
   <details><summary>Answer cue</summary>

   Native memory, allocator retention, caches, shared pages, and live references are different issues.

   </details>

5. **How do you survive worker OOM?**
   <details><summary>Answer cue</summary>

   Detect failure, avoid acknowledging unfinished input, bound retry attempts, isolate the worker, and resume from a durable checkpoint. Never assume a killed process can flush its state.

   </details>

6. **How would you justify Arrow Flight?**
   <details><summary>Answer cue</summary>

   With a concrete transport/interoperability need and measured throughput, ownership, security, and service complexity. The phrase "zero-copy" alone is not a justification.

   </details>

7. **One of ten fetch tasks fails. What happens to the other nine under `gather()` versus `TaskGroup`?**
   <details><summary>Answer cue</summary>

   With default `gather()`, the caller sees the first exception while the other nine keep running unobserved, holding connections and memory. A `TaskGroup` cancels them, waits for cleanup, then raises an `ExceptionGroup`. Choose based on whether partial results are useful, and still bound concurrency either way.

   </details>

## 10. Exit checklist

- [ ] Name the expensive stage and explain the measurement.
- [ ] Identify every significant copy/serialization boundary.
- [ ] Bound tasks, queue bytes, batch bytes, and state separately.
- [ ] Explain GIL-enabled threads, native parallelism, processes, and optional free threading.
- [ ] Demonstrate slow-sink backpressure and failure cleanup.
- [ ] Produce a reproducible memory/throughput report, or state the unexecuted portions.
