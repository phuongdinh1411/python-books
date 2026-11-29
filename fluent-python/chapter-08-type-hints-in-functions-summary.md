# Chapter 8 – Type Hints in Functions

## Core Idea
Python's type hints enable **gradual typing**: a hybrid of traditional duck typing and the nominal typing used in Java/C++. You can adopt annotations incrementally and use tools like mypy to catch bugs statically without losing Python's dynamic flexibility.

## Gradual Typing
- Type hints have **no runtime effect** by default — Python remains dynamic
- A static checker (mypy, pyright) reads hints and flags type errors before execution
- `Any` is the escape hatch: consistent with every other type in both directions
- Untyped function boundaries commonly introduce `Any`; inference and checking inside untyped code depend on the checker and its settings

```python
# Start untyped, add hints progressively
def double(x: float) -> float:
    return x * 2
```

## Starting with mypy
```bash
pip install mypy
mypy my_module.py
mypy --strict my_module.py   # full checks including missing annotations
```

mypy's `reveal_type(expr)` (a pseudo-function) prints the inferred type at analysis time.

## Types Are Defined by Supported Operations
Not all `float`-like objects are `float`. The right question is: what operations does this parameter need to support?
```python
from typing import SupportsFloat

def double(x: SupportsFloat) -> float:
    return float(x) * 2
```
`SupportsFloat` promises `__float__`, not multiplication. This annotation is correct because the implementation explicitly converts; a function that directly multiplies `x` needs a multiplication contract instead.

## Key Types for Annotations

### Basics
```python
from typing import Optional, Union

def greet(name: str | None) -> str: ...       # Python 3.10+ union syntax
def greet(name: Optional[str]) -> str: ...    # equivalent, older style
def parse(data: int | str | bytes) -> int: ... # Union
```

### Collections
```python
from collections.abc import Sequence, Mapping, Iterable, Iterator, MutableSequence

def process(items: Sequence[int]) -> None: ...    # any sequence of ints
def lookup(table: Mapping[str, int]) -> None: ...
def stream(data: Iterable[float]) -> Iterator[float]: ...
```
Prefer abstract types (`Sequence`, `Mapping`, `Iterable`) in parameters; concrete types (`list`, `dict`) only where you need their specific interface.

### Generics with TypeVar
```python
from typing import TypeVar
T = TypeVar('T')

def first(items: Sequence[T]) -> T:   # T links input and output types
    return items[0]
```

### Tuple Types
```python
tuple[int, str]          # exactly (int, str)
tuple[int, ...]          # homogeneous tuple of any length
tuple[()]                # empty tuple
```

### Callable
```python
from collections.abc import Callable
Callable[[int, str], bool]    # (int, str) -> bool
Callable[..., bool]           # any args, returns bool
```

### Special Types
| Type | Meaning |
|---|---|
| `Any` | Compatible with every type (dynamic escape hatch) |
| `NoReturn` | Function never returns (raises, loops forever) |
| `Never` | A subtype of every type; a value that can never exist |
| `Optional[T]` | `T \| None` |
| `Union[A, B]` | `A \| B` |
| `Literal['r', 'w']` | Restricts to specific values |
| `Final` | Marks a constant that should not be reassigned |

## Static Protocols
Define structural interfaces for duck typing:
```python
from typing import Protocol

class SupportsClose(Protocol):
    def close(self) -> None: ...

def process(resource: SupportsClose) -> None:
    resource.close()
```
Any class with a matching `close()` method satisfies `SupportsClose` without inheritance.

## Annotating Special Parameters
```python
def f(*args: int, **kwargs: str) -> None: ...   # args: tuple[int,...]; kwargs: dict[str,str]

def g(a: int, b: int, /, c: int) -> int: ...    # a, b positional-only
```

## Imperfect Typing and Strong Testing
Type hints reduce but do not eliminate bugs. A well-typed program still needs tests:
- Static checkers catch type errors, not logical errors
- `Any` disables checking locally
- Runtime errors (e.g. wrong values, network failures) are outside the type system

The motto: **strong types AND strong tests**.

## `Any`, `object`, and narrowing

`object` accepts any value but allows only operations shared by all objects until you narrow it. `Any` allows essentially arbitrary operations and suppresses checks along that path. Prefer `object` for unknown data that must be inspected, and reserve `Any` for deliberate unchecked boundaries.

`Optional[T]` means a value may be `None`; it does not mean an argument may be omitted. Only a default makes omission legal. A `TypeVar` expresses a relationship between types across a signature; replacing it with `Any` discards that relationship.

Annotations cannot prove a sequence is non-empty or that a number is positive. State those preconditions and check them when failures must have predictable behavior.

## Choosing generic contracts from the operations a function performs

The book progressively checks a `show_count` function and then uses examples including `geohash`, `columnize`, `zip_replace`, `sample`, `mode`, and `top` to show why signatures depend on operations. `Iterable[T]` promises traversal; `Sequence[T]` additionally promises sequence operations, so the broader interface is not always sufficient. Fixed-length tuples can describe heterogeneous record positions; `tuple[T, ...]` describes a variable-length homogeneous tuple.

A constrained `TypeVar('AnyStr', str, bytes)` selects one common permitted type across a call; it is not a union allowing every parameter to independently choose text or bytes. A bound permits subtypes satisfying one upper-bound contract. For a frequency-based `mode`, hashability is required; for sorting in `top`, a comparison protocol is required. Merely writing an unconstrained `T` does not promise either operation.

`Callable[[Input], Output]` is contravariant in its input and covariant in its output. A function accepting every animal can be used where a cat-only callback is requested; the reverse is unsafe. `NoReturn` describes a function that never returns normally, such as one that always raises; it differs from a function returning `None`.

### Focused example: a type variable with a hashability bound

Frequency counting needs hashable elements, but does not need indexing or sorting. This adaptation accepts an iterable and preserves its element type in the result.

```python
from collections import Counter
from collections.abc import Hashable, Iterable
from typing import TypeVar

H = TypeVar('H', bound=Hashable)

def mode(values: Iterable[H]) -> H:
    counts = Counter(values)
    if not counts:
        raise ValueError('mode requires at least one value')
    return counts.most_common(1)[0][0]

assert mode(iter(['red', 'blue', 'red'])) == 'red'
assert mode([2, 1, 2]) == 2
try:
    mode([])
except ValueError:
    pass
else:
    raise AssertionError('empty input was accepted')
```

The bound expresses an operation requirement and retains the actual subtype chosen at the call site. It does not enforce hashability at runtime; passing lists would still fail in `Counter`. By contrast, the constrained text/bytes TypeVar chooses one of a fixed set of types consistently. Prefer abstract input interfaces only when they support every operation your implementation uses.

Source: pp. 255–260, 274–290, and 291–295.

## Worked example (standalone)

```python
from collections.abc import Sequence
from typing import TypeVar

T = TypeVar('T')

def first(items: Sequence[T]) -> T:
    if not items:
        raise ValueError('expected at least one item')
    return items[0]

def parse_count(value: object) -> int:
    if isinstance(value, bool):
        raise TypeError('boolean is not a count')
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value)
    raise TypeError('expected integer or text')

assert first(('Ada', 'Grace')) == 'Ada'
assert first([10, 20]) == 10
assert parse_count('12') == 12
try:
    first([])
except ValueError:
    pass
else:
    raise AssertionError('empty input must fail')
```

The special bool check matters because `bool` is a subclass of `int`. Runtime assertions exercise behavior; a static checker separately verifies the annotated contract.

## Practice and self-check

1. Predict: is an argument annotated `str | None` optional to supply if it has no default?
2. Implement: annotate `last(items)` so its output preserves the input element type and its empty-input behavior is explicit.
3. Decide: `Iterable[T]` or `Sequence[T]` for a function that uses indexing and needs repeatable traversal?

<details>
<summary>Answer cues</summary>

1. No. The caller must pass either a string or `None`.
2. Use a shared `TypeVar` and `Sequence[T] -> T`, plus an empty-input check.
3. `Sequence[T]`; `Iterable[T]` includes one-shot streams and promises no indexing.

</details>

Related: [interface design](chapter-13-interfaces-protocols-abcs-summary.md), [advanced typing](chapter-15-more-type-hints-summary.md). Reference: [typing](https://docs.python.org/3/library/typing.html).

## Closing Thoughts
Gradual typing works best when adopted at boundaries first (function signatures, API surfaces) and enforced progressively via `--strict`. The key types to master are `Any`, `Optional`, `Union`, `Sequence`, `Mapping`, `TypeVar`, and `Protocol`. Types express what operations your code needs; they don't automatically validate external data at runtime — that requires Pydantic or similar.
