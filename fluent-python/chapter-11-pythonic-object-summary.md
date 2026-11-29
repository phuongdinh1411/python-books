# Chapter 11 – A Pythonic Object

## Core Idea
A **Pythonic** class integrates naturally with the language: it supports `repr`, `str`, `format`, hashing, comparison, and the iteration protocol by implementing special methods. The goal is not to parade every feature, but to use the minimum set that fulfils real requirements — and to do so correctly.

## Object Representations
Every object should support at least one developer-friendly representation:
- `__repr__` — unambiguous; used in the REPL and `repr()`; ideally evaluable: `repr(v)` looks like `Vector2d(3.0, 4.0)`
- `__str__` — user-friendly; used by `print()` and `str()`; fallback is `__repr__`
- `__format__` — supports the format spec in f-strings: `f'{v:.2f}'`
- `__bytes__` — bytes representation; used by `bytes()`

## Alternative Constructors
```python
@classmethod
def frombytes(cls, octets):
    typecode = chr(octets[0])
    memv = memoryview(octets[1:]).cast(typecode)
    return cls(*memv)
```
`@classmethod` takes `cls` as first argument and is called on the class. `@staticmethod` is just a regular function in a class namespace — prefer module-level functions when there is no relationship to the class.

## `classmethod` vs `staticmethod`
| | `@classmethod` | `@staticmethod` |
|---|---|---|
| First argument | `cls` | none (regular function) |
| Typical use | Alternative constructors | Utility related to class but not needing `cls` or `self` |
| Access to class | Yes | No |

## Formatted Displays
```python
def __format__(self, fmt_spec=''):
    if fmt_spec.endswith('p'):          # polar coordinates
        fmt_spec = fmt_spec[:-1]
        coords = (abs(self), self.angle())
        outer_fmt = '<{}, {}>'
    else:
        coords = self
        outer_fmt = '({}, {})'
    components = (format(c, fmt_spec) for c in coords)
    return outer_fmt.format(*components)
```

## Making an Object Hashable
Hashable objects must satisfy: `a == b → hash(a) == hash(b)`.
- Define `__eq__` and `__hash__` together
- If `__eq__` is defined but not `__hash__`, the class becomes unhashable
- Use `hash(tuple(self))` or XOR individual field hashes

```python
def __hash__(self):
    return hash((self.x, self.y))

def __eq__(self, other):
    if not isinstance(other, Vector2d):
        return NotImplemented
    return (self.x, self.y) == (other.x, other.y)
```

## Read-Only Attributes with Properties
```python
class Vector2d:
    def __init__(self, x, y):
        self.__x = float(x)   # name-mangled: _Vector2d__x
        self.__y = float(y)

    @property
    def x(self):
        return self.__x

    @property
    def y(self):
        return self.__y
```
Name mangling (`__x`) prevents accidental access from subclasses while `@property` provides clean read access.

## `__slots__`
Replaces `__dict__` with a fixed set of attributes; saves memory significantly for millions of instances:
```python
class Vector2d:
    __slots__ = ('__x', '__y')
```
**Caveats:**
- Subclasses need their own `__slots__` to get the savings
- Instances cannot have arbitrary attributes
- Use only when profiling confirms memory is the bottleneck

## Overriding Class Attributes
Instance attributes shadow class attributes:
```python
class Vector2d:
    typecode = 'd'   # class attribute

v = Vector2d(1, 2)
v.typecode = 'f'     # creates instance attribute, shadows class attribute
Vector2d.typecode    # still 'd'
```

## Hashing requires stable equality

A value object's equality-relevant state must remain stable while it is used as a dict key or set element. Read-only properties prevent ordinary public assignment, but name mangling is not security: callers can still reach the mangled storage. `__slots__` limits attribute storage and does not make values immutable.

Hash collisions are permitted. `hash((x, y))` incorporates order and usually distributes values better than XOR, which gives `(x, y)` and `(y, x)` the same hash. Defining equality across unrelated types is a policy choice; return `NotImplemented` for unsupported types so Python can negotiate comparison.

The chapter's raw-array byte format uses native machine representation. An application wire format also needs an explicit byte order, version, shape, and validation. Never use `eval(repr(obj))` on untrusted input just because a representation looks reconstructible.

## Positional class patterns, name mangling, and binary representation

`Vector2d.__match_args__ = ('x', 'y')` enables `case Vector2d(x, y)` as positional attribute matching. Keyword patterns such as `case Vector2d(x=0, y=y)` do not require `__match_args__`. Neither form requires the object to be a sequence, and matching calls normal attribute access rather than a constructor.

Double-leading-underscore names are mangled, for example `__x` in `Vector2d` becomes `_Vector2d__x`. This avoids accidental clashes in subclasses; it is not security or absolute privacy. Read-only properties prevent ordinary assignment but do not make every object reachable from an instance immutable.

The serialized vector combines a type-code byte and packed component bytes. `frombytes` interprets that representation through a cast memory view; this deliberately compact teaching format has portability limitations concerning type codes, native byte order, and malformed input. Overriding `typecode` in a subclass changes both precision/storage and serialized output.

### Focused example: class patterns are attribute patterns, not sequence patterns

Positional patterns translate through `__match_args__`; keyword patterns name attributes directly. Neither requires `__iter__` or `__getitem__`.

```python
class Vector2d:
    __match_args__ = ('x', 'y')
    __slots__ = ('__x', '__y')

    def __init__(self, x, y):
        self.__x, self.__y = float(x), float(y)

    @property
    def x(self):
        return self.__x

    @property
    def y(self):
        return self.__y

def classify(vector):
    match vector:
        case Vector2d(0, 0):
            return 'origin'
        case Vector2d(x=0, y=y):
            return f'vertical:{y}'
        case Vector2d(x, y):
            return 'other'
    return 'not a vector'

assert classify(Vector2d(0, 0)) == 'origin'
assert classify(Vector2d(0, 2)) == 'vertical:2.0'
assert classify(Vector2d(3, 4)) == 'other'
assert classify((0, 0)) == 'not a vector'
assert Vector2d(1, 2)._Vector2d__x == 1.0
```

The last assertion intentionally demonstrates that mangling does not guarantee privacy. Slots remove ordinary instance-dictionary storage here, while read-only properties define the public assignment policy. Hashability would still require implementing consistent equality and ensuring component values do not change during key membership.

Source: pp. 365–369, 377–384, and 389–391.

## Worked example (standalone)

```python
from dataclasses import dataclass
from math import hypot

@dataclass(frozen=True, slots=True)
class Vector2d:
    x: float
    y: float

    def __iter__(self):
        yield self.x
        yield self.y

    def __abs__(self):
        return hypot(self.x, self.y)

    def __format__(self, spec=''):
        return f'({format(self.x, spec)}, {format(self.y, spec)})'

v = Vector2d(3, 4)
assert tuple(v) == (3, 4)
assert abs(v) == 5
assert format(v, '.1f') == '(3.0, 4.0)'
assert {v: 'position'}[Vector2d(3, 4)] == 'position'
assert v != (3, 4)
```

The dataclass supplies representation, equality, and hashing. Handwritten methods supply only the additional protocols needed by callers.

## Practice and self-check

1. Predict: does the same hash imply two vectors are equal?
2. Implement: `from_pair(cls, pair)` as a classmethod. Explain why it should return `cls(...)` rather than `Vector2d(...)`.
3. Decide: if coordinates must be mutable, should this object still have value-based hashing?

<details>
<summary>Answer cues</summary>

1. No; equality implies equal hashes, not the reverse.
2. Unpack the pair and call `cls(x, y)` so compatible subclasses receive their own type.
3. Usually leave it unhashable, or create a separate immutable key snapshot.

</details>

Related: [dataclass builders](chapter-05-data-class-builders-summary.md), [operator negotiation](chapter-16-operator-overloading-summary.md). Reference: [object hashing](https://docs.python.org/3/reference/datamodel.html#object.__hash__).

## Closing Thoughts
A well-crafted class uses the minimum set of special methods needed: `__repr__` always, `__str__` when user-facing display differs, `__hash__` + `__eq__` together when objects should be usable as dict keys, and `@property` when attributes need protection or computation. `__format__` and `__bytes__` add polish. `__slots__` is a memory optimisation, not a default.
