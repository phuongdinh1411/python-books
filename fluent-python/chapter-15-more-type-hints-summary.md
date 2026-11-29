# Chapter 15 – More About Type Hints

## Core Idea
Python's type system goes beyond simple annotations: overloaded signatures, `TypedDict`, variance, generic classes, and `TypeVar` make it possible to express complex type relationships. These features require care because Python's type system is both gradual and structural.

## Overloaded Signatures
Use `@typing.overload` when a function can return different types based on its arguments:
```python
from typing import overload

@overload
def process(x: int) -> int: ...
@overload
def process(x: str) -> str: ...

def process(x):          # actual implementation (no decorator)
    if isinstance(x, int):
        return x * 2
    return x.upper()
```
Overloads are for static checkers only; only the un-decorated implementation runs.

## `TypedDict`
A dict with named keys and per-key type information:
```python
from typing import TypedDict

class Movie(TypedDict):
    title: str
    year: int
    rating: float
```
`TypedDict` describes a structural mapping shape for static checking. A TypedDict class object exists at runtime, but calling it creates an ordinary `dict`, not a validated instance. An arbitrary `dict[str, object]` is not automatically accepted as a particular TypedDict by a checker.

## Type Casting
Tells the type checker to trust you about a type without runtime enforcement:
```python
from typing import cast

val = cast(int, some_expression)   # type checker believes val: int; no runtime effect
```
Use sparingly; it silences the checker without providing safety.

## Reading Type Hints at Runtime
```python
import typing
typing.get_type_hints(MyClass)   # returns resolved annotations dict
```
On Python 3.12, annotations are ordinarily evaluated at definition time; `from __future__ import annotations` stores them as strings (PEP 563). Python 3.14 changes the default to deferred evaluation (PEP 649/749). `typing.get_type_hints()` resolves references, but resolution can execute code: do not treat untrusted annotations as safe data.

## Generic Classes
```python
from typing import Generic, TypeVar

T = TypeVar('T')

class Stack(Generic[T]):
    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        return self._items.pop()
```

### TypeVar Constraints vs Bounds
```python
T = TypeVar('T', int, str)     # T can only be int or str
T = TypeVar('T', bound=Number) # T must be Number or a subtype
```

## Variance

| Concept | Meaning | Example |
|---|---|---|
| **Covariant** | If `B` is a subtype of `A`, then `C[B]` is a subtype of `C[A]` | `Sequence[Dog]` ⊆ `Sequence[Animal]` (read-only containers) |
| **Contravariant** | If `B` is a subtype of `A`, then `C[A]` is a subtype of `C[B]` | `Callable[[Animal], None]` ⊆ `Callable[[Dog], None]` |
| **Invariant** | Neither direction | `list[Dog]` is not `list[Animal]` |

```python
T_co = TypeVar('T_co', covariant=True)
T_contra = TypeVar('T_contra', contravariant=True)
```

**Rule of thumb:**
1. Output type → covariant (data flows out)
2. Input type after construction → contravariant (data goes in)
3. Read-write → invariant

### Practical Examples
- `Sequence[T]` is covariant: you can only read from it
- `list[T]` is invariant: you can read AND write
- `Callable[[T], R]` is contravariant in T, covariant in R

## Generic Static Protocol
```python
from typing import Protocol, TypeVar
T_co = TypeVar('T_co', covariant=True)

class Readable(Protocol[T_co]):
    def read(self) -> T_co: ...
```

## Key PEPs Reference
| PEP | Feature | Python |
|---|---|---|
| 484 | Type Hints | 3.5 |
| 526 | Variable Annotations | 3.6 |
| 544 | Protocols (structural subtyping) | 3.8 |
| 589 | TypedDict | 3.8 |
| 585 | Generics in standard collections (`list[int]`) | 3.9 |
| 604 | `X \| Y` union syntax | 3.10 |
| 612 | `ParamSpec` | 3.10 |

## Optional keys and signature-preserving decorators

A missing TypedDict key differs from a present key whose value is `None`. `NotRequired[T]` models omission, while `T | None` models a nullable value. `total=False` makes all keys declared in that TypedDict optional; inheritance can still bring required keys.

`cast(T, value)` returns the identical value. It neither converts it nor checks it. Narrow with explicit runtime checks when data crosses a trust boundary.

Variance follows permitted operations, not the runtime object's mutability alone. `Sequence[Dog]` can be passed as `Sequence[Animal]` even when the underlying object is a list because that interface exposes no append operation. A callback accepting any `Animal` can serve where a callback accepting a `Dog` is required, but the reverse is unsafe.

## Overload relationships and generic producer/consumer interfaces

Typing `max` requires several overloads: positional candidates versus an iterable, optional `key`, and a `default` permitted only for the iterable form. With a key function, the comparison applies to key results but the returned value retains the input element type. With a default, the result may instead have the default's type. One union-heavy signature loses relationships that separate overloads express; the single implementation still handles all cases at runtime.

`LottoBlower[T]` relates loaded values to picked and inspected values. Its ability to accept new values makes covariance unsafe. A read-only dispenser can be covariant because it only produces `T`; a disposal interface can be contravariant because it only consumes `T`. The generic `RandomPicker` protocol separates an operation contract from inheritance in a particular implementation.

`TypedDict` describes ordinary dictionaries to a type checker. It is not a runtime constructor that rejects malformed external records. Likewise `cast` returns the original object unchanged. The book's JSON examples distinguish a static promise from the validation required before that promise is justified.

### Focused example: an iterable maximum can return an element or a default

This deliberately restricted adaptation accepts a key function in all calls. Two overloads express the default-dependent result; it is not a reproduction of every built-in `max` signature.

```python
from collections.abc import Callable, Iterable
from typing import Any, TypeVar, overload

T = TypeVar('T')
D = TypeVar('D')
_MISSING = object()

@overload
def largest(values: Iterable[T], *, key: Callable[[T], Any]) -> T: ...

@overload
def largest(values: Iterable[T], *, key: Callable[[T], Any], default: D) -> T | D: ...

def largest(values, *, key, default=_MISSING):
    iterator = iter(values)
    try:
        best = next(iterator)
    except StopIteration:
        if default is _MISSING:
            raise ValueError('empty iterable') from None
        return default
    best_key = key(best)
    for candidate in iterator:
        candidate_key = key(candidate)
        if candidate_key > best_key:
            best, best_key = candidate, candidate_key
    return best

assert largest(['a', 'abcd', 'xy'], key=len) == 'abcd'
assert largest([], key=len, default=None) is None
assert largest(['a', 'b'], key=len) == 'a'
```

The returned value is an original element, not its key result; the default is returned unchanged without applying `key`. Ties retain the first winner. `Any` on the key result is an intentional simplification here: a stronger signature would express comparability too. Runtime assertions establish these behaviors, not acceptance by a particular static checker.

Source: pp. 520–526, 526–537, and 541–554. The `ParamSpec` / `NotRequired` standalone exercise below is supplementary rather than the book's running example.

## Worked example (standalone)

Modern supplement: `NotRequired` is available in Python 3.11+. `ParamSpec` (3.10+) preserves a wrapped function's parameter types rather than degrading them to arbitrary arguments.

```python
from collections.abc import Callable
from functools import wraps
from typing import NotRequired, ParamSpec, TypeVar, TypedDict, cast

class Movie(TypedDict):
    title: str
    year: int
    rating: NotRequired[float]

P = ParamSpec('P')
R = TypeVar('R')

def traced(func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return func(*args, **kwargs)
    return wrapper

@traced
def label(movie: Movie, *, uppercase: bool = False) -> str:
    text = f"{movie['title']} ({movie['year']})"
    return text.upper() if uppercase else text

movie: Movie = {'title': 'Arrival', 'year': 2016}
assert label(movie, uppercase=True) == 'ARRIVAL (2016)'
assert type(movie) is dict
value = 'not an integer'
assert cast(int, value) is value
```

## Practice and self-check

1. Predict: does `rating: float | None` permit omitting `rating` from an otherwise total TypedDict?
2. Implement: add overloads for a lookup with and without a default; keep one runtime implementation.
3. Decide: why can't a function accepting only dogs replace a callback promised to handle all animals?

<details>
<summary>Answer cues</summary>

1. No; use `NotRequired[float | None]` to allow both omission and a null value.
2. Overloads describe the return relationship; test the implementation's missing-key behavior separately.
3. The caller may supply a cat. Contravariance permits the broader-input callback in the narrower-input position.

</details>

Related: [basic annotation contracts](chapter-08-type-hints-in-functions-summary.md), [decorator mechanics](chapter-09-decorators-and-closures-summary.md). Reference: [typing specification](https://typing.python.org/en/latest/spec/index.html).

## Closing Thoughts
Overloads and `TypedDict` solve everyday annotation problems. Variance is conceptually demanding but essential when designing reusable generic containers: read-only containers are covariant, read-write are invariant, and callbacks are contravariant. Use `typing.get_type_hints()` rather than `__annotations__` directly. The type system is still growing rapidly — follow Mypy's documentation for current best practices.
