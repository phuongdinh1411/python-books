# Chapter 11: Synchronization

## Core idea
asyncio runs one coroutine at a time, so most of the races that threads suffer cannot happen. Races are still possible wherever a coroutine reads shared state, awaits, and then acts on what it read. The chapter shows such a race and the primitives that prevent it: `Lock`, `Semaphore` and `BoundedSemaphore`, `Event`, and `Condition`.

## Single-threaded races

Code between two `await`s runs without interruption. A race needs an `await` between reading shared state and acting on it.

```python
# sketch
user_sockets = {'Alice': socket_a, 'Bob': socket_b}

async def message_all():
    sends = [send(sock, 'Hello') for sock in user_sockets.values()]
    await asyncio.gather(*sends)          # suspended here, mid-broadcast

async def disconnect(username):
    sock = user_sockets.pop(username)
    sock.close()

# If disconnect('Alice') runs while message_all is suspended in gather,
# the pending send to socket_a writes to a closed socket and fails.
```

The same check-then-act shape appears with plain values:

```python
# sketch
async def withdraw(amount: int):
    global balance
    if balance >= amount:                 # check
        await record_in_ledger(amount)    # other withdrawals run here
        balance -= amount                 # act on a stale check: balance can go negative
```

With threads, a switch can happen between any two bytecodes. With asyncio, it can happen only at an `await`, so you can find every risky spot by reading the code.

## `asyncio.Lock`

A lock lets one coroutine at a time into a section.

```python
# fragment
lock = asyncio.Lock()

async def withdraw(amount: int):
    global balance
    async with lock:                      # other withdrawals wait here
        if balance >= amount:
            await record_in_ledger(amount)
            balance -= amount
```

`async with lock` is the same as:

```python
# fragment
await lock.acquire()
try:
    ...
finally:
    lock.release()
```

The socket race needs one lock that both coroutines share:

```python
# fragment
user_lock = asyncio.Lock()

async def message_all():
    async with user_lock:                 # hold it for the whole broadcast
        await asyncio.gather(*(send(s, 'Hello') for s in user_sockets.values()))

async def disconnect(username):
    async with user_lock:                 # waits until the broadcast finishes
        user_sockets.pop(username).close()
```

Holding a lock across slow network sends makes every disconnect wait for the slowest client. The lock-free alternative from Chapter 8 is often better: copy the dict before the first `await` and let failed sends report errors.

`asyncio.Lock` is not reentrant. A coroutine that acquires a lock it already holds waits forever.

### One primitive, one event loop
Before 3.10, a primitive bound to the current loop when it was created, so a module-level `Lock()` could attach to the wrong loop. Since 3.10, which also removed the `loop` parameter, it binds the first time it has to wait, so creating one at module level is fine. Sharing one primitive across event loops is still an error:

```python
import asyncio

lock = asyncio.Lock()                       # not bound to a loop yet

async def hold():
    async with lock:
        await asyncio.sleep(0.01)

async def main():
    await asyncio.gather(hold(), hold())    # contention binds the lock to this loop

asyncio.run(main())   # OK
asyncio.run(main())   # RuntimeError: <Lock ...> is bound to a different event loop
```

This usually comes from several `asyncio.run()` calls in one process, or from test frameworks that create a loop per test while a module-level lock persists.

## `asyncio.Semaphore`: capping concurrency

A semaphore lets up to `N` coroutines into a section at once. Use it to limit requests to an API or work against a resource.

```python
# fragment
sem = asyncio.Semaphore(10)

async def limited_fetch(session, url):
    async with sem:                       # at most 10 requests in flight
        async with session.get(url) as response:
            return await response.json()

# all 100 coroutines start, but at most 10 run the request at once
await asyncio.gather(*(limited_fetch(session, url) for url in urls))
```

A semaphore limits concurrency, not rate. Ten fast requests can still mean hundreds per second. For a requests-per-second limit, use a token bucket (for example the `aiolimiter` package).

A plain `Semaphore` lets you call `release()` more times than `acquire()`, which silently raises the limit. `asyncio.BoundedSemaphore` raises `ValueError` instead, and the book recommends it for that reason.

## `asyncio.Event`: signalling

An event is a flag that coroutines wait on. `set()` wakes every waiter, and later waiters return at once until `clear()` resets the flag.

```python
import asyncio

async def waiter(event: asyncio.Event, name: str):
    print(f'{name} waiting')
    await event.wait()
    print(f'{name} released')

async def setter(event: asyncio.Event):
    await asyncio.sleep(1)
    event.set()                           # wakes A and B together

async def main():
    event = asyncio.Event()
    await asyncio.gather(waiter(event, 'A'), waiter(event, 'B'), setter(event))

asyncio.run(main())
```

| Method | Effect |
|---|---|
| `event.set()` | Set the flag and wake all waiters |
| `event.clear()` | Reset the flag |
| `event.is_set()` | Read the flag |
| `await event.wait()` | Wait until the flag is set |

Typical uses are a shutdown signal, as in Chapter 3, and "the connection is ready" gates.

## `asyncio.Condition`: waiting for a state change

A `Condition` combines a lock with notification. A coroutine holds the lock, checks some shared state, and if the state is not what it needs, calls `wait()`. That releases the lock and sleeps until another coroutine calls `notify()`.

```python
# fragment
condition = asyncio.Condition()
items: list = []

async def consumer():
    async with condition:
        await condition.wait_for(lambda: items)   # loops: wait, re-check, wait...
        item = items.pop()
    process(item)                                 # outside the lock

async def producer(source):
    for item in source:
        async with condition:
            items.append(item)
            condition.notify()                    # wake one waiter
```

`wait_for(predicate)` is the short form of `while not predicate(): await condition.wait()`. The re-check matters: between the `notify()` and the waiter resuming, another coroutine may already have taken the item.

`notify(n=1)` wakes `n` waiters and `notify_all()` wakes all of them. Both must be called while holding the lock.

For the producer and consumer case above, an `asyncio.Queue` (Chapter 12) is simpler. Use a `Condition` when the state is more than "an item is available", such as "the connection is ready and fewer than five jobs are running".

## Summary

| Primitive | Purpose | A waiter resumes when |
|---|---|---|
| `Lock` | One coroutine at a time | The holder releases it |
| `Semaphore(N)`, `BoundedSemaphore(N)` | At most N at a time | A holder releases a slot |
| `Event` | A broadcast signal | The flag is set |
| `Condition` | Wait for any condition on shared state | It is notified and the condition holds |

## Takeaways
- An asyncio race needs an `await` between reading shared state and acting on it. Look for check-then-act across an `await`.
- Use `Lock` to make such a sequence exclusive. Keep slow I/O out of the locked section when you can, or copy the state first.
- Use `Semaphore` (preferably `BoundedSemaphore`) to cap concurrency. It does not limit rate.
- Use `Event` for one-to-many signals and `Condition` for waiting on a state change. Most code needs neither, because a queue or a snapshot avoids the shared state.

## Interview questions

1. "asyncio is single-threaded, so it has no race conditions." Is that right?
   <details><summary>Answer</summary>

   No. It has no races between two `await`s, because nothing else runs there. But any sequence that reads shared state, awaits, and then acts on what it read can interleave with another task. A balance check before an awaited ledger write is the classic case. A lock, or restructuring so the read and write happen with no `await` between them, fixes it.

   </details>

2. How do you limit an async scraper to 10 concurrent requests and to 50 requests per second?
   <details><summary>Answer</summary>

   A `Semaphore(10)` around each request caps concurrency. The rate needs a separate limiter, such as a token bucket (`aiolimiter.AsyncLimiter(50, 1)`), because a semaphore alone allows any number of requests per second if each one is fast. Use both, plus a bounded connection pool in the HTTP client.

   </details>

3. Why does `Condition.wait()` belong in a loop?
   <details><summary>Answer</summary>

   A notification means the state may have changed, not that it still holds when the waiter runs. Another coroutine can take the resource between `notify()` and the waiter reacquiring the lock, and `notify_all()` wakes waiters whose condition is not met. Re-check after every wake-up, or use `wait_for(predicate)`, which does the loop for you.

   </details>
