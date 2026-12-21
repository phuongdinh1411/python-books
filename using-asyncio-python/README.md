# Using Asyncio in Python: learner guide

[All books](../README.md)

Notes on *Using Asyncio in Python* by Caleb Hattingh (O'Reilly, 2020). The notes cover chapters 1 to 5 and Appendix A, the history of async support in Python. They also mention later additions to the standard library: `asyncio.to_thread` (Python 3.9) and `asyncio.TaskGroup` and `asyncio.timeout` (Python 3.11). Each one is marked with its version where it appears.

## The book in one paragraph

The book asks how to run many I/O-bound tasks at once on a single thread while avoiding the bugs that threads invite. Its answer is cooperative multitasking. A coroutine gives up control at each `await`, so one event loop can interleave thousands of waiting tasks, and you can see in the source every place a switch can happen. Code between two `await` points on the same loop never interleaves with other tasks, but an invariant that spans an `await` can still race.

## Quick route (30 to 45 minutes)

1. [Ch. 1: Introducing asyncio](chapter-01-introducing-asyncio-summary.md): what cooperative multitasking gives you and what it does not.
2. [Ch. 2: The truth about threads](chapter-02-truth-about-threads-summary.md): why race conditions make visible switch points worth having.
3. [Ch. 3: Asyncio walk-through](chapter-03-asyncio-walkthrough-summary.md): the part of the API you use every day.
4. [Ch. 4: Libraries and case studies](chapter-04-asyncio-libraries-summary.md): Streams, queues, and real clients in use.
5. [Ch. 5: Concluding thoughts and history](chapter-05-concluding-thoughts-and-history-summary.md): how the syntax evolved.

Spend most of your time on Chapter 3, which carries the technical content. Chapter 4 is a set of patterns; read the case studies you need.

## Chapter map

| Chapter | What to retain |
|---|---|
| [1. Introducing asyncio](chapter-01-introducing-asyncio-summary.md) | Asyncio is for high-concurrency I/O. It does not speed up CPU work, replace threads, or remove every race |
| [2. The truth about threads](chapter-02-truth-about-threads-summary.md) | Threads suit blocking I/O and native work that releases the GIL; a read-modify-write interrupted by a thread switch is the classic race |
| [3. Asyncio walk-through](chapter-03-asyncio-walkthrough-summary.md) | Coroutines, the event loop, tasks and futures, `async with` and `async for`, and clean startup and shutdown |
| [4. Libraries and case studies](chapter-04-asyncio-libraries-summary.md) | Streams, decoupling with `asyncio.Queue`, aiohttp, ØMQ, asyncpg, and Janus for passing data between threads and coroutines |
| [5. Concluding thoughts and history](chapter-05-concluding-thoughts-and-history-summary.md) | `async` and `await` grew out of generators; in applications, use framework APIs over raw asyncio internals |

## Do not confuse

| These | Difference |
|---|---|
| Coroutine function and coroutine object | Calling an `async def` function returns a coroutine object. Nothing runs until you await it or schedule it as a task |
| Visible switch points and freedom from races | Tasks switch only at `await`, but shared state read before an `await` and written after it can still need `asyncio.Lock`. Races with threads and external resources remain |
| Offloading to a thread and CPU parallelism | `run_in_executor(None, fn)` and `asyncio.to_thread(fn)` use a thread pool, which suits blocking I/O. CPU-bound Python on GIL-enabled CPython still needs a process pool |
| `create_task` and `ensure_future` | Use `create_task` in application code; `ensure_future` is a utility for framework authors |
| Bounded and unbounded queues | With an unbounded `asyncio.Queue`, a slow consumer turns into growing memory use. Bound the queue and decide what happens when it fills |

## Practice (10 to 20 minutes)

Build a bounded worker pool with the standard library only. Look for the suspension point (`await asyncio.sleep(0)`) and for the backpressure that the bounded queue applies to the producer:

```python
import asyncio

async def worker(name, queue, results):
    while True:
        item = await queue.get()
        try:
            if item is None:
                return
            await asyncio.sleep(0)          # visible suspension point
            results.append((name, item))
        finally:
            queue.task_done()

async def main():
    queue = asyncio.Queue(maxsize=2)        # bounded: backpressure
    results = []
    workers = [asyncio.create_task(worker(i, queue, results)) for i in range(3)]
    for item in range(6):
        await queue.put(item)
    await queue.join()                      # wait until all items processed
    for _ in workers:
        await queue.put(None)               # one poison pill per worker
    await asyncio.gather(*workers)
    return results

out = asyncio.run(main())
assert sorted(item for _, item in out) == list(range(6))
print("processed:", sorted(item for _, item in out))
```

Then try three changes. Remove `await queue.join()` and explain what can go wrong at shutdown. Change `maxsize=2` to `0`, which makes the queue unbounded, and describe the memory use when producers outrun consumers. On Python 3.11 or later, rewrite the pool with `asyncio.TaskGroup` and compare what happens when one worker raises.

## Self-check

<details>
<summary>1. What does calling an <code>async def</code> function return before you await it?</summary>

A coroutine object. It is neither the result nor a future.
</details>

<details>
<summary>2. Why is a read, then <code>await</code>, then write sequence unsafe without a lock?</summary>

Another task can run during the `await` and change the shared state, so the write is based on a stale read.
</details>

<details>
<summary>3. When do you use <code>run_in_executor</code> or <code>asyncio.to_thread</code> instead of a coroutine?</summary>

For blocking or non-async code, so that it does not freeze the event loop.
</details>

<details>
<summary>4. What does <code>asyncio.run()</code> do with pending tasks at shutdown?</summary>

It cancels them, gathers them with `return_exceptions=True`, and then closes the loop.
</details>

Next, read [Effective Python, Ch. 7](../effective-python/chapter-07-concurrency-and-parallelism-summary.md) to compare threads, processes, and coroutines, or [High Performance Python, Ch. 10](../high-performance-python/chapter-10-multiprocessing-summary.md) when the bottleneck is CPU-bound.

## Code in this folder

This folder also holds runnable examples from [Caleb Hattingh](https://github.com/cjrh)'s book [Using Asyncio in Python: Understanding Python's Asynchronous Programming Features](https://www.oreilly.com/library/view/using-asyncio-in/9781492075325/), arranged by chapter in `chapter2`, `chapter3`, `chapter4`, and `appendixB`. Some examples were changed slightly so they run more easily.

![Book cover](resource/book_cover.jpg)
