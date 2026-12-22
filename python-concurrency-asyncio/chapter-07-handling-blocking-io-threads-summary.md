# Chapter 7: Handling blocking work with threads

## Core idea
Some libraries have no async version: `requests`, `boto3`, many database drivers, and plain file I/O. Calling them in a coroutine stops the event loop. The chapter runs such calls in a `ThreadPoolExecutor` so the loop stays responsive, covers thread synchronization (locks, reentrant locks, deadlocks), runs an event loop in its own thread next to a Tkinter GUI, and shows when threads help with CPU work.

## Blocking calls freeze the loop

```python
# sketch
async def main():
    response = requests.get('https://example.com')   # the whole loop waits here
```

## Thread pools with `run_in_executor`

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
import requests

def blocking_get(url: str) -> int:
    return requests.get(url, timeout=10).status_code

async def main():
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor() as pool:
        status = await loop.run_in_executor(pool, blocking_get, 'https://example.com')
    print(status)

asyncio.run(main())
```

Many blocking calls run concurrently in a bounded pool:

```python
# fragment
async def main():
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=10) as pool:
        tasks = [loop.run_in_executor(pool, blocking_get, url) for url in urls]
        results = await asyncio.gather(*tasks)
```

`run_in_executor(None, fn, *args)` uses the loop's default thread pool, whose size is `min(32, cpu_count + 4)` (from 3.13 the CPU count comes from `os.process_cpu_count()`, which respects CPU affinity). Pass your own executor when you need a different size or want to keep one slow dependency from using up the shared pool.

`asyncio.to_thread(fn, *args, **kwargs)` (3.9+) runs a function in the default pool. It is shorter than `run_in_executor`, accepts keyword arguments, and copies the current `contextvars` context into the thread:

```python
# fragment
async def main():
    status = await asyncio.to_thread(blocking_get, 'https://example.com')
```

A thread cannot be cancelled. Cancelling the awaiting task, or a timeout around it, stops the wait, but the function keeps running in its thread until it returns. Give blocking calls their own timeouts, like `timeout=10` above.

## Locks and shared data

Threads share memory and the OS can switch between them at any bytecode, so a read followed by a write on shared state can lose updates.

```python
import time

counter = 0

def increment():
    global counter
    current = counter          # read
    time.sleep(0.001)          # a thread switch is likely here
    counter = current + 1      # write: if two threads both read 0, both write 1
```

Even `counter += 1` without the sleep is several bytecodes and is not safe across threads. Protect it with a `threading.Lock`:

```python
import threading

lock = threading.Lock()
counter = 0

def safe_increment():
    global counter
    with lock:                 # one thread at a time in this block
        counter += 1
```

### Reentrant locks
A thread that tries to acquire a `Lock` it already holds deadlocks on itself, which happens with recursion or with one locked method calling another. `threading.RLock` counts acquisitions by its owning thread and is released when the count returns to zero:

```python
import threading

rlock = threading.RLock()

def recursive(n: int):
    with rlock:                # the same thread can acquire it again
        if n > 0:
            recursive(n - 1)
```

### Deadlocks
Two threads that each hold a lock the other needs wait forever:

```python
import threading

lock_a = threading.Lock()
lock_b = threading.Lock()

def thread_1():
    with lock_a:
        with lock_b:           # waits for thread_2 to release lock_b
            ...

def thread_2():
    with lock_b:
        with lock_a:           # waits for thread_1 to release lock_a: deadlock
            ...
```

Acquire locks in one global order everywhere, keep locked sections short, and where you can, use `lock.acquire(timeout=...)` so a deadlock shows up as an error.

## Other thread primitives

`threading.Semaphore(n)` lets at most `n` threads into a section:

```python
# fragment
semaphore = threading.Semaphore(5)

def limited_work(url):
    with semaphore:            # at most 5 requests in flight
        return requests.get(url, timeout=10)
```

`queue.Queue` is a thread-safe FIFO that decouples producers from consumers:

```python
# fragment
import queue
import threading

work_queue = queue.Queue()

def worker():
    while (item := work_queue.get()) is not None:
        try:
            process(item)
        finally:
            work_queue.task_done()

threads = [threading.Thread(target=worker) for _ in range(4)]
for t in threads:
    t.start()
for item in items:
    work_queue.put(item)
work_queue.join()              # wait until every item is processed
for _ in threads:
    work_queue.put(None)       # one sentinel per worker
for t in threads:
    t.join()
```

## Running an event loop in its own thread

GUI toolkits such as Tkinter run their own blocking main loop on the main thread. The book builds a Tkinter load tester that sends thousands of HTTP requests with aiohttp while the window stays responsive. The asyncio loop runs in a separate thread, and the two sides talk through thread-safe calls:

```python
import asyncio
import threading

loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()

async def fetch_many(n: int) -> int:
    await asyncio.sleep(1)     # stands in for n aiohttp requests
    return n

# From the GUI thread: schedule a coroutine on the loop thread
future = asyncio.run_coroutine_threadsafe(fetch_many(100), loop)
print(future.result(timeout=5))   # a concurrent.futures.Future; a GUI would poll .done() instead

# From the loop thread back to the GUI, use the toolkit's own scheduler,
# for example widget.after(0, update_progress) in Tkinter.
loop.call_soon_threadsafe(loop.stop)
```

`run_coroutine_threadsafe` and `loop.call_soon_threadsafe` are the only safe ways to hand work to a loop from another thread. Calling `create_task` or `call_soon` from the wrong thread corrupts the loop's state, and debug mode raises an error for it.

## Mixing threads and coroutines with a queue

`janus` (a third-party package) provides one queue with a thread-safe side and an asyncio side:

```python
import asyncio
import janus

def blocking_producer(sync_q: janus.SyncQueue[int | None]) -> None:
    for item in range(5):
        sync_q.put(item)         # blocking put, from a thread
    sync_q.put(None)

async def main():
    queue: janus.Queue[int | None] = janus.Queue()   # create it inside the running loop
    producer = asyncio.to_thread(blocking_producer, queue.sync_q)
    consumer_items = []

    async def consume():
        while (item := await queue.async_q.get()) is not None:
            consumer_items.append(item)

    await asyncio.gather(producer, consume())
    await queue.aclose()
    print(consumer_items)        # [0, 1, 2, 3, 4]

asyncio.run(main())
```

Without a library, a thread can push into an `asyncio.Queue` with `loop.call_soon_threadsafe(q.put_nowait, item)`.

## Threads for CPU-bound work

Threads help CPU-bound work when the work runs in C code that releases the GIL. The book's examples are `hashlib` (hashing large inputs) and NumPy (large array operations): both scale across threads in a thread pool. Compression in `zlib` and many image libraries behave the same way. Pure Python loops do not, except on the free-threaded build.

## Which tool for which work

| Work | Tool |
|---|---|
| I/O with an async library (aiohttp, asyncpg) | Coroutines on the event loop |
| Blocking I/O with no async library | `asyncio.to_thread` or a `ThreadPoolExecutor` |
| CPU-bound pure Python | `ProcessPoolExecutor` |
| CPU-bound C code that releases the GIL (NumPy, hashlib) | A thread pool is often enough |
| A blocking main loop (GUI) plus async I/O | Event loop in a second thread, `run_coroutine_threadsafe` |

## Takeaways
- `asyncio.to_thread` or `run_in_executor` connects blocking libraries to asyncio. Use an async library when one exists.
- Threads cannot be cancelled, so give every blocking call its own timeout.
- Threads share memory: protect shared state with `Lock` or `RLock`, and acquire locks in a consistent order.
- To call into an event loop from another thread, use `run_coroutine_threadsafe` or `call_soon_threadsafe`.

## Interview questions

1. You wrap a blocking SDK call in `asyncio.wait_for(asyncio.to_thread(call), 5)`. It times out. What is the state afterwards?
   <details><summary>Answer</summary>

   The awaiting coroutine gets `TimeoutError`, but the thread keeps running the call until it returns, because Python threads cannot be cancelled. Repeated timeouts can fill the thread pool with stuck calls, and then every `to_thread` user waits. Set the SDK's own timeout and use a dedicated, bounded executor for that dependency.

   </details>

2. When does a thread pool speed up CPU-bound work in standard CPython?
   <details><summary>Answer</summary>

   When the heavy work runs in C code that releases the GIL: NumPy operations, `hashlib` on large buffers, `zlib`, many image and compression libraries. Pure-Python computation holds the GIL and gains nothing from threads, except on the free-threaded build.

   </details>

3. How do you start an asyncio coroutine from a non-async thread, such as a GUI callback?
   <details><summary>Answer</summary>

   Run the event loop in its own thread and call `asyncio.run_coroutine_threadsafe(coro, loop)`, which returns a `concurrent.futures.Future`. Do not call `create_task` or `call_soon` from the other thread; only the `*_threadsafe` methods are safe across threads.

   </details>
