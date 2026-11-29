# Chapter 2 – An Array of Sequences

## Core Idea
Python's sequence types share a rich common interface. Choosing the right sequence type — and understanding its behaviour with slicing, unpacking, augmented assignment, and pattern matching — makes code clearer and avoids subtle bugs.

## Sequence Taxonomy

| Category | Types | Key property |
|---|---|---|
| **Container** | `list`, `tuple`, `collections.deque` | Hold references to objects of any type |
| **Flat** | `str`, `bytes`, `bytearray`, `array.array`, `memoryview` | Store values contiguously in memory (more compact) |
| **Mutable** | `list`, `bytearray`, `array.array`, `deque` | Can be changed in place |
| **Immutable** | `tuple`, `str`, `bytes` | Cannot be changed after creation |

## List Comprehensions and Generator Expressions
Listcomps are clearer than `map`/`filter` chains for most tasks:
```python
symbols = '$¢£¥€¤'
codes = [ord(s) for s in symbols if ord(s) > 127]  # listcomp
codes = list(filter(lambda c: c > 127, map(ord, symbols)))  # equivalent but harder to read
```
**Generator expressions** produce items one at a time and avoid materialising the full list in memory:
```python
sum(ord(s) for s in symbols)  # no intermediate list
```

## Tuples as Records vs Immutable Lists
- **As records**: tuple position carries meaning (`city, year, pop = ('Tokyo', 2003, 32_450_000)`)
- **As immutable lists**: better performance, clear intent that sequence won't change
- Tuples support all list methods except those that mutate (no `append`, `sort`, etc.)

## Unpacking
```python
a, b = (1, 2)                   # basic unpacking
a, *rest = range(5)             # grab excess with *
first, *middle, last = range(5) # middle catches [1,2,3]
```
Unpacking works with any iterable; `*` can appear in any position. Nested unpacking is also supported.

## Pattern Matching with Sequences (Python 3.10+)
```python
match command:
    case ['quit']:
        quit_game()
    case ['move', direction]:
        move(direction)
    case ['drop', *objects]:
        for obj in objects: drop(obj)
```
- Patterns are matched against structure, not just equality
- `*extra` in a pattern captures remaining items as a list

## Slicing
- `seq[start:stop:step]` — stop is always excluded (consistent with `range()`)
- `s[a:b:c]` creates a `slice(a, b, c)` object passed to `__getitem__`
- Slices can be assigned to mutable sequences: `deck[0:2] = [new1, new2]`
- Named slices improve readability: `PRICE = slice(10, 17)`

## `+` and `*` Gotcha with Lists
```python
# WRONG: creates list of 3 references to the SAME inner list
board = [['_'] * 3] * 3

# RIGHT: each row is a distinct list
board = [['_'] * 3 for _ in range(3)]
```

## Augmented Assignment Puzzle
```python
t = (1, 2, [30, 40])
t[2] += [50, 60]  # raises TypeError — but also modifies t[2] in-place!
```
The in-place `+=` on the list succeeds, but assigning back to the tuple position fails. A failed compound operation can leave state changed. Mutable items inside tuples are legal; use them only when that sharing is intentional.

## `list.sort` vs `sorted`
- `list.sort()` sorts **in place**, returns `None`
- `sorted()` returns a **new sorted list**, works on any iterable
- Both accept `key=` (function) and `reverse=` (bool)

## When Not to Use a List
| Alternative | Use when |
|---|---|
| `array.array` | Millions of floats; compact C-level storage |
| `memoryview` | Need to inspect/edit bytes of another object without copying |
| `numpy.ndarray` | Numerical computing, matrix operations |
| `collections.deque` | Fast O(1) appends/pops from both ends |

## Choosing by operations

A list slice copies references, not the referenced objects. A `memoryview` slice shares the underlying buffer. This affects both mutation and lifetime: a tiny view can keep a large buffer alive.

`deque` is useful for end operations, but middle indexing is O(n) and it does not support ordinary slicing. A bounded `deque(maxlen=n)` discards items from the opposite end when full, which suits rolling histories but may silently lose queued work.

Both sorting APIs are stable: equal sort keys retain their input order. A `key` function is evaluated once per item for that sort. Use tuple keys for multi-field sorting instead of repeatedly recomputing comparisons.

Sequence patterns do not match arbitrary iterators, nor `str`, `bytes`, or `bytearray`. Unpacking accepts iterables more broadly than sequence pattern matching does.

## Unpacking, buffer views, and specialized sequence operations

- A Cartesian-product comprehension such as `[(color, size) for color in colors for size in sizes]` follows the same nesting order as two `for` loops. Swapping the clauses changes output order. Comprehension loop variables do not leak into the enclosing scope; assignment expressions have different binding rules.
- Unpacking also works in calls and literals: `f(*first, *second)` and `[*first, *second]`. Assignment targets allow one starred target at each nesting level; this is distinct from multiple starred expansions in calls.
- `a[i, j]` passes a tuple of indexes to `__getitem__`; `a[m:n, ...]` passes a tuple containing a `slice` and `Ellipsis`. NumPy interprets these multidimensional selections; ordinary lists do not.
- `array` supports packed binary I/O with `tofile`/`fromfile` and `tobytes`/`frombytes`. Its type code and native byte order matter for interchange. `memoryview.cast` reinterprets compatible contiguous buffers without converting or copying their values. NumPy adds shapes, reshaping, vectorized arithmetic, and memory-mapped arrays; it is more than a compact list.
- `deque.rotate` moves items between ends; `extendleft` reverses the incoming order through successive left insertions. For blocking producer/consumer coordination, use `queue.Queue`, not a bounded deque that discards old items.

### Focused example: a view shares storage rather than copying values

A buffer view and a list slice have different ownership semantics. This example uses bytes so its results do not depend on native integer byte order.

```python
from collections import deque

buffer = bytearray([10, 20, 30, 40])
view = memoryview(buffer)
window = view[1:3]
window[0] = 99
assert buffer == bytearray([10, 99, 30, 40])

copy = list(buffer)[1:3]
copy[0] = 0
assert buffer[1] == 99
window.release()
view.release()

recent = deque([1, 2, 3], maxlen=3)
recent.append(4)
assert list(recent) == [2, 3, 4]
recent.rotate(1)
assert list(recent) == [4, 2, 3]
recent.extendleft([8, 9])
assert list(recent) == [9, 8, 4]
```

Active exported views can prevent a `bytearray` from resizing; release them when their lifetime ends. A bounded deque is useful for rolling history, but its silent eviction is wrong for a queue that must deliver every job. NumPy extends buffer-backed computation with shape and dtype metadata; operations such as slicing and reshaping can also share storage, while advanced indexing may copy.

The chapter's short interpreter example demonstrates sequence destructuring; Chapter 18 develops the parser, environments, and closures. Source: pp. 25–29, 35–46, 49–50, and 59–70.

## Worked example (standalone)

```python
from array import array
from collections import deque

rows = [[0] for _ in range(3)]
copy = rows[:]
copy[0].append(1)
assert rows[0] == [0, 1]       # inner list is shared
assert copy is not rows       # outer lists differ

buffer = array('B', [10, 20, 30])
view = memoryview(buffer)[1:]
view[0] = 99
assert buffer.tolist() == [10, 99, 30]

history = deque(maxlen=2)
history.extend(['first', 'second', 'third'])
assert list(history) == ['second', 'third']

records = [('Ana', 2), ('Bo', 1), ('Cy', 2)]
assert sorted(records, key=lambda row: row[1]) == [
    ('Bo', 1), ('Ana', 2), ('Cy', 2)]
```

## Practice and self-check

1. Predict: what does `a = [[]] * 2; a[0].append(7)` leave in `a`?
2. Implement: keep the last five measurements with `deque`, then return a sorted snapshot without changing arrival order.
3. Decide: list slice or `memoryview` for a binary packet parser that must modify the original buffer?

<details>
<summary>Answer cues</summary>

1. `[[7], [7]]`; repetition repeats references.
2. Use `deque(maxlen=5)` and `sorted(history)`; neither sorting nor snapshot creation reorders the deque.
3. A writable view over a mutable buffer supports shared mutation. Use a copy when independent ownership matters.

</details>

Related: [aliasing and copying](chapter-06-object-references-mutability-summary.md). Reference: [sequence types](https://docs.python.org/3/library/stdtypes.html#sequence-types-list-tuple-range).

## Closing Thoughts
Python's sequence types are not interchangeable. Choose `tuple` when you want an immutable record, `array.array` for packed numeric data, and `deque` for queues. The rich shared interface — slicing, unpacking, pattern matching — applies widely, but subtle behaviours (mutable defaults, augmented assignment on immutables) must be understood to avoid surprises.
