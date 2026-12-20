# Chapter 1: Getting to know asyncio

## Core idea
asyncio runs many I/O-bound tasks on one thread by cooperative multitasking. One event loop drives many coroutines, and a coroutine gives up control only at an `await`. Before the API, the chapter builds the mental model: what I/O-bound and CPU-bound mean, why threads in CPython cannot run Python code in parallel, and how non-blocking sockets let one thread serve many connections.

## I/O-bound vs. CPU-bound

| Work type | Time is spent in | Does asyncio help? |
|---|---|---|
| I/O-bound | Waiting for the network, disk, or a database | Yes: other tasks run during the wait |
| CPU-bound | Computation (math, parsing, compression) | No: the computation blocks the loop |

Most web services are I/O-bound: a request handler spends milliseconds computing and tens or hundreds of milliseconds waiting for a database or another service.

## Concurrency vs. parallelism

Concurrency means several tasks are in progress at once, though not necessarily running at the same instant. One thread can be concurrent. Parallelism means several tasks execute at the same physical instant, which needs several CPU cores. asyncio gives you concurrency (overlapping waits), not parallelism.

| Multitasking type | Who decides to switch? | Example |
|---|---|---|
| Preemptive | The OS scheduler, at any instruction | Threads |
| Cooperative | The code itself, at each `await` | asyncio |

## Processes, threads, and the GIL

A process is a running program with its own memory and at least one thread. Several processes can run in parallel on several cores.

A thread is a unit of execution that shares memory with the other threads in its process. In the default CPython build, the global interpreter lock (GIL) lets only one thread execute Python bytecode at a time.

CPython manages memory with reference counting, and reference counts are not thread-safe, so the GIL serializes bytecode execution. This has two effects:

- CPU-bound threads gain nothing. In the book, two threads computing Fibonacci numbers take about as long as one, because the GIL makes them take turns.
- I/O-bound threads do speed up. A thread releases the GIL while it waits on a socket or file, so two threads making HTTP requests finish in about half the time.

```
# Fibonacci (CPU-bound): threads give no speedup
fibs_no_threading()   ≈ 65 s
fibs_with_threading() ≈ 66 s    # slightly slower: thread overhead

# HTTP status codes (I/O-bound): threads help
two requests, sequential: 0.23 s
two requests, threaded:   ~0.12 s    # the GIL is released during the network wait
```

Since the book, CPython has a free-threaded build without the GIL: experimental in 3.13 (PEP 703) and officially supported from 3.14 (PEP 779). It is a separate build (`python3.14t`), and C extensions must support it. The default build still has the GIL, so the rules above apply to most installations.

## How single-threaded concurrency works

A socket is the OS object for network communication. Sockets block by default: `recv()` does not return until data arrives. After `socket.setblocking(False)`, `recv()` raises `BlockingIOError` at once if no data is ready.

Non-blocking sockets alone would force the program to poll every socket in a loop. The OS offers a better mechanism: `select`, `epoll` (Linux), or `kqueue` (macOS, BSD) take a set of sockets and block until at least one is ready. The event loop is built on that call. On each iteration it:

1. Asks the OS which sockets are ready, blocking only if no task can run.
2. Resumes the task waiting on each ready socket.
3. Runs that task until its next `await`, where the task hands control back to the loop.

```
while True:
    events = selector.select(timeout=None)   # block until a socket is ready
    for event in events:
        run_task_for(event)                  # run until the next await
```

One thread can serve thousands of connections this way. It does not spin, and it blocks only when every task is waiting.

## Takeaways
- asyncio is for I/O-bound work with many concurrent waits. Use processes for CPU-bound Python code.
- asyncio does not bypass the GIL. It runs on one thread, so it never contends for it.
- asyncio removes most race conditions but not all: state read before an `await` can be stale after it.
- Suspension points are visible in the code (`await`), which makes interleaving easier to reason about than with threads.

## Interview questions

1. A service makes 500 outbound HTTP calls per request and is slow. Would threads, processes, or asyncio help most, and why?
   <details><summary>Answer</summary>

   The work is I/O-bound, so asyncio (or threads) helps by overlapping the waits. asyncio scales further because a coroutine costs a few kilobytes while a thread costs a stack and OS scheduling. Processes add parallelism the workload does not need, plus pickling and startup cost.

   </details>

2. Why do two threads computing in pure Python not run faster than one in standard CPython?
   <details><summary>Answer</summary>

   The GIL lets only one thread execute bytecode at a time, so the threads take turns. A thread releases the GIL during blocking I/O and inside many C extensions (NumPy, hashlib, compression), which is why threads still help there. The free-threaded build (3.13 experimental, 3.14 supported) removes this limit.

   </details>

3. What does the event loop do when every task is waiting?
   <details><summary>Answer</summary>

   It blocks in the OS selector call (`epoll`, `kqueue`, `select`) until a socket is ready or the next timer is due. It does not busy-wait, so an idle asyncio server uses almost no CPU.

   </details>
