# Chapter 10: Microservices

## Core idea
The chapter builds a backend-for-frontend (BFF) with aiohttp: one service that calls several downstream services concurrently and combines their answers for one page. Calling many services means some of them will be slow or down, so the chapter adds the resilience patterns asyncio code needs: timeouts and partial results, retries, and a circuit breaker.

## The backend-for-frontend pattern

A BFF is an API layer for one client (the web app, the mobile app) that gathers data from several backend services and returns it in the shape the client needs. The client makes one request instead of five.

```
Client → BFF → [product service, inventory service, favorites service, cart service]
```

The book's BFF serves a product listing page. Products are required. Inventory, the user's favorites, and the cart improve the page but are optional. The calls run concurrently, each with a timeout, and the page is returned with whatever arrived:

```python
# fragment
import asyncio
import aiohttp
from aiohttp import web

async def get_json(session: aiohttp.ClientSession, url: str):
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=1.0)) as r:
        r.raise_for_status()
        return await r.json()

async def product_page(session: aiohttp.ClientSession, user_id: int) -> dict:
    products = asyncio.create_task(get_json(session, 'http://products/products'))
    favorites = asyncio.create_task(get_json(session, f'http://favorites/users/{user_id}'))
    cart = asyncio.create_task(get_json(session, f'http://cart/users/{user_id}'))

    done, pending = await asyncio.wait([products, favorites, cart], timeout=1.0)
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)   # let the cancellations finish

    if products not in done or products.exception():
        raise web.HTTPServiceUnavailable()               # required data is missing

    def optional(task):
        return task.result() if task in done and not task.exception() else None

    return {'products': products.result(),
            'favorites': optional(favorites),           # None: show the page without them
            'cart': optional(cart)}
```

Awaiting the cancelled tasks lets each one run its cleanup (releasing its connection) before the handler returns, the same "cancel, then await" step as the shutdown code in Chapter 3. The session is created once at startup and shared. A session per request opens new connections for every call.

## Retries with exponential back-off

Transient failures (a dropped connection, a brief overload) often succeed on retry. Exponential back-off doubles the wait after each failure so a struggling service gets room to recover. Random jitter spreads the retries of many clients so they do not arrive together.

```python
import asyncio
import random

import aiohttp

async def fetch_with_retry(session: aiohttp.ClientSession, url: str,
                           attempts: int = 4, base_delay: float = 0.1) -> dict:
    for attempt in range(attempts):
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=1.0)) as r:
                r.raise_for_status()
                return await r.json()
        except (aiohttp.ClientError, TimeoutError):
            if attempt == attempts - 1:
                raise
            delay = base_delay * 2 ** attempt
            await asyncio.sleep(random.uniform(0, delay))   # "full jitter"
```

| Failure | Wait before the next attempt |
|---|---|
| Attempt 1 fails | up to 0.1 s |
| Attempt 2 fails | up to 0.2 s |
| Attempt 3 fails | up to 0.4 s |
| Attempt 4 fails | the error is raised |

Retry only operations that are safe to repeat (GET, or writes with an idempotency key), and only errors that may clear up: timeouts, connection errors, 502, 503, 504. A 400 or 404 will fail again.

## Circuit breaker

Retries help with brief failures. When a service is down, retrying every request wastes time and adds load to a service that is already failing. A circuit breaker counts failures. After too many it opens and fails every call at once, without touching the network, for a cool-down period. Then it lets a trial call through to see whether the service has recovered.

```
CLOSED ──(failure threshold reached)──▶ OPEN ──(reset timeout passes)──▶ HALF-OPEN
   ▲                                      ▲                                  │
   │                                      └────────(trial call fails)────────┤
   └───────────────────────(trial call succeeds)─────────────────────────────┘
```

| State | Behaviour |
|---|---|
| Closed | Calls go through; consecutive failures are counted |
| Open | Calls fail at once with `CircuitOpenError` |
| Half-open | One trial call goes through; success closes the circuit, failure reopens it |

```python
import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar('T')

class CircuitOpenError(Exception):
    pass

class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_timeout: float = 30.0):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.failures = 0
        self.opened_at: float | None = None      # None means closed
        self.trial_running = False

    async def call(self, fn: Callable[..., Awaitable[T]], *args, **kwargs) -> T:
        is_trial = False
        if self.opened_at is not None:
            waited = time.monotonic() - self.opened_at
            if waited < self.reset_timeout or self.trial_running:
                raise CircuitOpenError('failing fast')
            self.trial_running = is_trial = True  # half-open: let this one call through
        try:
            result = await fn(*args, **kwargs)
        except Exception:
            self.failures += 1
            if is_trial or self.failures >= self.failure_threshold:
                self.opened_at = time.monotonic() # open, or reopen after a failed trial
            raise
        else:
            self.failures = 0
            self.opened_at = None                 # closed
            return result
        finally:
            if is_trial:
                self.trial_running = False
```

The breaker takes a function and its arguments, not a coroutine object. If it took a coroutine, failing fast would leave that coroutine never awaited, and Python would warn about it. The `trial_running` flag means only one request probes the service while the circuit is half-open.

The book's version also applies a timeout to each call and counts failures within a time window. Libraries such as `aiobreaker` and `purgatory` provide breakers with those options.

## Combining retries and the breaker

Put the retries inside the breaker:

```python
# fragment
inventory_breaker = CircuitBreaker(failure_threshold=3, reset_timeout=30.0)

async def get_inventory(session, product_id: int):
    try:
        return await inventory_breaker.call(
            fetch_with_retry, session, f'http://inventory/products/{product_id}')
    except (CircuitOpenError, aiohttp.ClientError, TimeoutError):
        return None                               # optional data: degrade, don't fail
```

The breaker then counts one failure per request after its retries are used up, instead of one per attempt. When the circuit opens, requests skip both the retries and the network.

## Takeaways
- A BFF fans out downstream calls concurrently. Give every call a timeout, and decide which data is required and which can be dropped.
- Retry with exponential back-off and jitter, and only for idempotent requests and errors that may clear up.
- A circuit breaker stops calls to a failing service and probes it with one call before closing again.
- Async code makes this more urgent: one async BFF can send thousands of concurrent requests to a service that is already struggling.

## Interview questions

1. Why add jitter to exponential back-off?
   <details><summary>Answer</summary>

   Without it, every client that failed at the same moment retries at the same moments (0.1 s, 0.2 s, 0.4 s later), so the recovering service gets synchronized bursts, a thundering herd. Random jitter spreads the retries over each interval and smooths the load.

   </details>

2. A downstream service is down and your async gateway's latency rises to its 30-second timeout on every request. What would you change?
   <details><summary>Answer</summary>

   Shorten the timeout to what the page can tolerate, add a circuit breaker so calls fail at once after a few failures, and treat the service's data as optional where possible, returning a partial response or a cached value. Also check that pending tasks are cancelled on timeout so they don't pile up.

   </details>

3. Should the circuit breaker wrap the retry loop, or should each retry go through the breaker?
   <details><summary>Answer</summary>

   Usually the breaker wraps the retry loop. Then one logical request counts as one failure, and an open circuit skips the retries entirely. If each attempt passes through the breaker, one request can trip it alone, and retries continue against a circuit that is already open.

   </details>
