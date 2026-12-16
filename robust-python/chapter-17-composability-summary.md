# Chapter 17: Composability

## Core idea
Composable code is built from small pieces with few dependencies, so later developers can recombine them for problems nobody anticipated. The main technique is to separate mechanism (how something is done) from policy (what the business wants done).

## What is composability?
> Build small, discrete, reusable pieces. Future developers pick what they need and combine them.

Like a spice rack: individual spices are simple, but their combinations create infinite variety. A non-composable "all-in-one spice blend" is convenient for one dish but useless for everything else.

### Benefits
- Small components → easier to read and understand in isolation
- Fewer dependencies → fewer ripple effects when things change
- No embedded business logic → components can solve problems you never anticipated

## Policy vs. mechanism

A foundational composability principle from Eric Raymond:
- Mechanism: *how* something is done (the reusable primitive)
- Policy: *what* is done with it (the specific business rule)

Keep mechanisms separate from policies:
```python
# Mechanism: how to retry (reusable)
import time

def retry(fn, max_attempts: int, delay: float, *, retry_on: tuple[type[Exception], ...]):
    if max_attempts < 1:
        raise ValueError("max_attempts must be positive")
    for attempt in range(max_attempts):
        try:
            return fn()
        except retry_on:
            if attempt == max_attempts - 1:
                raise  # preserve the last error
            time.sleep(delay)

# Policy: what to retry, and which failures are transient
retry(fetch_menu_data, max_attempts=3, delay=1.0, retry_on=(TimeoutError,))
```
The retry mechanism knows nothing about menus or which failures are transient; callers supply that policy. Retry only idempotent operations (or use idempotency keys). Production code may also need backoff, jitter, and a deadline.

## Composing on a smaller scale

### Composing functions
Use higher-order functions and function composition:
```python
from functools import reduce

def compose(*fns):
    return reduce(lambda f, g: lambda x: f(g(x)), fns)

normalize = compose(strip_whitespace, lowercase, remove_punctuation)
# compose(f, g, h)(x) == f(g(h(x))): remove_punctuation runs first
```
- Each function does one thing
- Combinations create complex behaviors without monolithic functions
- Easier to test each step in isolation

Partial application with `functools.partial`:
```python
from functools import partial

add_tax = partial(apply_rate, rate=0.08)
# add_tax is now reusable as a single-argument function
```

### Composing algorithms
Use the Strategy pattern and iterator chaining (`itertools`) to compose processing pipelines:
```python
import itertools

pipeline = itertools.chain(
    filter(is_vegetarian, dishes),
    map(apply_discount, featured_dishes)
)
```
- Small, single-purpose functions chained together
- Each step is independently testable and reusable
- Adding a new step doesn't require modifying existing ones

## Non-composable design: signs to watch for
- God functions: one function that does 10 things
- Deep nesting: logic buried 5 levels in
- Global state: functions that depend on shared mutable state
- Hard-coded dependencies: functions that create their own dependencies instead of accepting them

## A production retry

The retry mechanism in this chapter is fine for teaching. In production, add exponential backoff with jitter (so many clients do not retry in lockstep) and a total deadline. The `tenacity` library expresses the same separation of mechanism and policy:

```python
from tenacity import retry, retry_if_exception_type, stop_after_delay, wait_random_exponential

@retry(
    retry=retry_if_exception_type((TimeoutError, ConnectionError)),   # policy: what is transient
    wait=wait_random_exponential(multiplier=0.5, max=30),             # backoff with jitter
    stop=stop_after_delay(300),                                       # give up after 5 minutes
    reraise=True,
)
def fetch_vendor_page(url: str) -> bytes: ...
```

Retries are safe only for idempotent operations. Retrying a non-idempotent write (an append, a payment) can apply it twice.

## Interview questions

1. Explain policy versus mechanism with an example from your work.
   <details><summary>Answer</summary>

   A retry helper is a mechanism: it knows how to call a function again with backoff. Which exceptions are transient, how long to keep trying, and whether the call is safe to repeat are policies that belong to the caller. Keeping them apart lets the same helper serve a vendor API client and a database writer with different rules.

   </details>

2. Why do retries need jitter?
   <details><summary>Answer</summary>

   Without it, every client that failed at the same moment retries at the same moments, so the recovering service gets synchronized waves of load and may fail again. Random jitter spreads the retries out.

   </details>
