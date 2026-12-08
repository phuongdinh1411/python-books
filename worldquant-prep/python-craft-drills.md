# Python Craft Drills — Decorators, Context Managers, Generators, and Data Models

[Guide index](README.md) · [Rapid-fire fundamentals](rapid-fire-fundamentals.md#2-python-language) · [Code-review drills](code-review-drills.md) · [Practice log](interview-practice.md#progress-tracker)

A senior Python interview often asks for a small, idiomatic building block rather than an algorithm: a retry decorator, a safe file writer, a streaming parser, a validated field. These drills cover the language features those tasks rely on. Each reference solution is a tested `# runnable` block in the documentation harness.

## In 60 seconds

- **Decorators:** a function that takes a function and returns a wrapper; use `functools.wraps`, and inject `sleep`/`clock` so the behaviour is testable without waiting.
- **Retry only what is safe:** retry transient, idempotent failures with capped exponential backoff and jitter; re-raise the last error.
- **Context managers guarantee cleanup:** code after `yield` in `@contextmanager` runs only on success unless it is in `finally` or an `except` that re-raises.
- **Atomic publish:** write to a temporary file in the same directory, then `os.replace`; readers see the old file or the new one, never half of one.
- **Generators stream:** each stage pulls one item at a time, so memory stays bounded and an infinite source still works; a generator can be consumed only once.
- **Data model hooks:** descriptors (`__set_name__`, `__get__`, `__set__`) validate every assignment; frozen dataclasses give hashable value objects; `__len__` and `__getitem__` plus `collections.abc.Sequence` give a container the built-in protocol.

**Do not confuse**

| Pair | Difference |
|---|---|
| `@decorator` vs `@decorator(...)` | The first receives the function; the second is a call that returns the decorator |
| `contextmanager` vs `__exit__` returning `True` | A generator-based manager re-raises unless you catch the error; a truthy `__exit__` return *suppresses* the exception |
| Generator vs list | Lazy, single pass, O(1) memory per stage vs materialized, reusable, O(n) memory |
| Data vs non-data descriptor | Defines `__set__` (wins over the instance `__dict__`) vs only `__get__` (the instance `__dict__` wins) |
| `__post_init__` vs descriptor validation | Checks once at construction vs checks on every assignment |
| `Decimal("0.1")` vs `Decimal(0.1)` | Exactly one tenth vs the binary float's long expansion |

**Priority:** Must — Drills 1, 2, 3 · Should — 4, 5 · Later — 6 and the follow-ups

> **Say this in the interview:** "I'll inject the clock and the sleep function so the retry logic is testable in microseconds, and I'll retry only errors that are both transient and safe to repeat."

## How to practise

Give each drill 20–25 minutes. Read the contract, write the code and at least three tests from a blank file, then open the reference. Compare the edge cases you tested with the ones it tests.

## 1. Retry decorator with backoff and jitter

**Contract:** `@retry(attempts=3, base_delay=0.1, max_delay=2.0, retry_on=(ConnectionError, TimeoutError))` retries the wrapped call on the listed exceptions only. Before retry *k*, it sleeps a random time in `[0, min(max_delay, base_delay · 2^(k-1))]` ("full jitter"). After the last attempt it re-raises the last exception. The wrapper keeps the function's name and docstring.

```python
@retry(attempts=4, retry_on=(ConnectionError,))
def fetch_reference_data(day): ...
```

<details><summary>Reference solution and tests</summary>

```python
# runnable
import functools
import inspect
import random
import time


def retry(*, attempts=3, base_delay=0.1, max_delay=2.0,
          retry_on=(ConnectionError, TimeoutError), sleep=time.sleep, rng=random.random):
    if attempts < 1:
        raise ValueError("attempts must be at least 1")

    def decorate(func):
        # Calling these returns a coroutine or generator immediately, so the
        # failure would surface after the wrapper has returned: nothing retries.
        if inspect.iscoroutinefunction(func) or inspect.isgeneratorfunction(func):
            raise TypeError("retry wraps plain functions; write an async variant")

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on:
                    if attempt == attempts:
                        raise
                    sleep(min(max_delay, base_delay * 2 ** (attempt - 1)) * rng())
        return wrapper
    return decorate


delays = []
calls = []

@retry(attempts=4, base_delay=1.0, max_delay=3.0, sleep=delays.append, rng=lambda: 1.0)
def flaky(day):
    """Fail three times, then succeed."""
    calls.append(day)
    if len(calls) < 4:
        raise ConnectionError("transient")
    return f"data for {day}"

assert flaky("2026-01-05") == "data for 2026-01-05"
assert delays == [1.0, 2.0, 3.0]  # 1, 2, then capped at 3
assert flaky.__name__ == "flaky" and flaky.__doc__ == "Fail three times, then succeed."

@retry(attempts=5, sleep=delays.append)
def rejected():
    raise ValueError("bad request")  # not transient: fail immediately

delays.clear()
try:
    rejected()
except ValueError:
    assert delays == []
else:
    raise AssertionError("ValueError was retried or swallowed")

@retry(attempts=2, sleep=lambda _: None)
def always_down():
    raise TimeoutError("still down")

try:
    always_down()
except TimeoutError as error:
    assert str(error) == "still down"
else:
    raise AssertionError("final failure was swallowed")

try:
    @retry()
    async def fetch_async():
        raise ConnectionError("transient")
except TypeError:
    pass
else:
    raise AssertionError("async function accepted; it would never be retried")
```

**Why it works:** the decorator factory captures the policy, `decorate` captures the function, and `wrapper` runs the attempts. `except retry_on` accepts a tuple of exception classes, so anything else propagates at once. A bare `raise` on the final attempt keeps the original traceback.

**Trap:** retrying a non-idempotent call (placing an order, appending a row) can duplicate its effect; pair retries with an idempotency key. Without jitter, many clients that failed together retry together. Decorating an `async def` with this wrapper would silently never retry, because the call returns a coroutine before anything fails; the reference rejects it.

</details>

**Follow-up:** an `async` version (`await asyncio.sleep`) that never retries `asyncio.CancelledError`; a total deadline across all attempts.

## 2. Atomic file write as a context manager

**Contract:** `with atomic_write(path) as handle:` yields a text file handle. If the block succeeds, the file at `path` is replaced in one step with the new content. If the block raises, `path` keeps its old content, no temporary file is left behind, and the exception propagates.

```python
with atomic_write("universe.csv") as out:
    out.write(render_universe())
```

<details><summary>Reference solution and tests</summary>

```python
# runnable
import contextlib
import os
import tempfile
from pathlib import Path


def _target_mode(path):
    try:
        return path.stat().st_mode & 0o7777  # keep an existing file's permissions
    except FileNotFoundError:
        umask = os.umask(0)  # read the umask; not thread-safe, fine for a CLI job
        os.umask(umask)
        return 0o666 & ~umask  # what open() would have created


@contextlib.contextmanager
def atomic_write(path, encoding="utf-8"):
    path = Path(path)
    mode = _target_mode(path)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding=encoding) as handle:
            os.fchmod(handle.fileno(), mode)  # mkstemp creates files as 0600
            yield handle
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
        if os.name == "posix":  # make the rename itself durable
            dir_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temp_name)
        raise


with tempfile.TemporaryDirectory() as directory:
    target = Path(directory) / "universe.csv"
    target.write_text("old\n", encoding="utf-8")

    target.chmod(0o644)

    with atomic_write(target) as out:
        out.write("new\n")
    assert target.read_text(encoding="utf-8") == "new\n"
    assert target.stat().st_mode & 0o777 == 0o644  # not mkstemp's 0600

    try:
        with atomic_write(target) as out:
            out.write("half")
            raise RuntimeError("renderer crashed")
    except RuntimeError:
        pass
    else:
        raise AssertionError("exception was suppressed")
    assert target.read_text(encoding="utf-8") == "new\n"
    assert sorted(p.name for p in Path(directory).iterdir()) == ["universe.csv"]
```

**Why it works:** `mkstemp` creates a unique file in the target's directory, so `os.replace` is a same-filesystem rename, which POSIX guarantees is atomic (Python documents no such guarantee on Windows). `mkstemp` creates the file readable only by its owner, so the code copies the old file's mode, or the umask default for a new file, before publishing. The `except BaseException` block cleans up after any failure, including `KeyboardInterrupt`, and re-raises.

**Trap:** writing straight to `path` lets a crash leave a truncated file that readers trust. Without `fsync`, a power loss can still lose data that `os.replace` made visible, and without fsyncing the directory it can lose the rename itself. Forgetting the mode is the quieter bug: the swap succeeds and every other reader gets `PermissionError`.

</details>

**Follow-up:** add binary mode; explain why the same pattern does not make an object-store upload atomic (use a manifest or conditional write instead, as in [Week 1](week-01-storage-lakehouse.md)).

## 3. Streaming generator pipeline

**Contract:** parse `instrument,price,qty` lines lazily, skip and record malformed lines by line number, keep one instrument, and yield the notional (`price × qty`) of each batch of *n* trades. Memory must not depend on input size; an infinite input must work.

```python
errors = []
for notional in batch_notional(only("A", parse_trades(lines, errors)), size=1000):
    publish(notional)
```

<details><summary>Reference solution and tests</summary>

```python
# runnable
import io
from itertools import batched, count, islice


def parse_trades(lines, errors):
    for number, line in enumerate(lines, start=1):
        try:
            instrument, price, qty = line.rstrip("\n").split(",")
            trade = instrument, int(price), int(qty)
        except ValueError:
            errors.append(number)
        else:
            # Yield outside the try: an exception thrown into the generator at
            # the yield must not be mistaken for a bad input line.
            yield trade


def only(instrument, trades):
    return (trade for trade in trades if trade[0] == instrument)


def batch_notional(trades, size):
    for batch in batched(trades, size):
        yield sum(price * qty for _, price, qty in batch)


source = io.StringIO("A,100,2\nB,50,1\nA,bad,3\nA,101,1\nA,99,4\n")
errors = []
assert list(batch_notional(only("A", parse_trades(source, errors)), size=2)) == [301, 396]
assert errors == [3]

endless = (f"A,{100 + i % 3},1\n" for i in count())  # an infinite source
first_two = list(islice(batch_notional(parse_trades(endless, []), size=3), 2))
assert first_two == [303, 303]

once = only("A", [("A", 1, 1)])
assert list(once) == [("A", 1, 1)] and list(once) == []  # a generator is single-pass

probe = parse_trades(io.StringIO("A,1,1\nA,2,2\n"), probe_errors := [])
next(probe)
try:
    probe.throw(ValueError("from the consumer"))
except ValueError:
    assert probe_errors == []  # not recorded as a bad input line
else:
    raise AssertionError("thrown exception was swallowed")
```

**Why it works:** every stage pulls one item from the previous one, so only the current batch is held in memory, and `islice` stops the infinite source after two batches. `itertools.batched` (Python 3.12+) yields tuples of up to `size` items; the last batch may be shorter.

**Trap:** `errors` is passed in explicitly. A mutable default such as `errors=[]` would be shared by every call. Wrapping a stage in `list(...)` silently turns a streaming pipeline back into a full load.

</details>

**Follow-up:** close the underlying file when the consumer stops early (a `try/finally` inside the generator, or `contextlib.closing`); report error *counts* per reason instead of every line number for huge inputs.

## 4. Descriptor that validates every assignment

**Contract:** a reusable `PositiveInt` field for classes: assigning anything other than a positive `int` raises `ValueError` naming the field, both in `__init__` and on later assignment. `bool` is rejected even though it subclasses `int`. Each instance stores its own value.

```python
class Order:
    price_ticks = PositiveInt()
    quantity = PositiveInt()
```

<details><summary>Reference solution and tests</summary>

```python
# runnable
class PositiveInt:
    def __set_name__(self, owner, name):
        self.name = name
        self.storage = f"_{name}"

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return getattr(obj, self.storage)

    def __set__(self, obj, value):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{self.name} must be a positive int, got {value!r}")
        setattr(obj, self.storage, value)


class Order:
    price_ticks = PositiveInt()
    quantity = PositiveInt()

    def __init__(self, price_ticks, quantity):
        self.price_ticks = price_ticks
        self.quantity = quantity


first, second = Order(10_050, 3), Order(9_990, 7)
assert (first.price_ticks, second.price_ticks) == (10_050, 9_990)
for bad in (0, -1, 2.5, True, "5"):
    try:
        first.quantity = bad
    except ValueError as error:
        assert "quantity" in str(error)
    else:
        raise AssertionError(f"accepted {bad!r}")
assert first.quantity == 3
assert isinstance(Order.quantity, PositiveInt)  # class access returns the descriptor
first.__dict__["quantity"] = -5  # a data descriptor wins over the instance dict
assert first.quantity == 3
```

**Why it works:** `__set_name__` tells each descriptor its attribute name, so one class serves many fields. Because `PositiveInt` defines `__set__`, it is a *data* descriptor and takes precedence over the instance's `__dict__` on lookup.

**Trap:** storing the value on the descriptor itself (`self.value = value`) shares one value across all instances. `isinstance(True, int)` is true, so the check uses `type(value) is not int`.

</details>

**Follow-up:** compare with `property` (one attribute, written per class) and with a dataclass `__post_init__` (validates once, not on later assignment).

## 5. Immutable value object: `Money`

**Contract:** `Money(amount: Decimal, currency: str)` is immutable, hashable, and comparable by value. It rejects floats and malformed currency codes, adds only within the same currency, and rounds half-to-even to a given number of places.

```python
fee = Money(Decimal("0.10"), "USD") + Money(Decimal("0.20"), "USD")
```

<details><summary>Reference solution and tests</summary>

```python
# runnable
import dataclasses
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self):
        if not isinstance(self.amount, Decimal):
            raise TypeError("amount must be a Decimal; binary floats are inexact")
        if not self.amount.is_finite():  # NaN != NaN would break equality and dict keys
            raise ValueError(f"amount must be finite: {self.amount!r}")
        if not (len(self.currency) == 3 and self.currency.isascii()
                and self.currency.isalpha() and self.currency.isupper()):
            raise ValueError(f"invalid currency code: {self.currency!r}")

    def __add__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise ValueError(f"cannot add {other.currency} to {self.currency}")
        return Money(self.amount + other.amount, self.currency)

    def rounded(self, places=2):
        return Money(self.amount.quantize(Decimal(1).scaleb(-places), ROUND_HALF_EVEN),
                     self.currency)


def usd(text):
    return Money(Decimal(text), "USD")

assert usd("0.10") + usd("0.20") == usd("0.30")
assert 0.1 + 0.2 != 0.3
assert {usd("0.30"): "fee"}[usd("0.3")] == "fee"  # equal Decimals hash equally
assert usd("0.125").rounded() == usd("0.12") and usd("0.135").rounded() == usd("0.14")
assert sum([usd("1"), usd("2")], start=usd("0")) == usd("3")
for bad_call in (lambda: Money(0.1, "USD"), lambda: Money(Decimal(1), "usd"),
                 lambda: usd("NaN"), lambda: usd("Infinity"), lambda: Money(Decimal(1), "ÄÖÜ"),
                 lambda: usd("1") + Money(Decimal(1), "EUR"), lambda: usd("1") + 1):
    try:
        bad_call()
    except (TypeError, ValueError):
        pass
    else:
        raise AssertionError("invalid Money operation accepted")
try:
    usd("1").amount = Decimal(2)
except dataclasses.FrozenInstanceError:
    pass
else:
    raise AssertionError("Money is mutable")
```

**Why it works:** `frozen=True` blocks assignment and, with the generated `__eq__`, makes instances hashable; `slots=True` removes the per-instance `__dict__`. Returning `NotImplemented` lets Python raise the standard `TypeError` for `Money + 1`.

**Trap:** `sum(moneys)` starts from `0` and fails on `0 + Money`, so pass `start=`. `Decimal(0.1)` copies the float's binary error; build amounts from strings or integers.

</details>

**Follow-up:** multiply by an integer quantity; decide whether `Money(Decimal("0.30"))` and `Money(Decimal("0.3"))` should print the same.

## 6. A container that behaves like a built-in: `TimeSeries`

**Contract:** an immutable, time-sorted series of `(time, value)` points with unique times. It supports `len`, iteration, positional indexing and slicing (a slice returns a `TimeSeries`), `(time, value) in series` in O(log n), equality and hashing, `asof(t)` (the last point at or before `t`; `KeyError` before the first point), and `between(start, end)` over the half-open range `[start, end)`.

```python
series = TimeSeries([(30, 1.5), (10, 1.0), (20, 1.2)])
series.asof(25), series[-1], series.between(10, 30)
```

<details><summary>Reference solution and tests</summary>

```python
# runnable
from bisect import bisect_left, bisect_right
from collections.abc import Sequence


class TimeSeries(Sequence):
    def __init__(self, points=()):
        ordered = sorted(points)
        self._times = tuple(t for t, _ in ordered)
        self._values = tuple(v for _, v in ordered)
        if len(set(self._times)) != len(self._times):
            raise ValueError("duplicate timestamp")

    def __len__(self):
        return len(self._times)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return TimeSeries(zip(self._times[index], self._values[index]))
        return self._times[index], self._values[index]

    def __contains__(self, point):
        if not (isinstance(point, tuple) and len(point) == 2):
            return False
        time, value = point
        i = bisect_left(self._times, time)
        return i < len(self._times) and self._times[i] == time and self._values[i] == value

    def __eq__(self, other):
        if not isinstance(other, TimeSeries):
            return NotImplemented
        return (self._times, self._values) == (other._times, other._values)

    def __hash__(self):
        return hash((self._times, self._values))

    def __repr__(self):
        return f"TimeSeries({list(zip(self._times, self._values))!r})"

    def asof(self, time):
        i = bisect_right(self._times, time)
        if i == 0:
            raise KeyError(time)
        return self._values[i - 1]

    def between(self, start, end):
        return self[bisect_left(self._times, start):bisect_left(self._times, end)]


series = TimeSeries([(30, 1.5), (10, 1.0), (20, 1.2)])
assert len(series) == 3 and list(series) == [(10, 1.0), (20, 1.2), (30, 1.5)]
assert series[-1] == (30, 1.5) and series[1:] == TimeSeries([(20, 1.2), (30, 1.5)])
assert (20, 1.2) in series and (20, 9.9) not in series and 20 not in series
assert series.asof(25) == 1.2 and series.asof(30) == 1.5
assert series.between(10, 30) == TimeSeries([(10, 1.0), (20, 1.2)])
assert list(reversed(series))[0] == (30, 1.5)  # inherited from Sequence
assert series.index((20, 1.2)) == 1  # inherited, O(n)
assert len({series, TimeSeries([(10, 1.0), (20, 1.2), (30, 1.5)])}) == 1
for bad_call in (lambda: series.asof(5), lambda: TimeSeries([(1, 0), (1, 1)])):
    try:
        bad_call()
    except (KeyError, ValueError):
        pass
    else:
        raise AssertionError("invalid lookup or input accepted")
```

**Why it works:** `Sequence` supplies `__iter__`, `__reversed__`, `index`, and `count` from `__len__` and `__getitem__`. `__contains__` is overridden because the inherited version scans every item in O(n); bisecting on the time finds the point in O(log n) with the same meaning.

**Trap:** defining `__eq__` without `__hash__` makes instances unhashable. Mixing positional `series[1]` with time-based lookup in the same method recreates the `iloc`/`loc` confusion; keep time queries in named methods.

</details>

**Follow-up:** add `resample(step)` that returns the as-of value at each step; explain why the class stores tuples rather than lists.

## Sources

- Python documentation: [`functools.wraps`](https://docs.python.org/3/library/functools.html#functools.wraps), [`contextlib.contextmanager`](https://docs.python.org/3/library/contextlib.html#contextlib.contextmanager), [`os.replace`](https://docs.python.org/3/library/os.html#os.replace), [`itertools.batched`](https://docs.python.org/3/library/itertools.html#itertools.batched), the [descriptor guide](https://docs.python.org/3/howto/descriptor.html), [`dataclasses`](https://docs.python.org/3/library/dataclasses.html), [`decimal`](https://docs.python.org/3/library/decimal.html), and [`collections.abc`](https://docs.python.org/3/library/collections.abc.html).
- AWS Architecture Blog: [exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).
