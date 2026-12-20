# Chapter 14: Advanced asyncio

## Core idea
The last chapter is for library authors and for readers who want to see inside asyncio. It covers APIs that accept both coroutines and plain functions, context variables for per-task state, forcing an event loop iteration, replacing the event loop with uvloop, and finally a custom event loop built from generators, custom awaitables, and selectors.

## APIs that accept coroutines and functions

A library hook might be given an ordinary function or a coroutine function. Detect the difference and handle both:

```python
import asyncio
import inspect

async def call_hook(hook, *args):
    result = hook(*args)
    if inspect.isawaitable(result):     # a coroutine, task, future, or custom awaitable
        result = await result
    return result

def sync_hook(x): return x + 1
async def async_hook(x): return x + 2

async def main():
    print(await call_hook(sync_hook, 1), await call_hook(async_hook, 1))   # 2 3

asyncio.run(main())
```

Checking the result with `inspect.isawaitable` also covers functions that return an awaitable without being declared `async def`. `inspect.iscoroutinefunction` checks the function before calling it. Use the `inspect` version: `asyncio.iscoroutinefunction` is deprecated from 3.14.

## Context variables

Threads keep per-thread data in `threading.local()`. That does not work for tasks, which all share one thread. `contextvars.ContextVar` gives each task its own value: a task copies the current context when it is created, so a value set inside one task is invisible to the others.

```python
import asyncio
from contextvars import ContextVar

request_id: ContextVar[str] = ContextVar('request_id', default='none')

async def handle_request(rid: str):
    request_id.set(rid)                  # affects this task's context only
    await asyncio.sleep(0.1)             # other tasks run and set their own values
    print(f'Request ID: {request_id.get()}')

async def main():
    await asyncio.gather(handle_request('req-1'), handle_request('req-2'), handle_request('req-3'))
    # each task prints its own ID

asyncio.run(main())
```

```python
# fragment
var = ContextVar('var', default=None)
token = var.set(value)        # set in the current context; keep the token
var.get()                     # the current context's value
var.reset(token)              # restore the value from before set()
```

Uses include request IDs in log records, the current user, tracing spans (OpenTelemetry stores them this way), and per-request database sessions. The book uses one to log the client address in a server without passing it to every function. `asyncio.to_thread` copies the context into the thread, so the values are still visible there.

## Forcing an event loop iteration

A coroutine that loops without awaiting holds the thread:

```python
# sketch
async def busy():
    for chunk in chunks:
        process(chunk)           # never awaits, so nothing else runs
```

`await asyncio.sleep(0)` suspends the coroutine for one loop iteration, which lets other ready tasks and callbacks run, and then resumes it:

```python
# sketch
async def cooperative():
    for i, chunk in enumerate(chunks):
        process(chunk)
        if i % 100 == 0:
            await asyncio.sleep(0)   # let other tasks run
```

Without an `await`, the coroutine never gives up control. `sleep(0)` is fine for occasional work in small chunks. Sustained CPU work still belongs in a process pool.

## Task introspection

```python
# fragment
task = asyncio.current_task()            # the task running this code
print(task.get_name())

for t in asyncio.all_tasks():            # every unfinished task on this loop
    print(t.get_name(), t.done())

task = asyncio.create_task(worker(), name='order-worker-1')   # names show up in logs and debug output
```

`python -m asyncio ps PID` and `pstree PID` (3.14+) print the tasks of a running process and what each one is awaiting.

## Other event loop implementations

The event loop is replaceable. uvloop is a drop-in loop built on libuv (the library under Node.js) and written in Cython. It is often two to four times faster than the default loop for network-heavy code. Uvicorn uses it automatically when it is installed.

```python
# needs: uvloop
import asyncio
import uvloop

async def main():
    print(type(asyncio.get_running_loop()))   # <class 'uvloop.Loop'>

asyncio.run(main(), loop_factory=uvloop.new_event_loop)   # 3.12+
# or: uvloop.run(main())
```

The book installs uvloop with `asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())`. Event-loop policies are deprecated from 3.14 and are due for removal in 3.16, so pass a `loop_factory` instead.

## A custom event loop

The book builds a small event loop to show that `await` is a generator underneath. A coroutine runs until it reaches an object whose `__await__` method yields. That yielded value travels up to whoever called `coro.send()`, which is the loop. The loop decides when to resume the coroutine and with what value.

A loop that understands one kind of request, "wake me at time T", fits in a few lines:

```python
import heapq
import itertools
import time

class Sleep:
    """A custom awaitable. Awaiting it yields a request to the loop."""
    def __init__(self, seconds: float):
        self.wake_at = time.monotonic() + seconds

    def __await__(self):
        yield self                         # suspend: hand this object to the loop

def run(*coros):
    ready = list(coros)                    # coroutines that can run now
    sleeping = []                          # heap of (wake_at, seq, coroutine)
    seq = itertools.count()
    while ready or sleeping:
        if not ready:                      # nothing to run: block until the next timer
            wake_at, _, coro = heapq.heappop(sleeping)
            time.sleep(max(0.0, wake_at - time.monotonic()))
            ready.append(coro)
        coro = ready.pop(0)
        try:
            request = coro.send(None)      # run until the next yield
        except StopIteration:
            continue                       # the coroutine finished
        heapq.heappush(sleeping, (request.wake_at, next(seq), coro))

async def tick(name: str, n: int, every: float):
    for i in range(n):
        print(name, i)
        await Sleep(every)

run(tick('a', 3, 0.1), tick('b', 2, 0.15))   # a and b interleave; total ≈ 0.3 s
```

asyncio's own loop does the same thing on a larger scale. A task calls `coro.send()`. The coroutine yields a `Future`, which the task registers a callback on. When the future completes, the callback schedules the task to run again. In place of `time.sleep`, the loop blocks in `selector.select(timeout)`, so socket readiness wakes tasks as well as timers. The book's full version adds custom futures, wraps sockets so that `await` on a read registers the socket with a selector, and runs a small echo server on the result.

## Low-level scheduling

```python
import asyncio

def callback(label: str):
    print('callback', label)

async def main():
    loop = asyncio.get_running_loop()
    loop.call_soon(callback, 'soon')                     # on the next iteration
    loop.call_later(0.2, callback, 'later')              # after 0.2 s
    loop.call_at(loop.time() + 0.3, callback, 'at')      # at an absolute loop time
    await asyncio.sleep(0.4)

asyncio.run(main())
```

These schedule plain functions, not coroutines. `asyncio.sleep` is a future completed by `call_later`, and `create_task` schedules a task's first step with `call_soon`. From another thread, use `loop.call_soon_threadsafe`.

Get the loop with `asyncio.get_running_loop()` inside a coroutine. `asyncio.get_event_loop()` with no running loop warns on 3.12 and 3.13 and raises `RuntimeError` from 3.14.

## `asyncio.run` vs. `loop.run_until_complete`

| | `asyncio.run(coro)` | `loop.run_until_complete(coro)` |
|---|---|---|
| Event loop | Creates a new one every call | Uses a loop you created |
| When it finishes | Cancels leftover tasks, shuts down async generators and the default executor, closes the loop | Leaves the loop open |
| Use for | Program entry points | Frameworks and tests that manage the loop |

Since 3.11, `asyncio.Runner` keeps one loop for several `run()` calls with the same cleanup as `asyncio.run`. It replaces most uses of `run_until_complete`.

## Summary

| Need | API |
|---|---|
| Accept sync or async callbacks | `inspect.isawaitable(result)` |
| Per-task state | `contextvars.ContextVar` |
| Give other tasks a turn | `await asyncio.sleep(0)` |
| A faster loop | `asyncio.run(main(), loop_factory=uvloop.new_event_loop)` or `uvloop.run` |
| Schedule plain callbacks | `loop.call_soon`, `call_later`, `call_at` |
| Inspect running work | `asyncio.current_task()`, `asyncio.all_tasks()`, `python -m asyncio ps` |

## Takeaways
- `ContextVar` is the asyncio replacement for thread-locals: each task sees its own value.
- `await asyncio.sleep(0)` hands control back to the loop for one iteration.
- uvloop is a drop-in faster loop. Install it with `loop_factory`, not a policy.
- `await` is built on generators: a coroutine yields a request (a future), and the loop resumes it when the request completes. A toy loop with one custom awaitable shows the whole mechanism.

## Interview questions

1. Why does `threading.local()` give wrong results in an asyncio web server?
   <details><summary>Answer</summary>

   All tasks run on the same thread, so they share one thread-local value. A request handler that sets "current user" and then awaits can resume to find another request's value. `ContextVar` fixes this because each task has its own copy of the context.

   </details>

2. What does `await` actually do?
   <details><summary>Answer</summary>

   It calls the awaitable's `__await__` and delegates to it like `yield from`. When the chain reaches a bare `yield` (in asyncio, an unfinished `Future` yielding itself), control returns to the task's `send()` call in the event loop. The task adds a done-callback to the future, and when the future completes, the loop calls `send()` again to resume the coroutine with the result.

   </details>

3. When would you add `await asyncio.sleep(0)` to a coroutine, and when is it the wrong fix?
   <details><summary>Answer</summary>

   Add it to a loop that does small amounts of synchronous work per iteration (parsing a large but already-downloaded payload, for example) so other tasks get regular turns. It is the wrong fix for heavy computation: total CPU time is unchanged and the loop is still busy, so move that work to a process pool.

   </details>
