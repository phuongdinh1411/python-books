# Chapter 3: Lists and tuples

*High Performance Python, 3rd edition. Code: [03_lists_tuples](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/03_lists_tuples)*

Lists and tuples are both arrays: a block of memory holding references to objects, in order. The chapter's questions are what that layout makes cheap, what it makes expensive, and when to use the mutable list instead of the fixed tuple.

## What an array gives you

An array stores its items as a contiguous run of pointers. Item `i` lives at the start address plus `i` times the pointer size, so reading `data[i]` takes the same time whether the array has 10 items or 10 million. The book times lookups at both sizes to show this.

The pointers are contiguous, but the objects they point to are not. A list of floats is a row of pointers to separate float objects spread across memory. That is why chapter 6 replaces lists with NumPy arrays for numeric work.

## Searching

If you know the index, a lookup is O(1). If you only know the value, you have to search.

| What you know | Method | Cost |
|---|---|---|
| The index | `data[i]` | O(1) |
| The value, and the data is sorted | binary search | O(log n) |
| The value, and the data is unsorted | linear search (`value in data`, `data.index(value)`) | O(n) |

`list.index` and `in` do a linear scan. Sorting costs O(n log n) once (Python uses Timsort, which is fast on partly sorted data), and after that each search costs O(log n).

The `bisect` module does binary search on a list you keep sorted. `bisect.insort` inserts a value in its sorted position, and `bisect.bisect_left` returns the position where a value would go. The book uses it to find the item closest to a target:

```python
import bisect

def find_closest(haystack, needle):
    # bisect_left returns the first index whose value is >= needle
    i = bisect.bisect_left(haystack, needle)
    if i == len(haystack):
        return i - 1
    elif haystack[i] == needle:
        return i
    elif i > 0:
        j = i - 1
        if haystack[i] - needle > needle - haystack[j]:
            return j
    return i

important_numbers = [14, 265, 496, 661, 683, 734, 881, 892, 973, 992]
print(important_numbers[find_closest(important_numbers, -250)])  # 14
print(important_numbers[find_closest(important_numbers, 500)])   # 496
```

Measured here on a sorted list of one million integers (CPython 3.12, Apple M3 Pro): `x in data` took about 24 ms per lookup and `bisect_left` about 0.12 µs, around 200,000 times faster.

The book's rule is to choose the structure for the queries you will run, and then keep it. If you only search once, sorting or building a dictionary costs more than one linear scan. If you search millions of times, the setup pays for itself many times over.

## Lists are dynamic arrays

A list can grow, so `append` cannot reallocate and copy every time. CPython over-allocates: when the list runs out of room, it reserves extra slots. In CPython 3.12 the new capacity for a list that needs `N` slots is:

```python
M = (N + (N >> 3) + 6) & ~3
```

That is about 12.5% extra, plus a few slots and rounding to a multiple of 4. For small lists the extra is large in relative terms. Appending one item reserves 4 slots, and growing to 9 items reserves 16. You can watch it happen:

```python
import sys

lst = []
for i in range(20):
    lst.append(i)
    print(len(lst), (sys.getsizeof(lst) - sys.getsizeof([])) // 8)
# capacity: 4,4,4,4, 8,8,8,8, 16 (from 9 to 16 items), 24 (from 17 items)
```

Appending one at a time up to 100,000,000 items leaves capacity for 104,391,068. That figure matches the book, and it can be checked by applying the formula above repeatedly. Each resize copies all the existing pointers, but because the capacity grows in proportion to the size, the average cost per append stays O(1).

### The memory cost of the spare room

The book creates one million random samples of nine items each, built three ways, and measures the memory:

| How each sample is built | Book's result | Measured here (tracemalloc, CPython 3.12) |
|---|---|---|
| List comprehension (over-allocated to 16 slots) | 444 MB | 480 MB |
| `list(...)` around the comprehension (trimmed) | 396 MB | 432 MB |
| `tuple(...)` around the comprehension | 372 MB | 408 MB |

The absolute numbers differ by version and by how memory is counted, but the order is the same. A list that will never grow again wastes its spare slots. If you keep millions of small collections, copying them with `list()` or `tuple()` once they are finished removes that waste.

## Tuples are static arrays

A tuple cannot change size or contents after it is created. In exchange:

- It is allocated at exactly the right size, with no spare slots. An empty tuple is also smaller than an empty list (40 bytes against 56 in CPython 3.12).
- CPython keeps freelists of recently freed small tuples, so creating a new small tuple can reuse memory without asking the allocator. This is an implementation detail and changes between versions.
- A tuple of constants written in your source code is built once at compile time and stored as a constant.

That last point can mislead a benchmark. Measured here:

| Statement | Time |
|---|---|
| `t = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)` | 5 ns |
| `l = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]` | 21 ns |
| `t = tuple(range(10))` | 56 ns |
| `l = list(range(10))` | 74 ns |

The 5 ns tuple is not being built at all; the interpreter loads a stored constant. When the values come from computation, the gap is much smaller. Benchmark the way your program actually builds its data.

A tuple being immutable does not make its contents immutable. `t = ([1], [2])` cannot have items added or replaced, but `t[0].append(3)` still works.

## Choosing between them

Use a tuple for a fixed record whose positions mean something: an (x, y) point, the parts of a phone number, a database row, a dictionary key. Use a list for a collection that grows, shrinks or gets reordered. Pick by meaning first, then measure memory if you hold millions of them.

Both can hold mixed types. A homogeneous collection of numbers is better stored in `array.array` or a NumPy array, which store raw values instead of pointers (chapters 6 and 12).

## Try it

Time `x in data` against `bisect.bisect_left(data, x)` for a sorted list of 1,000, 100,000 and 10,000,000 items. Then include the cost of `sorted(data)` in the bisect timings and work out how many lookups it takes for sorting to pay off at each size.

## Self-check

1. Why is `data[i]` O(1) but `value in data` O(n)?
2. A list has 9 items, all added with `append`. How many pointer slots does it hold in CPython 3.12?
3. Why might `(1, 2, 3)` benchmark much faster than `tuple(xs)`?
4. You will look up a value in a 10-million-item list exactly once. Should you sort it first?

Answers: (1) the index gives the address directly, while finding a value means comparing items one at a time; (2) 16; (3) a literal of constants is built at compile time and only loaded at run time; (4) no, sorting costs O(n log n) and one linear scan costs O(n).
