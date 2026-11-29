# Chapter 17 – Iterators, Generators, and Classic Coroutines

## Core Idea
Python **groks** iterators: the iterator pattern is built deeply into the language. Generator functions are the idiomatic way to implement iterators. Classic coroutines (generators used with `.send()`) are the conceptual precursor to `async/await`.

## The Iterator Protocol
Python's `for` loop calls `iter(obj)` to get an iterator, then `next()` repeatedly:
```python
s = [1, 2, 3]
it = iter(s)
next(it)   # 1
next(it)   # 2
next(it)   # 3
next(it)   # StopIteration
```
An **iterable** has `__iter__`; an **iterator** has both `__iter__` (returns self) and `__next__`.

Reusable collections should return a fresh independent iterator from `__iter__`. Iterators are themselves iterable and return `self`; files, generators, and other one-shot streams legitimately combine both roles.

## Classic Iterator (verbose)
```python
class SentenceIterator:
    def __init__(self, words):
        self._words = words
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index >= len(self._words):
            raise StopIteration
        word = self._words[self._index]
        self._index += 1
        return word
```

## Generator Functions (Pythonic)
A function with `yield` returns a **generator object**:
```python
def sentence(text):
    for word in re.findall(r'\w+', text):
        yield word   # pauses here, sends value to caller
```
Each call to `next()` resumes from where it left off. No iterator class needed.

## Lazy Generators
```python
def sentence(text):
    pattern = re.compile(r'\w+')
    for match in pattern.finditer(text):
        yield match.group()   # produce one word at a time, no full list in memory
```

## Generator Expressions
```python
(x**2 for x in range(10))   # generator expression
list(x**2 for x in range(10))  # or pass directly to list/sum/etc.
```
Prefer generator expressions for simple cases; generator functions for anything complex.

## Standard Library Generator Functions
| Function | Effect |
|---|---|
| `itertools.count(start, step)` | Infinite counter |
| `itertools.cycle(it)` | Infinite cycle over iterable |
| `itertools.islice(it, stop)` | Lazy slice |
| `itertools.chain(*its)` | Concatenate iterables |
| `itertools.zip_longest(*its)` | Zip filling shorter with `fillvalue` |
| `itertools.product(*its)` | Cartesian product |
| `itertools.groupby(it, key)` | Group consecutive items by key |
| `itertools.takewhile(pred, it)` | Yield while predicate true |
| `itertools.dropwhile(pred, it)` | Skip while predicate true |
| `enumerate(it, start=0)` | `(index, item)` pairs |
| `map(f, it)` | Apply `f` to each item |
| `filter(pred, it)` | Keep items where `pred` is truthy |
| `zip(*its)` | Pair items from multiple iterables |

## Reducing Functions
Turn an iterable into a single value:
```python
sum, min, max, any, all   # built-ins
functools.reduce(f, it)   # general fold
```

## `yield from`
Delegates to a sub-generator, forwarding `next()`, `.send()`, and `.throw()`:
```python
def chain(*iterables):
    for it in iterables:
        yield from it

list(chain([1, 2], [3, 4]))  # [1, 2, 3, 4]
```
Also used to traverse nested structures:
```python
def flatten(tree):
    for item in tree:
        if isinstance(item, list):
            yield from flatten(item)
        else:
            yield item
```

## Classic Coroutines
Generators used as coroutines via `.send(value)`:
```python
def averager():
    total = 0.0
    count = 0
    average = None
    while True:
        value = yield average   # pauses; receives sent value
        total += value
        count += 1
        average = total / count

avg = averager()
next(avg)       # prime: advance to first yield
avg.send(10)    # 10.0
avg.send(30)    # 20.0
```
- Must be **primed** with `next()` or `.send(None)` before the first `.send(value)`
- `.throw(exc)` injects an exception at the `yield` point
- `.close()` raises `GeneratorExit` at the `yield`
- `StopIteration.value` holds the `return` value of the coroutine

Classic coroutines are the conceptual foundation of `async/await` — native coroutines (Chapter 21) replace them for async I/O.

## Exhaustion, laziness, and resource lifetime

A generator function call creates an iterator without running its body. `next()` starts or resumes it. After exhaustion, repeated iteration produces nothing; a generator is not a reusable collection. A generator expression evaluates its leftmost iterable expression immediately, while its element expression runs as values are requested.

Laziness does not guarantee bounded memory: `itertools.cycle` caches inputs, `tee` buffers values when consumers advance at different rates, and `product` materializes input pools. `groupby` groups consecutive keys, not all equal keys anywhere in the input, and its groups share the source iterator.

`return value` ends a generator with `StopIteration.value`; `yield from` can receive that value. Explicitly raising `StopIteration` inside a generator instead becomes `RuntimeError` (PEP 479). If a generator owns a resource, abandoning it early requires a clear closing policy; do not rely on prompt garbage collection.

## Iterator factories, delegation, and type parameters

`iter(callable, sentinel)` repeatedly invokes a zero-argument callable until its result equals the sentinel; the sentinel is not yielded. For binary reads, `iter(partial(stream.read, 4096), b'')` stops at EOF. Ownership of `stream` still needs an enclosing context manager.

The `Sentence` versions progress from indexed iteration to a separate iterator, a generator, lazy `re.finditer`, and a generator expression. Laziness avoids eagerly building every word, but does not imply the input text itself was streamed. For a floating arithmetic progression, calculating `begin + step * index` avoids accumulating error from repeated addition, though each result remains subject to floating-point rounding.

`Iterable[T]` promises an iterator factory; `Iterator[T]` also supports advancement; `Generator[YieldType, SendType, ReturnType]` describes the richer generator interface. Yielded and returned types are covariant; the sent type is contravariant because it is consumed. Use `Iterator[T]` when callers only need iteration.

A classic coroutine is primed with `next(coro)` before sending non-`None` values. In the returning averager, a sentinel ends collection and `return Result(...)` becomes `StopIteration.value`. `result = yield from averager()` receives that final result while delegating iteration and generator operations. Native `async def` coroutines belong to Chapter 21; they are not consumed with ordinary `for`.

### Focused example: receiving a classic coroutine's final result

`yield` sends intermediate values outward; `return` supplies the result of delegation. A consumer that only iterates the generator sees yielded values, not the final return.

```python
from collections.abc import Generator
from typing import NamedTuple

class Result(NamedTuple):
    count: int
    average: float | None

def averager() -> Generator[None, float | None, Result]:
    total = 0.0
    count = 0
    while True:
        value = yield
        if value is None:
            break
        total += value
        count += 1
    return Result(count, total / count if count else None)

def collect(results) -> Generator[None, float | None, None]:
    results.append((yield from averager()))

results = []
collector = collect(results)
assert next(collector) is None
assert collector.send(10.0) is None
assert collector.send(30.0) is None
try:
    collector.send(None)
except StopIteration:
    pass
else:
    raise AssertionError('collector did not finish')
assert results == [Result(2, 20.0)]
```

`None` is a domain-specific termination sentinel, so this version cannot also treat it as a numeric sample. The generator's yielded type is `None`, its input type includes the sentinel, and its return type is `Result`. The delegating generator receives that result and appends it before terminating. This is classic generator cooperation, not an asyncio task.

Source: pp. 596–618, 639–640, and 641–652. Detailed `.throw()` demonstrations are also omitted by the book and referred to its companion website.

## Worked example (standalone)

```python
from itertools import groupby

def running_totals(values):
    total = 0
    for value in values:
        total += value
        yield total
    return total

stream = running_totals([2, 3, 5])
assert iter(stream) is stream
assert next(stream) == 2
assert list(stream) == [5, 10]
assert list(stream) == []

def collect_total(values):
    final = yield from running_totals(values)
    yield ('final', final)

assert list(collect_total([2, 3])) == [2, 5, ('final', 5)]
groups = [(key, list(group)) for key, group in groupby('AABA')]
assert groups == [('A', ['A', 'A']), ('B', ['B']), ('A', ['A'])]
```

## Practice and self-check

1. Predict: what is a second `sum(g)` after the first `sum(g)` exhausts a generator of numbers?
2. Implement: a lazy filter-transform pipeline and test that it consumes only enough source items to produce its first result.
3. Decide: when should you materialize a generator as a list instead of keeping a lazy stream?

<details>
<summary>Answer cues</summary>

1. Zero, because the iterator is exhausted.
2. Instrument the source with a counter and inspect it after one `next()`.
3. When multiple independent passes, indexing, or a stable snapshot is required and memory usage is acceptable.

</details>

Related: [sequence versus iterator parameters](chapter-08-type-hints-in-functions-summary.md), [async iteration](chapter-21-asynchronous-programming-summary.md). Reference: [itertools](https://docs.python.org/3/library/itertools.html).

## Closing Thoughts
Python's iterator machinery is invisible in use but powerful when extended. Generator functions are almost always the right tool for custom iteration — they are simpler than iterator classes and lazy by design. `yield from` composes generators and is the backbone of coroutine delegation. Classic coroutines are largely superseded by `async def` but understanding them illuminates how `await` works internally.
