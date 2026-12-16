# Chapter 5: Collection types

## Core idea
Collections are everywhere in Python and are often annotated as bare `list` or `dict`. A precise annotation says what is stored, whether all elements are the same type, and which operations the function needs.

## Annotating collections
Basic collection annotations:
```python
list[str]          # list of strings
dict[str, int]     # string keys, int values
set[float]         # set of floats
tuple[int, str]    # exactly a 2-tuple of (int, str)
tuple[int, ...]    # variable-length tuple of ints
```
Without type parameters, `list` alone tells readers nothing about contents.

## Homogeneous vs. heterogeneous collections
- Homogeneous: all elements are the same type → use `list[T]`, `set[T]`, `dict[K, V]`
- Heterogeneous: elements have different, *meaningful* types → use `TypedDict`, `dataclass`, or `tuple[A, B, C]`
- Mixing heterogeneous data in a plain `list` or `dict[str, Any]` destroys type safety

## TypedDict
For dictionaries with a fixed, known schema:
```python
from typing import TypedDict

class Movie(TypedDict):
    title: str
    year: int
    rating: float
```
- Gives a named, documented structure to what would otherwise be an opaque `dict`
- Typechecker validates key names and value types
- At runtime these are ordinary dictionaries: `TypedDict` does not validate JSON or enforce required keys. Validate untrusted input at the boundary.
- Better than `dict[str, Any]` for structured data; similar to a dataclass but JSON-friendly

## Creating new collections

### Generics
Define collections that work over any type. The book uses `Generic[T]`; Python 3.12 added a shorter syntax (PEP 695), shown second:
```python
from typing import Generic, TypeVar
T = TypeVar("T")

class Stack(Generic[T]):
    def push(self, item: T) -> None: ...
    def pop(self) -> T: ...
```
```python
class Stack[T]:                  # Python 3.12+: no TypeVar or Generic needed
    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        return self._items.pop()
```
- Callers get the element type back: `Stack[int]().pop()` is an `int` to the typechecker

### Modifying existing types
Subclass built-in collections (`UserList`, `UserDict`) to add custom behavior while keeping the full collection interface:
```python
from collections import UserList

class SortedList(UserList):
    def append(self, item): ...  # maintain sorted order
```
`UserList`/`UserDict` are wrapper classes from `collections`, not built-ins. They are often easier to customize because built-in collection methods can bypass Python-level overrides; the issue is not merely MRO. Preserve the collection contract across every mutation method.

### Abstract base classes (ABCs)
From `collections.abc`: `Sequence`, `MutableSequence`, `Mapping`, `MutableMapping`, `Iterable`, `Iterator`, etc.
- Accept ABCs in function signatures to be maximally flexible:
  ```python
  def process(items: Iterable[int]) -> None: ...
  ```
- Works with lists, generators, sets: anything iterable
- Annotate with the *least powerful* ABC that satisfies your needs (Liskov-friendly)

## Variance: why `list[int]` is not a `list[float]`

A typechecker accepts an `int` where a `float` is expected, but it rejects a `list[int]` where a `list[float]` is expected. `list` is mutable, so the callee could append a `float` to what the caller believes is a list of ints. Read-only types do not have that problem:

```python
from collections.abc import Sequence

def mean_mutable(xs: list[float]) -> float: ...
def mean(xs: Sequence[float]) -> float: ...

ints: list[int] = [1, 2, 3]
mean_mutable(ints)   # error: list is invariant
mean(ints)           # fine: Sequence is covariant because it cannot be modified
```

This is the practical reason to annotate parameters with the least powerful ABC: `Sequence`, `Mapping`, and `Iterable` are both more flexible for callers and more honest about what the function does.

`TypedDict` has grown since the book: `NotRequired[...]` and `Required[...]` (3.11) mark optional keys per field, and `ReadOnly[...]` (3.13) marks keys the function will not modify.

## Interview questions

1. Why does mypy reject passing a `list[int]` to a function that takes `list[float]`?
   <details><summary>Answer</summary>

   Mutable containers are invariant. If it were allowed, the function could append a float, and the caller's `list[int]` would then hold a float. Annotate the parameter as `Sequence[float]` (read-only, covariant) if the function only reads it.

   </details>

2. When would you use `TypedDict` instead of a dataclass?
   <details><summary>Answer</summary>

   When the value must stay a real `dict`: JSON payloads, rows from a database driver, or an existing API that expects dictionaries. A dataclass is better for internal domain objects because it has attribute access, methods, and a constructor. Neither validates untrusted input at runtime.

   </details>

3. Why prefer `Iterable[int]` to `list[int]` in a parameter annotation?
   <details><summary>Answer</summary>

   It accepts more callers (lists, tuples, sets, generators) and documents that the function only iterates. The catch is that an iterable may be single-pass: if the function iterates twice, require a `Sequence` or a `Collection` instead.

   </details>
