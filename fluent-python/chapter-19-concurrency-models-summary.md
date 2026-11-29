# Chapter 19 – Concurrency Models in Python

## Core Idea
Python has three main concurrency models — **threads**, **processes**, and **coroutines** — and the GIL makes their trade-offs different from other languages. Understanding when each model helps (and when it doesn't) is essential for writing performant concurrent programs.

## Jargon
- **Concurrency**: multiple tasks making progress (not necessarily simultaneously)
- **Parallelism**: multiple tasks running simultaneously (for CPU work, typically on multiple cores)
- **Process**: OS-managed execution unit with isolated memory
- **Thread**: execution unit within a process, sharing memory
- **Coroutine**: user-space cooperative execution unit; explicitly yields control
- **GIL**: Global Interpreter Lock — serializes Python bytecode execution within a conventional CPython interpreter; optional free-threaded builds differ

## Spinner Example: Three Models Side-by-Side
```python
# Thread spinner
import threading
spinner = threading.Thread(target=spin, args=('thinking!', done))
spinner.start()
result = slow_function()
done.set()   # signal spinner to stop

# Process spinner
import multiprocessing
spinner = multiprocessing.Process(target=spin, args=('thinking!', done))
spinner.start()
result = slow_function()
done.set()

# Coroutine spinner
async def supervisor():
    spinner = asyncio.create_task(spin('thinking!'))
    result = await slow_function()
    spinner.cancel()
    return result
```

## The Real Impact of the GIL
- **I/O-bound tasks**: threads work well — the GIL is released during I/O (file reads, network calls, etc.)
- **CPU-bound tasks**: on the default (GIL) build, threads do NOT help — the GIL prevents true parallel execution of Python code. Optional free-threaded builds (3.13+, PEP 703; officially supported in 3.14) remove that limit
- **CPU-bound with C extensions**: many extension libraries (NumPy, OpenSSL) release the GIL, enabling real parallelism

## Homegrown Process Pool for CPU-Bound Work
```python
import multiprocessing as mp

def check_prime(n):
    return n, is_prime(n)

if __name__ == '__main__':       # run as an importable script
    with mp.Pool() as pool:
        results = pool.map(check_prime, numbers)
```
Processes have higher overhead (memory, startup) but bypass the GIL entirely.

## Python in the Multicore World

| Domain | Typical approach |
|---|---|
| System administration | Threads (mostly I/O-bound) |
| Data science | NumPy/SciPy release the GIL; Dask/Spark for distributed work |
| Web/mobile backend | ASGI/async for I/O concurrency; processes for CPU workers |
| WSGI servers | Multiple worker processes (Gunicorn, uWSGI) |
| Distributed tasks | Celery, RQ, Dramatiq |

## Concurrency vs Parallelism Summary

| | Threads | Processes | Coroutines |
|---|---|---|---|
| GIL workaround | No | Yes | No (single-threaded) |
| Best for | I/O-bound | CPU-bound | I/O-bound, high concurrency |
| Memory | Shared | Isolated | Shared |
| Overhead | Low | High | Very low |
| Communication | Shared state (lock required) | Queues, Pipes | `await`, queues |
| Failure isolation | None | Good | None |

## Choose by bottleneck and ownership

Start with a sequential measurement: time spent waiting, time spent computing, and data volume crossing worker boundaries. More workers cannot improve a serial bottleneck and can increase contention. Native numeric routines may already have their own threads; adding process workers can oversubscribe the machine.

Threads share state, so locks or message passing are still needed for multi-step invariants. The GIL is not an application lock. Async tasks can race when an operation reads state, awaits, and then writes based on stale state. Process isolation reduces accidental sharing but adds serialization and startup costs; queues carry serialized messages, not automatically shared mutable objects.

Every spawned worker needs an owner responsible for stopping it and waiting for cleanup. Spinner sketches need `try/finally`, a suitable stop signal (`threading.Event` versus `multiprocessing.Event`), and `join()`. Async owners must cancel and await their child tasks.

## How the homegrown process pool terminates

The book's prime checker shares a jobs `SimpleQueue` and a results `SimpleQueue` across worker processes. Jobs are integers; results are `PrimeResult` records carrying the input, primality flag, and elapsed time. `start_jobs` enqueues inputs, starts workers, and supplies one zero-valued poison pill per worker.

Each worker consumes until it sees zero, then emits a zero-valued completion result. `report` counts those completion records and keeps reading until every worker is done. It must not stop at the first poison pill or infer completion from `Queue.empty()`: other workers can still have results in flight. Zero is safe here because it is outside the intended prime-checking input domain. A unique `object()` sentinel works for identity checks within one process but loses that identity through pickling; `None` or `Ellipsis` can survive serialization, provided they are not valid data values.

This teaching pool has no complete crash-recovery protocol. If a worker dies before reporting completion, the collector can wait forever. Production code needs worker-health/error handling, cleanup, and a deliberate timeout policy; an executor manages more of the process lifecycle but cannot make arbitrary jobs fault-proof.

The multicore survey distinguishes vectorized/native computation, process-based application servers, and distributed task queues. They place parallelism at different boundaries. Threads share address-space state; processes generally exchange serialized values; tasks on one event-loop thread cooperate and cannot preempt a long CPU-bound function.

### Focused example: a queue-based prime checker with completion records

This compact adaptation uses the book's poison-pill protocol. It uses a `Queue` for results, rather than `SimpleQueue`, to allow a collector timeout, and chooses `spawn` explicitly instead of relying on a platform default.

```python
import math
import multiprocessing as mp

def is_prime(number):
    if number < 2:
        return False
    return all(number % divisor for divisor in range(2, math.isqrt(number) + 1))

def worker(jobs, results):
    while True:
        number = jobs.get()
        if number == 0:
            results.put((0, False))
            return
        results.put((number, is_prime(number)))

def check_numbers(numbers, worker_count=2):
    numbers = tuple(numbers)
    if worker_count < 1 or any(number <= 0 for number in numbers):
        raise ValueError('positive jobs and worker count required')
    context = mp.get_context('spawn')
    jobs = context.SimpleQueue()
    results = context.Queue()
    workers = [context.Process(target=worker, args=(jobs, results))
               for _ in range(worker_count)]
    found = {}
    try:
        for process in workers:
            process.start()
        for number in numbers:
            jobs.put(number)
        for _ in workers:
            jobs.put(0)
        finished = 0
        while finished < worker_count:
            number, prime = results.get(timeout=5)
            if number == 0:
                finished += 1
            else:
                found[number] = prime
        for process in workers:
            process.join(timeout=5)
            if process.exitcode != 0:
                raise RuntimeError('worker failed or did not exit')
        return found
    finally:
        for process in workers:
            if process.pid is not None:
                if process.is_alive():
                    process.terminate()
                process.join()
        jobs.close()
        results.close()
        results.join_thread()

if __name__ == '__main__':
    assert check_numbers([2, 4, 17, 21]) == {2: True, 4: False, 17: True, 21: False}
```

Run this block as a script so spawned children can import its top-level worker. Completion is counted per worker, not per queue observation. The dictionary collapses duplicate input numbers, and the timeout aborts instead of retrying crashed jobs; a production task system needs explicit policies for both behaviors. Large bounded pipelines need additional submission/backpressure design.

Source: pp. 716–725 and 725–733.

## Worked example (standalone)

Cooperative thread shutdown, even when the main operation fails:

```python
from threading import Event, Thread

stop = Event()
started = Event()
finished = Event()

def worker():
    started.set()
    try:
        stop.wait()            # blocks without busy-waiting
    finally:
        finished.set()

thread = Thread(target=worker)
thread.start()
try:
    assert started.wait(timeout=2)
    # main operation would run here
finally:
    stop.set()
    thread.join(timeout=2)

assert not thread.is_alive()
assert finished.is_set()
```

No timing result is claimed here. Benchmark realistic I/O and CPU workloads separately before choosing a pool size.

## Practice and self-check

1. Predict: will wrapping a long pure-Python computation in `async def` let other tasks run while it computes?
2. Implement: make the owner's operation raise and verify that the thread still stops.
3. Decide: threads or processes for independent CPU-heavy Python jobs with tiny inputs and outputs on a GIL build?

<details>
<summary>Answer cues</summary>

1. No. Without suspension points, the computation monopolizes the loop thread.
2. Keep signaling and joining in `finally`; assert no worker survives the exception path.
3. Processes are the usual starting point if tasks are large enough to amortize startup and serialization.

</details>

Version note: free-threaded CPython (3.13+) is a post-book supplement, not a promise that all extensions or workloads scale automatically. Related: [executors](chapter-20-concurrent-executors-summary.md), [async tasks](chapter-21-asynchronous-programming-summary.md). Reference: [free-threading HOWTO](https://docs.python.org/3/howto/free-threading-python.html).

## Closing Thoughts
The GIL is not a bug — it simplifies the CPython implementation and makes single-threaded Python faster. The trade-off is CPU-bound parallelism, which on the default build requires `multiprocessing` or C extensions that release the GIL. For I/O-bound concurrency (the dominant case in web services), threads or async coroutines both work, with coroutines scaling better at high concurrency due to lower overhead. Choose the model that matches your bottleneck.
