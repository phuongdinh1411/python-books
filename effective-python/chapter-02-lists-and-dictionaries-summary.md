# Chapter 2: Lists and dictionaries

## Core idea
Lists and dictionaries are the data structures Python code uses most. This chapter covers slicing, unpacking, sorting with keys, dictionary ordering, and the four ways to handle a missing key, and when each one is right.

## Items summary

### Item 11: Know how to slice sequences
- Syntax: `a[start:end]`: `start` inclusive, `end` exclusive
- Omit `0` from the start: `a[:5]` not `a[0:5]`
- Omit `len(a)` from the end: `a[5:]` not `a[5:len(a)]`
- Negative indices count from the end: `a[-3:]` = last 3 items
- Slicing never raises `IndexError`: it clamps to boundaries
- Assigning to a slice replaces elements, even with different length: `a[2:5] = [99]`

### Item 12: Avoid striding and slicing in a single expression
- `a[::2]` strides by 2; `a[::-1]` reverses
- Combining stride with start/end is hard to read: `a[2:10:2]`
- Rule: if you need both a slice and a stride, do it in two steps:
  ```python
  evens = a[::2]
  sliced = evens[1:-1]
  ```

### Item 13: Prefer catch-all unpacking over slicing
- Starred expressions capture "the rest" when unpacking:
  ```python
  first, *middle, last = [1, 2, 3, 4, 5]
  # first=1, middle=[2,3,4], last=5
  ```
- Clearer and less brittle than index-based slicing
- The starred portion is always a `list`, even if empty

### Item 14: Sort by complex criteria using the `key` parameter
- `list.sort(key=...)` and `sorted(..., key=...)` take a function returning a sort value
  ```python
  people.sort(key=lambda p: p.last_name)
  ```
- Tuple trick for multi-key sort: sort by primary key, then secondary:
  ```python
  items.sort(key=lambda x: (x.weight, x.name))
  ```
- Negate numeric fields for descending within a tuple: `(-x.weight, x.name)`
- For non-numeric fields requiring mixed direction, call `sort` twice (stable sort)

### Item 15: Be cautious when relying on `dict` insertion ordering
- Python 3.7+: `dict` preserves insertion order: guaranteed by the language spec
- The real pitfall is accepting a general mapping while assuming it has `dict` ordering: a custom mapping may iterate differently
- Use a concrete `dict` contract or sort explicitly when your algorithm requires a particular order
- `OrderedDict` is useful for order-specific operations such as `move_to_end` and order-sensitive equality, not required merely to preserve insertion order

### Item 16: Prefer `get` over `in` and `KeyError` to handle missing dictionary keys
- Three patterns, ranked worst to best:
  ```python
  # 1. Bad: two lookups
  if key in d:
      value = d[key]

  # 2. OK: try/except — fine for read-heavy code
  try:
      value = d[key]
  except KeyError:
      value = default

  # 3. Best: get with default
  value = d.get(key, default)
  ```
- For mutable defaults (lists, dicts), use `setdefault` or `defaultdict` (see Items 17/18)

### Item 17: Prefer `defaultdict` over `setdefault` to handle missing items in internal state
- `setdefault` is awkward: it always creates the default value, even when the key exists
- `defaultdict(list)` automatically creates missing keys with the factory value:
  ```python
  from collections import defaultdict
  visits = defaultdict(list)
  visits["Alice"].append("Paris")
  ```
- Cleaner, faster, and more Pythonic for internal bookkeeping

### Item 18: Know how to construct key-dependent default values with `__missing__`
- `defaultdict` factory receives no arguments: can't create a value based on the key
- Subclass `dict` and override `__missing__` when the default depends on the key:
  ```python
  class PictureDict(dict):
      def __missing__(self, key):
          value = open_picture(key)
          self[key] = value
          return value
  ```
- Use `__missing__` only when the default is key-dependent; prefer `defaultdict` otherwise

## Key takeaways
- Use slicing idioms consistently: omit zero/len, don't mix stride with start/end
- Starred unpacking beats index-based slicing for readability
- Use `get()` and `defaultdict` to handle missing keys cleanly
- Understand `dict` ordering but don't abuse it

## Cost of common operations

Interviewers often ask for these, and they explain most of the advice in this chapter.

| Operation | `list` | `dict` / `set` |
|---|---|---|
| Index or key lookup | O(1) | O(1) average |
| `x in container` | O(n) | O(1) average |
| Append at the end | O(1) amortized | O(1) average (insert) |
| Insert or delete at the front | O(n) | |
| `pop()` from the end | O(1) | |
| `sort()` | O(n log n), stable (Timsort), fast on partly sorted data | |
| Slice `a[i:j]` | O(j - i), makes a copy | |

A `dict` is a hash table. Since CPython 3.6 it stores entries in a compact array in insertion order, with a separate sparse index of hashes, which is why it both preserves order and uses less memory than older versions. Keys must be hashable, and their hash must not change while they are in the dict, which is why lists cannot be keys.

Since the book: `d1 | d2` merges dictionaries and `d1 |= d2` updates in place (Python 3.9).

## Interview questions

1. Why is membership testing in a `set` faster than in a `list`?
   <details><summary>Answer</summary>

   A set hashes the value and looks in one slot of a hash table (plus a few probes on collisions), so it is O(1) on average. A list compares the value against each element in turn, O(n). For repeated lookups, converting the list to a set once is almost always worth it.

   </details>

2. What does "sort is stable" mean, and how do you use it?
   <details><summary>Answer</summary>

   Items with equal keys keep their original relative order. You can sort by several keys in different directions by sorting several times, least important key first: `rows.sort(key=by_name)` then `rows.sort(key=by_score, reverse=True)` gives rows by score descending, ties in name order.

   </details>

3. What happens if you mutate an object used as a dictionary key?
   <details><summary>Answer</summary>

   If the mutation changes its hash, the dict looks in the wrong slot and can no longer find the entry, even though it is still stored. Built-in mutable types are unhashable to prevent this. For your own classes, make objects used as keys immutable, for example frozen dataclasses.

   </details>
