# Chapter 2: The truth about threads

## Core idea

Threads are useful for blocking I/O and for numerical work in native libraries that release the GIL and share memory. On GIL-enabled CPython they do not usually speed up CPU-bound Python bytecode. To choose between threads, processes, and asyncio you need to know these limits and what preemptive scheduling costs.

## What threads are good at

Threaded code is simple to read: it runs top to bottom, and inside a function you can mostly ignore that other threads exist. Threads share memory, so several CPUs can work on the same data, which matters for numerical workloads. There is also a large body of threaded libraries and established practice.

The book's advice for using threads safely is to let an executor manage them:

```python
from concurrent.futures import ThreadPoolExecutor as Executor

def worker(data):
    # process data — never touch global state!
    pass

with Executor(max_workers=10) as exe:
    future = exe.submit(worker, data)
```

`ProcessPoolExecutor` has the same API. Pass everything the worker needs through `submit()` and keep global variables out of threaded code.

## What threads cost

| Cost | Detail |
|---|---|
| Hard to reason about | Bugs caused by preemptive switching can be close to impossible to reproduce |
| Memory | Each thread reserves about 8 MB of virtual memory for its stack, so 10,000 threads reserve about 80 GB |
| Throughput | Above roughly 5,000 threads, the cost of context switching starts to cut throughput |
| Scheduling | The OS decides when each thread runs. Many runnable threads add switching overhead; threads blocked on I/O sleep and do not use CPU |

## Case study: counting cutlery

The book's ThreadBot restaurant simulation shows the race directly:

```python
def change(self, knives, forks):
    self.knives += knives   # ⚠️ NOT ATOMIC
    self.forks += forks
```

`+=` is three steps: read the current value, add to it, and write the result back. If the OS switches threads between the read and the write, one bot's update overwrites another's and the count ends up wrong.

With 100 tables the test passes, because contention is low. With 10,000 tables it fails, and the wrong counts differ from run to run.

A `threading.Lock` fixes it, but only if you find every place that touches the shared state. In a large codebase that uses third-party libraries, that is very hard.

## The asyncio alternative

Asyncio replaces many threads with one event loop, the LoopBot, which switches between tasks only at `await`. A short read-modify-write with no `await` in it cannot be interleaved by another task on the same loop. An invariant that spans an `await` can still need `asyncio.Lock`, and races with threads or external resources remain.

## Takeaways

- Threads suit blocking I/O and native CPU work that releases the GIL. Processes suit CPU-bound Python on GIL-enabled CPython. Asyncio suits high-concurrency I/O when async libraries exist.
- Races in threaded code are among the hardest bugs to fix because they are unpredictable and rarely reproduce.
- To use threads safely, use `ThreadPoolExecutor`, pass all data through `submit()`, and avoid globals.
- Asyncio makes the switch points in I/O-bound concurrent code visible as `await`.
