# Chapter 16 – Operator Overloading

## Core Idea
Python allows user-defined classes to support infix operators (`+`, `*`, `@`, `==`, etc.) via special methods. The mechanism uses **forward and reverse methods** to let operands negotiate who handles the operation — without requiring either to know the other's type.

## Rules for Operator Overloading
1. You cannot change the meaning of operators for built-in types
2. You cannot create new operators (e.g. `<=>`)
3. `is`, `and`, `or`, and `not` have no dedicated overload methods; `__bool__` can influence truth testing but cannot change short-circuit semantics
4. Operators should return `NotImplemented` (not raise `TypeError`) when they cannot handle the operand type — this lets Python try the reflected operation on the other operand

## Forward and Reverse Methods
When Python evaluates `a + b`:
1. Calls `a.__add__(b)` — if it returns `NotImplemented`:
2. Calls `b.__radd__(a)` — if that also returns `NotImplemented`:
3. Raises `TypeError`

Exception: if the right operand's type is a strict subclass of the left operand's type and provides a different reflected implementation, its reflected method is tried first. Methods are looked up on operand types.

```python
def __add__(self, other):
    try:
        pairs = zip(self, other)
    except TypeError:
        return NotImplemented
    return Vector(a + b for a, b in pairs)

def __radd__(self, other):
    return self + other   # delegate to __add__
```

## Unary Operators
```python
def __abs__(self):
    return math.hypot(*self)   # magnitude

def __neg__(self):
    return Vector(-x for x in self)

def __pos__(self):
    return Vector(self)        # copy
```

## Scalar Multiplication
```python
def __mul__(self, scalar):
    if isinstance(scalar, (int, float)):
        return Vector(x * scalar for x in self)
    return NotImplemented

def __rmul__(self, scalar):
    return self * scalar       # commutative: delegate
```

## The `@` Matrix Multiplication Operator (Python 3.5+)
Supported via `__matmul__` / `__rmatmul__`:
```python
def __matmul__(self, other):
    if len(self) != len(other):
        raise ValueError('lengths must be equal')
    return sum(a * b for a, b in zip(self, other))  # dot product

def __rmatmul__(self, other):
    return self @ other
```

## Rich Comparison Operators
| Method | Operator | Reflected method |
|---|---|---|
| `__eq__` | `==` | `__eq__` (symmetric) |
| `__ne__` | `!=` | (auto-derived from `__eq__`) |
| `__lt__` | `<` | `__gt__` |
| `__le__` | `<=` | `__ge__` |
| `__gt__` | `>` | `__lt__` |
| `__ge__` | `>=` | `__le__` |

By default, `__ne__` delegates to `__eq__` and inverts a supported result, but preserves `NotImplemented`. Do not manually negate `NotImplemented`. Define only `__eq__` unless ordering is needed.

Use `functools.total_ordering` to auto-generate all comparison methods from `__eq__` and one of `__lt__`, `__le__`, `__gt__`, `__ge__`.

## Augmented Assignment Operators
`+=` calls `__iadd__` if defined; falls back to `__add__` + rebinding otherwise:
```python
def __iadd__(self, other):
    # Mutable types modify in place and return self
    for val in other:
        self._components.append(val)
    return self
```
Immutable types (like `Vector`) should NOT define `__iadd__` — Python will create a new object via `__add__` and rebind the variable automatically.

## `isinstance` in Operator Methods
Unlike other contexts, `isinstance` checks inside operator methods are acceptable when using **goose typing** to verify operand types. The proper check: return `NotImplemented` for unknown types; raise `TypeError` only when you are certain the operation is semantically wrong.

## `pathlib.Path` and the `/` Operator
A non-arithmetic real-world example:
```python
from pathlib import Path
p = Path('/etc') / 'init.d' / 'reboot'   # PosixPath('/etc/init.d/reboot')
```

## Unsupported types versus invalid values

`NotImplemented` is a return sentinel that asks Python to try another dispatch path. `NotImplementedError` is an exception for an unimplemented operation; they are unrelated contracts. If both equality methods decline, `==` falls back to identity; unsupported ordering normally raises `TypeError`.

An operand can have a supported type yet an invalid value: vectors with incompatible dimensions should raise a meaningful exception. `zip` alone truncates silently; choose equal-length validation or an explicit padding rule. A float-backed vector cannot accept complex components without changing its storage model.

Implement reflected operators where mixed operands are meaningful. For subtraction and division, reversing operands changes the calculation, so blindly delegating to the forward method is wrong. `__iadd__` may return a new object; omitting it is simply the usual choice for immutable values.

## Unary transformations and domain-specific operand policies

Unary `+` need not preserve either identity or value. Applying it to a `Decimal` uses the current arithmetic context and can round a previously created value. Applying it to a `Counter` removes entries with zero or negative counts. Operator meanings should follow the domain rather than assume every built-in behaves like an integer.

The book's vector addition uses `itertools.zip_longest(..., fillvalue=0.0)`, treating absent coordinates as zero; its dot-product `@` checks equal dimensions. These are deliberate and different dimension policies. The standalone `Point` below instead has exactly two coordinates.

`AddableBingoCage.__add__` produces a new cage from compatible tombolas. Its `__iadd__` also accepts other iterables, loads into the existing cage, and returns `self`. Thus `+` and `+=` may have different accepted operands and alias effects, but that difference needs a clear contract. Equality fallback eventually uses identity when both operands decline comparison; unsupported ordering raises `TypeError`.

### Focused example: unary plus is an operation, not always an identity

The operator may normalize a domain value according to rules that have no analogue for plain integers.

```python
from collections import Counter
from decimal import Decimal, localcontext
from itertools import zip_longest

value = Decimal('1.23456')
with localcontext() as context:
    context.prec = 4
    rounded = +value
assert rounded == Decimal('1.235')
assert value == Decimal('1.23456')

counts = Counter(apples=3, pears=0, oranges=-2)
assert +counts == Counter(apples=3)
assert counts['oranges'] == -2

def add_vectors(left, right):
    return tuple(a + b for a, b in zip_longest(left, right, fillvalue=0))

def dot(left, right):
    if len(left) != len(right):
        raise ValueError('dot product requires equal dimensions')
    return sum(a * b for a, b in zip(left, right))

assert add_vectors((1, 2), (10, 20, 30)) == (11, 22, 30)
assert dot((1, 2), (3, 4)) == 11
```

These helper functions make the dimension policies visible before embedding them in special methods. In the actual operators, unsupported operand types should return `NotImplemented` so reflected dispatch can try the other operand; an accepted type with invalid dimensions should raise the domain error.

Source: pp. 563–566, 566–576, and 577–585.

## Worked example (standalone)

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Vec:
    x: float
    y: float

    def __add__(self, other):
        if not isinstance(other, Vec):
            return NotImplemented
        return Vec(self.x + other.x, self.y + other.y)

    def __mul__(self, scalar):
        if not isinstance(scalar, (int, float)):
            return NotImplemented
        return Vec(self.x * scalar, self.y * scalar)

    __rmul__ = __mul__

v = Vec(1, 2)
assert v + Vec(3, 4) == Vec(4, 6)
assert 3 * v == v * 3 == Vec(3, 6)
assert v.__add__(10) is NotImplemented
alias = v
v += Vec(1, 1)
assert v == Vec(2, 3)
assert alias == Vec(1, 2)       # immutable addition rebinds v
try:
    v + 10
except TypeError:
    pass
else:
    raise AssertionError('unsupported addition must fail')
```

## Practice and self-check

1. Predict: does returning `NotImplemented` immediately raise an exception?
2. Implement: subtraction for `Vec`, including a deliberate policy for reflected subtraction.
3. Decide: should vectors of unequal length truncate, pad, or reject addition in your domain?

<details>
<summary>Answer cues</summary>

1. No; the interpreter continues operator negotiation.
2. Subtract corresponding components; reverse subtraction must compute `other - self`, not `self - other`.
3. The choice is domain-specific. Mathematical fixed-dimensional vectors usually reject mismatch; document and test any padding behavior.

</details>

Related: [equality and hashes](chapter-11-pythonic-object-summary.md). Reference: [numeric emulation](https://docs.python.org/3/reference/datamodel.html#emulating-numeric-types).

## Closing Thoughts
Return `NotImplemented` for unsupported operand types, validate supported operands, and keep forward and reflected semantics consistent. Add only operators whose meaning is clear to callers.
