# Chapter 8: User-defined types: Enums

## Core idea
An enumeration is the simplest user-defined type: a closed, named set of values. Replacing magic strings and integers with an `Enum` lets the typechecker reject values outside the set and makes call sites readable.

## Why user-defined types?
Using primitives (`str`, `int`, `tuple`) for domain concepts forces readers to constantly decode meaning:
```python
# Bad: what does restaurant[2] mean?
def calculate_tax(restaurant: tuple[str, str, str, int]) -> float:
    return subtotal * tax_lookup[restaurant[2]]

# Good: intention is clear
def calculate_tax(restaurant: Restaurant) -> Decimal:
    return subtotal * tax_lookup[restaurant.zip_code]
```
User-defined types tie code to domain concepts (Eric Evans, *Domain-Driven Design*).

## Enumerations

### Basic `Enum`
```python
from enum import Enum

class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 3
```
- Each member is a named constant with a value
- Access: `Color.RED`, comparison: `Color.RED == Color.RED` → `True`
- Iterable: `list(Color)` returns all members in definition order

### When not to use enums
- When the set of values is dynamic or user-defined at runtime → use a `str` or a registry
- When members need associated behavior beyond a value → use a class or dataclass
- When you need numeric arithmetic on the values → use `IntEnum` (carefully) or a plain `int`

## Advanced usage

### Automatic values (`auto()`)
```python
from enum import Enum, auto

class Direction(Enum):
    NORTH = auto()
    SOUTH = auto()
    EAST = auto()
    WEST = auto()
```
- Values are assigned automatically (1, 2, 3, 4 by default)
- Removes the need to manage integer values manually; avoids off-by-one errors

### Flags
```python
from enum import Flag, auto

class Permission(Flag):
    READ = auto()
    WRITE = auto()
    EXECUTE = auto()
    ALL = READ | WRITE | EXECUTE
```
- Supports bitwise operations: `Permission.READ | Permission.WRITE`
- Ideal for permission systems, feature flags, and bitmasks

### Integer conversion (`IntEnum`)
```python
from enum import IntEnum

class Status(IntEnum):
    OK = 200
    NOT_FOUND = 404
```
- Members are also valid `int` values: interoperable with legacy integer APIs
- Use sparingly; prefer plain `Enum` when integer interop is not needed

### `@unique`
```python
from enum import Enum, unique

@unique
class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 1  # ← raises ValueError at definition time
```
- Prevents accidental aliases where two members share the same value
- Explicit signal: every member is intentionally distinct

## Newer enum features

- `StrEnum` (3.11): members are also strings, so `Side.BUY == "buy"` and they serialize to JSON as their value. Useful at boundaries that need strings; plain `Enum` is stricter inside the program.
- `match` on enum members gives exhaustiveness checking with `assert_never` (see Chapter 4).
- Enums can have methods and properties, so behavior that depends on the member can live on the enum instead of in `if` chains elsewhere.

```python
from enum import StrEnum

class Frequency(StrEnum):
    DAILY = "daily"
    INTRADAY = "intraday"

    @property
    def partition_by(self) -> str:
        return "trade_date" if self is Frequency.DAILY else "trade_hour"
```

## Interview questions

1. When would you use an `Enum` rather than a `Literal`?
   <details><summary>Answer</summary>

   `Literal` is lighter: good for a few string options in a function signature. `Enum` is better when the set is used in many places, needs iteration (`list(Frequency)`), needs behavior attached to members, or needs to be stored and parsed. Enums also give each value a single definition to search for.

   </details>

2. Why can `IntEnum` be risky?
   <details><summary>Answer</summary>

   Its members compare equal to plain integers and take part in arithmetic, so `Status.OK == 200` is true and `Status.OK + 1` is 201. That brings back the magic-number bugs enums are meant to prevent. Use it only when you need compatibility with integer APIs.

   </details>
