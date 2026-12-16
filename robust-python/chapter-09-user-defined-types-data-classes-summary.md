# Chapter 9: User-defined types: data classes

## Core idea
A data class is a class whose main job is to hold named fields. The `@dataclass` decorator writes `__init__`, `__repr__`, and `__eq__` for you, so you get named, typed fields without the boilerplate of a hand-written class.

## Data classes in action
```python
from dataclasses import dataclass

@dataclass
class NutritionInfo:
    calories: int
    fat: float
    carbs: float
    protein: float
```
- The `@dataclass` decorator auto-generates `__init__`, `__repr__`, and `__eq__`
- Fields are declared with type annotations; default values are optional
- Clearer than `dict` or `tuple` for heterogeneous, named data

## Key features

### String conversion (`__repr__`)
Auto-generated: `NutritionInfo(calories=250, fat=9.0, carbs=30.0, protein=5.0)`: readable in logs and debuggers without manual work.

### Equality (`__eq__`)
Auto-generated field-by-field comparison:
```python
NutritionInfo(250, 9.0, 30.0, 5.0) == NutritionInfo(250, 9.0, 30.0, 5.0)  # True
```

### Relational comparison (`order=True`)
```python
@dataclass(order=True)
class Version:
    major: int
    minor: int
    patch: int
```
Generates `__lt__`, `__le__`, `__gt__`, `__ge__` based on field order. Enables sorting.

### Immutability (`frozen=True`)
```python
@dataclass(frozen=True)
class Point:
    x: float
    y: float
```
- Frozen dataclasses block ordinary field reassignment, but are not deeply immutable. Generated hashing works only when hash-participating fields are hashable; a frozen dataclass containing a list is not usable as a dict key.
- Raises `FrozenInstanceError` on attempted mutation
- Good for value objects (coordinates, money amounts, identifiers)

## Comparison to other types

### Data classes vs. dictionaries
| | Dict | Data Class |
|---|---|---|
| Key access | `d["name"]` (runtime error on typo) | `d.name` (typechecker catches typos) |
| Type safety | Available with `TypedDict` or precise annotations | Available through annotations; no automatic runtime validation |
| Readability | Low | High |
| Memory per instance | A hash table per dict | An instance `__dict__`, or less with `slots=True` |

### Data classes vs. TypedDict
- `TypedDict` stays a real `dict` at runtime: required when you need `dict` compatibility (JSON, APIs)
- `dataclass` is a real class: preferred for internal domain models

### Data classes vs. namedtuple
| | namedtuple | dataclass |
|---|---|---|
| Mutable | No | Yes (unless `frozen=True`) |
| Inheritance | Awkward | Natural |
| Default values | Verbose | Clean |
| Methods | Possible by subclassing or using `typing.NamedTuple` | Full class methods |

Use `namedtuple` only when you need tuple unpacking or tuple compatibility. Prefer `dataclass` otherwise.

## Options the book does not cover

```python
from dataclasses import dataclass, field
from datetime import date

@dataclass(frozen=True, slots=True, kw_only=True)   # slots and kw_only: Python 3.10+
class Bar:
    security_id: int
    trade_date: date
    close: float
    tags: tuple[str, ...] = ()                          # immutable default is fine
    sources: list[str] = field(default_factory=list)    # a mutable default needs a factory
```

- `slots=True` stores fields in fixed slots instead of a per-instance `__dict__`: less memory per object and faster attribute access, which matters when you hold millions of small objects.
- `kw_only=True` forces keyword arguments, so adding a field does not silently shift positional arguments at call sites.
- `field(default_factory=list)` is required for mutable defaults; `sources: list[str] = []` raises `ValueError` at class definition.

### Which structure to use

| Need | Use |
|---|---|
| Internal value object, trusted data | `@dataclass(frozen=True, slots=True)` |
| Must stay a `dict` (JSON, driver rows) | `TypedDict` |
| Must behave as a tuple (unpacking, legacy APIs) | `typing.NamedTuple` |
| Untrusted input that must be validated and converted | pydantic `BaseModel` (Chapter 14) |
| Millions of rows | A DataFrame or Arrow table, not one object per row |

## Interview questions

1. What does `frozen=True` guarantee, and what does it not?
   <details><summary>Answer</summary>

   It blocks assignment to fields after construction (`FrozenInstanceError`) and makes the generated `__hash__` safe to use. It does not make field values immutable: a `list` field can still be appended to. For deep immutability use immutable field types such as tuples and frozensets.

   </details>

2. Why is `x: list[int] = []` an error in a dataclass?
   <details><summary>Answer</summary>

   A default value is evaluated once when the class is defined, so every instance would share the same list. `dataclasses` refuses common mutable defaults for that reason; use `field(default_factory=list)` so each instance gets a new list.

   </details>

3. Dataclass or pydantic model for a record read from a vendor file?
   <details><summary>Answer</summary>

   pydantic at the boundary, because the data is untrusted and needs validation and conversion (strings to dates, decimals). Inside the program, a plain dataclass or a DataFrame is fine once the data is validated. For millions of rows, validate with a vectorized schema check on the DataFrame instead of building a model per row.

   </details>
