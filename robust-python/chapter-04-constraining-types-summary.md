# Chapter 4: Constraining types

## Core idea
Basic annotations say what kind of value something is. Constraining types goes further and tries to make illegal states unrepresentable: if an invalid combination cannot be constructed, no code path has to handle it.

## Six constraining techniques

### 1. `Optional[T]` (aka `T | None`)
- Use it instead of an unannotated `None`. Tony Hoare called the null reference his "billion-dollar mistake"
- `Optional[str]` signals: "this may or may not have a value"
- With a typechecker running, callers must handle the `None` case before using the value
- Annotate the possibility of `None` and keep runtime checks such as `if x is not None:` to narrow the type before use. `Optional` does not replace those checks or mean the argument can be omitted.

### 2. `Union[A, B]` (aka `A | B`)
- A value can be one of several types
- Use to model "either/or" scenarios without resorting to `Any`
- Sum types: `Union[str, int]`: a value is exactly one at a time
- Product types (data classes/namedtuples): combine multiple fields: a value has *all* at once
- Prefer `Union` over using `Any`; it constrains while still allowing flexibility

### 3. `Literal`
- Restrict a value to a specific set of constants:
  ```python
  def set_direction(dir: Literal["north", "south", "east", "west"]) -> None: ...
  ```
- Better than `str` alone; typechecker rejects any other string value
- Use when only a fixed set of values makes sense

### 4. `Annotated`
- Attach metadata to a type: `Annotated[int, ValueRange(0, 100)]`
- The metadata is ignored by the typechecker by default but can be used by runtime validators (e.g., pydantic)
- Documents constraints inline with the type

### 5. `NewType`
- Create a distinct type derived from an existing one:
  ```python
  UserId = NewType("UserId", int)
  ```
- A `UserId` is accepted where an `int` is expected, but a plain `int` is not accepted where a `UserId` is required
- Prevents accidentally passing a raw `int` where a `UserId` is expected
- At runtime `UserId(value)` returns the original value without wrapping or validation; the call still has a small cost

### 6. `Final`
- Marks a variable as a constant that should never be rebound:
  ```python
  MAX_SIZE: Final = 100
  ```
- Communicates intent; typechecker flags any attempted reassignment
- `Final` prevents rebinding in statically checked code; it does not freeze a referenced list/dict or enforce runtime immutability
- Use for module-level constants and class-level configuration values

## Exhaustiveness with `match` and `assert_never`

A union or `Literal` type is most useful when the checker can prove every case is handled. `assert_never` (Python 3.11+, `typing_extensions` before) makes a missing branch a type error:

```python
from typing import Literal, assert_never

Side = Literal["buy", "sell"]

def signed_quantity(side: Side, qty: int) -> int:
    match side:
        case "buy":
            return qty
        case "sell":
            return -qty
        case _:
            assert_never(side)   # error if a new Side value is added and not handled
```

Narrowing also works through custom checks: a function annotated `-> TypeIs[int]` (3.13+, `typing_extensions` before) tells the checker that the argument is an `int` when it returns `True`.

## Applying it on a data team

`NewType` is cheap insurance against mixing identifiers that are all integers: `SecurityId`, `VendorId`, and `CompanyId` look the same at runtime, but the checker stops you from passing a vendor ID to a function that expects an internal security ID. `Literal` fits small closed sets such as `"daily" | "intraday"`; for sets that grow or carry behavior, use an `Enum` (Chapter 8).

## Interview questions

1. What does "make illegal states unrepresentable" mean in Python?
   <details><summary>Answer</summary>

   Choose types so that invalid combinations cannot be constructed: a union of two dataclasses instead of one class with a flag and fields that are valid only for one flag value; `Literal` or `Enum` instead of `str`; `NewType` for IDs that must not be mixed; validation in the constructor for value rules the type system cannot express. Each removes a branch that every consumer would otherwise have to handle.

   </details>

2. What is the difference between `Optional[int]` and a parameter with a default?
   <details><summary>Answer</summary>

   `Optional[int]` (or `int | None`) says the value may be `None`. A default says the caller may omit the argument. They are independent: `def f(x: int | None)` requires the argument but allows `None`, and `def f(x: int = 0)` allows omitting it but never accepts `None`.

   </details>

3. What does `NewType` do at runtime?
   <details><summary>Answer</summary>

   Almost nothing. `UserId(5)` returns the plain integer 5; there is no wrapper object and no validation. The distinction exists only for the typechecker, which treats `UserId` as a subtype of `int`. If you need runtime validation or behavior, use a small class or a validated model.

   </details>
