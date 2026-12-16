# Chapter 5: Iterators and generators

*High Performance Python, 3rd edition. Code: [05_iterators](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/05_iterators)*

A generator produces values one at a time, when they are asked for, instead of building them all first. The chapter shows how this saves memory, how it can also save time, and how chains of generators let you process data far larger than RAM. It also covers when laziness is the wrong choice.

## Lists against generators

The book's example produces Fibonacci numbers both ways:

```python
def fibonacci_list(num_items):
    numbers = []
    a, b = 0, 1
    while len(numbers) < num_items:
        numbers.append(a)
        a, b = b, a + b
    return numbers

def fibonacci_gen(num_items):
    a, b = 0, 1
    while num_items:
        yield a
        a, b = b, a + b
        num_items -= 1
```

Looping over 100,000 numbers from each:

| Version | Book's time | Book's memory | Measured here (peak memory, tracemalloc) |
|---|---|---|---|
| `fibonacci_list` | 227 ms | 418 MB | 467 MB |
| `fibonacci_gen` | 82 ms | about 0 MB | about 0 MB |

The list version keeps all 100,000 numbers alive at once, and Fibonacci numbers grow large: the 100,000th has about 20,900 digits. The generator keeps only `a` and `b`. It is also faster, because it never grows a list or allocates room for 100,000 pointers.

The saving only holds if you consume the values and let them go. `list(fibonacci_gen(100_000))` uses as much memory as the list version.

## How generators work

`for x in obj` calls `iter(obj)` to get an iterator, then calls `next()` on it until it raises `StopIteration`:

```python
# What a for loop does, written out
iterator = iter(obj)
while True:
    try:
        x = next(iterator)
    except StopIteration:
        break
    # loop body
```

A function containing `yield` returns a generator object when called. Each `next()` runs the function until the next `yield`, hands back the value, and pauses with all its local variables kept. When the function returns, the generator raises `StopIteration`. A list's `iter()` creates a separate list-iterator object. A generator is already an iterator, so `iter()` returns the generator itself.

A generator expression is the lazy form of a list comprehension: `[x * x for x in data]` builds a list, and `(x * x for x in data)` builds a generator.

## The trade-offs

A generator can be consumed only once:

```python
gen = (x * x for x in range(3))
print(list(gen))  # [0, 1, 4]
print(list(gen))  # []  (already exhausted)
```

It also has no `len()`, no indexing and no slicing (use `itertools.islice` instead). If several parts of a program need the same values, or need random access, keeping them in a list can be faster overall. You spend memory to avoid recomputing.

## Using a generator without undoing its benefit

To count Fibonacci numbers divisible by 3:

```python
# Builds a list of every match just to count it
divisible_by_three = len([n for n in fibonacci_gen(100_000) if n % 3 == 0])

# Counts without storing the matches
divisible_by_three = sum(1 for n in fibonacci_gen(100_000) if n % 3 == 0)
```

The book reports about 98 MB for the first version and close to nothing for the second. Measured here it was 117 MB against 0 MB, with both returning 25,000.

## Infinite sequences

A generator does not need an end:

```python
from itertools import islice, takewhile

def fibonacci():
    i, j = 0, 1
    while True:
        yield i
        i, j = j, i + j

print(list(islice(fibonacci(), 10)))     # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
below_5000 = takewhile(lambda x: x < 5000, fibonacci())
print(sum(1 for _ in below_5000))        # 20
```

The definition of the sequence lives in the generator, and the decision about how much of it to use lives in the code that consumes it.

## `itertools`

| Function | What it does |
|---|---|
| `islice(it, start, stop, step)` | slices any iterator, including an infinite one |
| `chain(a, b, ...)` | joins iterators end to end |
| `takewhile(pred, it)` | yields items until `pred` is false, then stops |
| `dropwhile(pred, it)` | skips items while `pred` is true, then yields the rest |
| `filterfalse(pred, it)` | yields items where `pred` is false |
| `groupby(it, key)` | groups consecutive items with the same key |
| `count()`, `cycle(it)`, `repeat(x)` | infinite counters and repeaters |

`groupby` only groups items that are next to each other, so the input must already be ordered by the key. Each group shares the underlying iterator, so read or copy a group before moving to the next.

## Example: finding anomalies in a large time series

The book's larger example handles 20 years of readings at one per second, about 630 million points, which will not fit comfortably in memory. Each stage is a generator:

```python
from itertools import filterfalse, groupby, islice
from operator import attrgetter
from scipy.stats import normaltest

def groupby_day(iterable):
    key = lambda row: row.date.day
    for day, data_group in groupby(iterable, key):
        yield list(data_group)                   # one day in memory at a time

def is_normal(data, threshold=1e-3):
    _, p_value = normaltest(tuple(map(attrgetter("value"), data)))
    return p_value >= threshold

def filter_anomalous_groups(data):
    yield from filterfalse(is_normal, data)

data = read_data("readings.csv")                 # a generator of Datum(date, value)
anomalies = filter_anomalous_groups(groupby_day(data))
first_five = islice(anomalies, 5)
```

Nothing runs until something iterates over `first_five`. At most one day's readings, 86,400 points, are in memory at a time. Reading stops as soon as five anomalous days are found. To change how the data is windowed, for example to a rolling window, you replace `groupby_day` and leave the other stages alone.

The book points out that this shape separates the code that produces data from the code that transforms it. Each stage can be tested on its own with a short list, and the same split makes the work easier to parallelize later (chapters 9 and 10).

### Rolling windows with `deque`

A rolling window needs to drop the oldest item and add a new one at each step. `list.pop(0)` shifts every remaining item, which is O(n). A `collections.deque` with `maxlen` does both ends in O(1):

```python
from collections import deque
from itertools import islice

def rolling_window(iterable, size):
    it = iter(iterable)
    window = deque(islice(it, size), maxlen=size)
    if len(window) == size:
        yield tuple(window)
    for item in it:
        window.append(item)          # maxlen drops the oldest item
        yield tuple(window)

print(list(rolling_window(range(6), 3)))
# [(0, 1, 2), (1, 2, 3), (2, 3, 4), (3, 4, 5)]
```

The `tuple(window)` copy matters. Yielding the deque itself would give every consumer the same object, which keeps changing under them. The copy costs O(size) per step, which can cancel the benefit for large windows. If that shows up in a profile, compute running statistics directly (for example, a running sum) instead of yielding whole windows.

## Try it

Write a generator that reads a large CSV file line by line and yields `(timestamp, value)` pairs, then compute the daily maximum with `groupby`. Compare peak memory with `tracemalloc` against a version that calls `readlines()` first.

## Self-check

1. You call `sum(g)` and then `max(g)` on the same generator. What does `max` see?
2. Why does `len([x for x in gen if ok(x)])` defeat the purpose of the generator?
3. What must be true of the input for `itertools.groupby` to group all equal keys together?
4. When would you keep a list instead of a generator?

Answers: (1) nothing, because the generator is exhausted, so `max` raises `ValueError`; (2) it stores every match in a list just to count them, when `sum(1 for ...)` counts without storing; (3) it must be sorted or ordered by that key; (4) when the values are reused, indexed or needed in random order, and they fit in memory.
