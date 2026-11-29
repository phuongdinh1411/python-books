# Chapter 5 – Data Class Builders

## Core Idea
Python offers three class builders — `collections.namedtuple`, `typing.NamedTuple`, and `@dataclass` — that eliminate the boilerplate of writing `__init__`, `__repr__`, and `__eq__` by hand. Choosing the right builder depends on whether you need immutability, type hints, or full class flexibility.

## Three Builders at a Glance

| Feature | `namedtuple` | `NamedTuple` | `@dataclass` |
|---|---|---|---|
| Base type | `tuple` subclass | `tuple` subclass | Plain class |
| Mutable | No | No | Yes (default); `frozen=True` blocks ordinary field assignment |
| Type hints | No | Yes | Yes |
| Default values | Limited | Yes | Yes (`field(default=...)`) |
| Methods | Add later | Define in class body | Define in class body |
| `__slots__` | Built in | Built in | `@dataclass(slots=True)` (3.10+) |

## `collections.namedtuple`
```python
from collections import namedtuple
City = namedtuple('City', ['name', 'country', 'population'])
tokyo = City('Tokyo', 'JP', 36.933)
tokyo.name       # 'Tokyo'
tokyo._asdict()  # {'name': 'Tokyo', ...}
```

## `typing.NamedTuple`
```python
from typing import NamedTuple

class City(NamedTuple):
    name: str
    country: str
    population: float = 0.0   # default value

    def description(self) -> str:  # can add methods
        return f'{self.name}, {self.country}'
```

## `@dataclass`
```python
from dataclasses import dataclass, field

@dataclass
class City:
    name: str
    country: str
    population: float = 0.0
    tags: list[str] = field(default_factory=list)  # mutable default
```

### Important `field()` Options
- `default` — scalar default value
- `default_factory` — callable that produces a new default (use for lists, dicts)
- `init=False` — exclude from `__init__`; useful for computed attributes
- `repr=False` — exclude from `__repr__`
- `compare=False` — exclude from `__eq__` and ordering

### `@dataclass` Class Options
```python
# fragment: alternative decorator options; use one, or combine them in one call
@dataclass(frozen=True)   # blocks field assignment; eq=True also generates __hash__
@dataclass(order=True)    # generate __lt__, __le__, __gt__, __ge__
@dataclass(slots=True)    # use __slots__ for compact storage (3.10+)
@dataclass(eq=False)      # skip __eq__ generation
```

### Post-Init Processing
```python
@dataclass
class C:
    a: float
    b: float
    c: float = field(init=False)

    def __post_init__(self):
        self.c = self.a + self.b
```

## Type Hints 101
Annotations in class bodies are **purely descriptive at runtime**; Python does not enforce them automatically:
```python
class Foo:
    x: int = 'hello'   # valid Python — no error raised
```
Static checkers (mypy, pyright) read annotations and flag violations. Use `typing.ClassVar` to annotate class-level attributes that should not appear in `__init__`:
```python
from typing import ClassVar
@dataclass
class C:
    count: ClassVar[int] = 0  # class attribute, not a field
```

## Pattern Matching with Class Instances
Data class builders auto-generate `__match_args__`, enabling positional patterns:
```python
@dataclass
class Point:
    x: float
    y: float

match p:
    case Point(0, 0):
        print("origin")
    case Point(x, 0):
        print(f"on x-axis at {x}")
```

## Data Class as Code Smell
A class with only data and no behaviour (a "data class") may indicate **missing encapsulation**. Consider whether some of the code that manipulates the data belongs inside the class. Exceptions:
- **Scaffolding**: start with a data class while building early, add methods later
- **Intermediate representation**: DTO pattern for serialisation boundaries

## Equality, validation, and derived fields

Named tuples use tuple equality: records with different named-tuple types can compare equal when their positional values match. Generated dataclass equality requires the identical class and equal comparison fields. This matters when records become keys or cross domain boundaries.

`frozen=True` is shallow: a list field can still mutate and makes the generated hash fail. `unsafe_hash=True` does not make mutable value objects safe as keys. Prefer immutable field types for hashable records.

`InitVar[T]` accepts initialization-only data and passes it to `__post_init__` without making it a stored field. `ClassVar[T]` denotes class state. `kw_only=True` can keep call sites readable and avoid accidental positional coupling. `asdict()` recursively converts nested dataclasses and deep-copies other values; it is not a zero-cost view or a general JSON serializer.

## Inspection APIs and annotation semantics

| Task | Named-tuple variants | Dataclass |
|---|---|---|
| List fields | `Record._fields` | `dataclasses.fields(Record)` returns `Field` metadata |
| Inspect defaults | `Record._field_defaults` | Each `Field.default` / `Field.default_factory`; `MISSING` means absent |
| Build from an iterable | `Record._make(values)` | Expand arguments according to the constructor |
| Copy with changes | `record._replace(name=value)` | `dataclasses.replace(record, name=value)` |
| Build a class dynamically | `namedtuple` / `NamedTuple` factory | `dataclasses.make_dataclass` |

Despite their underscores, the named-tuple methods above are documented public APIs designed to avoid collisions with field names. Named-tuple defaults apply to the rightmost fields. Dataclass field inspection excludes `ClassVar` and `InitVar` pseudofields.

In a plain class, `x: int` records an annotation but creates no `x` value. `x: int = 1` also binds a class attribute. Builders interpret those annotations to create instance fields; ordinary non-slotted dataclass fields are not automatically property-like validation descriptors. Use `typing.get_type_hints` when resolved type information is required, with the namespace and evaluation cautions in Chapter 15.

The Dublin Core `Resource` example combines required and optional metadata, enums, dates, and per-instance list defaults. Its custom multiline representation iterates over `fields(cls)` and reads each value with `getattr`, avoiding a second handwritten list of field names.

### Focused example: defaults, field metadata, and replacement

Inspection APIs let serializers, representations, and tests follow the declared schema instead of maintaining a second list of names.

```python
from collections import namedtuple
from dataclasses import dataclass, field, fields, replace
from typing import ClassVar

Coordinate = namedtuple('Coordinate', 'lat lon reference', defaults=['WGS84'])
point = Coordinate._make([51.5, -0.1, 'WGS84'])
assert Coordinate._fields == ('lat', 'lon', 'reference')
assert Coordinate._field_defaults == {'reference': 'WGS84'}
assert point._replace(lon=0).lon == 0

@dataclass
class Resource:
    title: str
    subjects: list[str] = field(default_factory=list)
    schema: ClassVar[str] = 'Dublin Core'

original = Resource('Python', ['programming'])
revised = replace(original, title='Fluent Python')
assert [f.name for f in fields(Resource)] == ['title', 'subjects']
assert revised.subjects is original.subjects
assert Resource('Other').subjects is not original.subjects
```

`replace` is not a deep copy: unchanged mutable fields remain shared, while the generated initialization path runs again. `asdict` recursively converts dataclasses and containers and deep-copies other values; use `{f.name: getattr(obj, f.name) for f in fields(obj)}` when a shallow field projection is what you intend. `ClassVar` contributes no instance field; `InitVar` passes initialization-only data to `__post_init__` and is likewise omitted by `fields`.

Source: pp. 167–178 and 187–189.

## Worked example (standalone)

```python
from dataclasses import dataclass, field, replace

@dataclass(frozen=True)
class Reading:
    value: float
    unit: str = 'C'
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if self.unit == 'C' and self.value < -273.15:
            raise ValueError('below absolute zero')

reading = Reading(20, tags=('indoor',))
updated = replace(reading, value=21)
assert reading.value == 20
assert updated.value == 21
assert len({reading, Reading(20, tags=('indoor',))}) == 1

try:
    replace(reading, value=-300)
except ValueError:
    pass
else:
    raise AssertionError('replacement must preserve validation')
```

`replace()` constructs a new instance and runs generated initialization plus `__post_init__`; it is useful for validated updates. Post-init checks on mutable dataclasses do not automatically validate later field assignment.

## Practice and self-check

1. Predict: can a frozen dataclass with a `list` field be hashed successfully?
2. Implement: add an initialization-only source label using `InitVar`; validate it without storing it.
3. Decide: tuple-compatible `NamedTuple` or class-specific dataclass equality for domain IDs?

<details>
<summary>Answer cues</summary>

1. Not with the usual generated hash including that list field; hashing raises `TypeError`.
2. Declare `source: InitVar[str]` and accept `source` in `__post_init__`.
3. Dataclass equality avoids accidental equivalence with plain tuples or unrelated named tuples.

</details>

Related: [hash contracts](chapter-11-pythonic-object-summary.md), [descriptor-backed fields](chapter-23-attribute-descriptors-summary.md). Reference: [dataclasses](https://docs.python.org/3/library/dataclasses.html).

## Closing Thoughts
Use `@dataclass` for flexible records with class-specific equality, `NamedTuple` for typed tuple-compatible records, and `namedtuple` for dynamically specified field names. Pure data objects are appropriate at serialization boundaries; move validation and domain behavior into the class when callers otherwise repeat it.
