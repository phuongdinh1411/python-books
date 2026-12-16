# Chapter 3: Type annotations

## Core idea
Type annotations add explicit type information to code. CPython ignores them when it runs, but typecheckers, IDEs, and readers use them, and that is where the value comes from.

## What are type annotations?
Function annotations arrived in Python 3.0 (PEP 3107), the `typing` module and the type-hint semantics in 3.5 (PEP 484), and variable annotations in 3.6 (PEP 526):

```python
def close_kitchen_if_past_close(point_in_time: datetime.datetime) -> None:
    ...

price: float = 9.99
```

- Annotations are hints, not enforcement: Python does not check them at runtime
- They exist primarily for *tools* (typecheckers, IDEs) and *humans* (developers reading the code)

## Benefits

### Autocomplete
- IDEs use annotations to provide accurate method/property suggestions
- Reduces typos and exploration time when working with unfamiliar code

### Typecheckers
- Tools like mypy, Pyright, and Pyre read annotations and flag inconsistencies statically (before running code)
- Catch entire classes of bugs at development time, not in production
- Example: passing a `str` where a `datetime` is expected is caught immediately

### Spotting bugs early
- Annotated code makes incorrect assumptions *visible*
- A typechecker can flag "you're returning `None` but the caller expects `str`", without writing a test

## When to use type annotations
- New code: annotate from the start: it's cheapest when greenfield
- Public APIs / interfaces: always annotate: they are the contract with callers
- Complex functions: annotate when logic is non-trivial or types are not obvious
- Legacy code: add annotations incrementally, targeting high-risk areas first (see Chapter 7)
- Not every single variable needs an annotation: annotate function boundaries and key variables

## What annotations Don't do
- They do not enforce anything at runtime (a `str` can still be passed where `int` is expected)
- They are not a replacement for tests: they catch different classes of errors
- They require a typechecker to be useful beyond documentation

## Seeing annotations at runtime

Annotations are stored, not enforced. They are available for libraries such as pydantic, FastAPI, and dataclasses to read:

```python
from typing import get_type_hints

def scale(price: float, factor: float = 1.0) -> float:
    return price * factor

scale.__annotations__     # {'price': <class 'float'>, 'factor': <class 'float'>, 'return': <class 'float'>}
get_type_hints(scale)     # same, but resolves string and forward-reference annotations
scale("10", 2)            # runs and returns '1010': nothing checks the hints at runtime
```

`reveal_type(expr)` (built into typecheckers, and importable from `typing` since 3.11) prints the type the checker inferred, which is the quickest way to debug a confusing error. Python 3.14 evaluates annotations lazily by default (PEP 649), so forward references no longer need quotes or `from __future__ import annotations`.

## Interview questions

1. Does Python check type hints at runtime?
   <details><summary>Answer</summary>

   No. CPython stores annotations in `__annotations__` and otherwise ignores them. They are checked statically by tools such as mypy or Pyright, and libraries such as pydantic or FastAPI may read them at runtime to validate data, but a plain function called with the wrong types runs anyway.

   </details>

2. Where would you insist on annotations in a codebase, and where not?
   <details><summary>Answer</summary>

   On every public function, class, and module boundary, because those are the contracts other code depends on, and on complex internal functions where the types are not obvious. Local variables usually do not need them; the checker infers them. In tests, annotations are optional.

   </details>
