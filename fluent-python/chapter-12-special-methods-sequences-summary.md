# Chapter 12 – Special Methods for Sequences

## Core Idea
A custom sequence-like class with integer `__getitem__` and `__len__` can support indexing, fallback iteration, `in`-membership, and `reversed`. Slicing additionally requires `__getitem__` to handle `slice` objects. Implementing the full protocol correctly — including slicing returning new instances, dynamic attribute access, and hashing — requires understanding how Python dispatches each operation.

## Building a Multi-Dimensional Vector (running example)
The `Vector` class accepts any number of components, implementing the full sequence protocol step-by-step.

## Step 1: Sequence Protocol with `__getitem__` and `__len__`
```python
class Vector:
    def __init__(self, components):
        self._components = array.array('d', components)

    def __len__(self):
        return len(self._components)

    def __getitem__(self, index):
        return self._components[index]
```
Just these two methods give: `v[0]`, `v[-1]`, `for x in v`, `x in v`, `reversed(v)`.

## Step 2: Proper Slicing
`v[1:3]` should return a new `Vector`, not a raw `array`. Detect slices via `isinstance`:
```python
def __getitem__(self, key):
    if isinstance(key, slice):
        cls = type(self)
        return cls(self._components[key])
    return self._components[key]
```

## Step 3: Dynamic Attribute Access
Provide `v.x`, `v.y`, `v.z`, `v.t` for the first four components:
```python
shortcut_names = 'xyzt'

def __getattr__(self, name):
    if len(name) == 1 and name in shortcut_names:
        index = shortcut_names.index(name)
        if index < len(self):
            return self._components[index]
    raise AttributeError(f'{type(self).__name__!r} has no attribute {name!r}')

def __setattr__(self, name, value):
    # Forbid single-letter names to avoid inconsistency with __getattr__
    if len(name) == 1 and name in shortcut_names:
        error = "readonly attribute 'a' to 't'"
        raise AttributeError(error)
    super().__setattr__(name, value)
```
For read-only computed aliases such as `x`, guard assignment too; otherwise an instance attribute can shadow the alias. Unrelated `__getattr__` implementations do not inherently require `__setattr__`.

## Step 4: Hashing with `functools.reduce`
```python
def __hash__(self):
    hashes = (hash(x) for x in self._components)
    return functools.reduce(operator.xor, hashes, 0)   # 0 is identity for XOR

def __eq__(self, other):
    return len(self) == len(other) and all(a == b for a, b in zip(self, other))
```
Use `zip` + `all` instead of comparing full tuples to short-circuit early.

## Step 5: Custom `__format__` with Spherical Coordinates
```python
def __format__(self, fmt_spec=''):
    if fmt_spec.endswith('h'):         # hyperspherical coordinates
        fmt_spec = fmt_spec[:-1]
        coords = itertools.chain([abs(self)], self.angles())
        outer_fmt = '<{}>'
    else:
        coords = self
        outer_fmt = '({})'
    components = (format(c, fmt_spec) for c in coords)
    return outer_fmt.format(', '.join(components))
```

## Duck Typing and Protocols
Python's sequence protocol is informal: implement `__len__` and `__getitem__` and you get indexing, iteration, `in` and `reversed()` — no inheritance required. This is the essence of **duck typing**. Mutating operations need the *mutable* sequence protocol: `random.shuffle` swaps items in place, so it also needs `__setitem__`.

```python
class Shuffle:
    def __init__(self): self._items = [0, 2, 4, 6, 8]
    def __len__(self): return len(self._items)
    def __getitem__(self, i): return self._items[i]
    def __setitem__(self, i, value): self._items[i] = value

import random
random.shuffle(Shuffle())   # works, even without list inheritance
```

## How Slicing Works Internally
```python
class MySeq:
    def __getitem__(self, index):
        return index   # just return what Python sends

s = MySeq()
s[1:4]      # slice(1, 4, None)
s[1:4:2]    # slice(1, 4, 2)
s[1:4:2, 9] # (slice(1, 4, 2), 9)  — NumPy-style multidimensional
```

## Index normalization and protocol limits

Use `operator.index(key)` when converting integer-like indexes; `int(key)` would incorrectly accept values such as `1.5` or `'1'`. Built-in sequence storage already performs this protocol check. Let invalid indexes raise `IndexError`, invalid index types raise `TypeError`, and a zero slice step raise `ValueError`.

`slice.indices(length)` normalizes omitted bounds and negative steps for custom storage. A slice need not return the same type in every API, but preserving the wrapper is usually helpful for a value sequence. Subclasses with extra constructor requirements may need a dedicated slice factory.

Implementing the legacy sequence operations does not automatically satisfy `isinstance(obj, Sequence)`. Inheriting from the ABC explicitly supplies useful mixins. Avoid hashing a wrapper over mutable components; XOR hashing also ignores component order, so prefer tuple hashing for immutable storage.

## Vector evolution, efficient equality, and hyperspherical formatting

The successive `Vector` versions reuse the two-dimensional object's representations and binary conversion, then add slicing, dynamic `x/y/z/t` access, hashing, efficient equality, and hyperspherical formatting. A one-letter shortcut is available only when that component exists. Preventing assignment to shortcuts avoids an instance attribute shadowing dynamic access, but the internal component array remains an implementation detail whose mutation could undermine a hashable design.

Compare lengths before `all(a == b for a, b in zip(self, other))`: ordinary `zip` stops at the shorter input. `reduce(operator.xor, map(hash, components), 0)` is an educational hash combination; XOR collisions, including order-insensitive collisions, are legal and are resolved by equality.

For hyperspherical output, magnitude is followed by angles derived from suffix magnitudes and the preceding component. The final angle is adjusted when the last component is negative. The book factors angle generation into a helper and a generator, then applies the existing format specification to each number. It illustrates reusable formatting logic, not a new storage representation.

### Focused example: separating coordinate calculation from formatting

A vector with n components has a magnitude and n−1 hyperspherical angles. Each angle uses the magnitude of the following components and the current component; the last angle needs a full-circle adjustment when the final component is negative.

```python
import math

def hyperspherical(components):
    values = tuple(components)
    if len(values) < 2:
        raise ValueError('at least two components are required')
    radius = math.hypot(*values)
    angles = []
    for index in range(1, len(values)):
        tail = math.hypot(*values[index:])
        angle = math.atan2(tail, values[index - 1])
        if index == len(values) - 1 and values[-1] < 0:
            angle = math.tau - angle
        angles.append(angle)
    return (radius, *angles)

def format_hyperspherical(components, spec='.3f'):
    return '<' + ', '.join(format(value, spec)
                           for value in hyperspherical(components)) + '>'

radius, angle = hyperspherical((0, -1))
assert radius == 1
assert math.isclose(angle, 3 * math.pi / 2)
assert format_hyperspherical((1, 0)) == '<1.000, 0.000>'
assert hyperspherical((1, 0, 0)) == (1.0, 0.0, 0.0)
```

This adaptation extracts the mathematical mechanism from `Vector.__format__`. The book uses a generator/helper method to feed coordinate values into a shared formatting path. For the zero vector, angles have no unique geometric meaning; any chosen representation needs a documented convention. This straightforward suffix calculation is educational, not an optimized high-dimensional implementation.

Source: pp. 398–402, 407–418, and 418–425.

## Worked example (standalone)

```python
from collections.abc import Sequence
from operator import index

class Vector(Sequence):
    def __init__(self, components):
        self._components = tuple(components)

    def __len__(self):
        return len(self._components)

    def __getitem__(self, key):
        if isinstance(key, slice):
            return type(self)(self._components[key])
        return self._components[index(key)]

v = Vector([10, 20, 30, 40])
assert v[-1] == 40
assert isinstance(v[1:3], Vector)
assert list(v[::-1]) == [40, 30, 20, 10]
assert v.index(30) == 2        # ABC mixin
assert v.count(10) == 1       # ABC mixin
assert list(range(*slice(None, None, -1).indices(len(v)))) == [3, 2, 1, 0]
try:
    v[1.5]
except TypeError:
    pass
else:
    raise AssertionError('fractional index must fail')
```

This example leaves equality and hashing at their default identity semantics. Immutable storage alone does not supply value-based equality.

## Practice and self-check

1. Predict: what key does Python pass for `v[1:4:2]`?
2. Implement: test empty slices, out-of-range indexes, and `v[::0]`; preserve the expected exception types.
3. Decide: explicit `__iter__` or indexed fallback for a wrapper whose indexing is expensive?

<details>
<summary>Answer cues</summary>

1. `slice(1, 4, 2)`.
2. Empty slices produce empty vectors; bad integer indexes raise `IndexError`; zero steps raise `ValueError`.
3. An explicit iterator over underlying storage can avoid repeated expensive indexed access.

</details>

Related: [sequence choices](chapter-02-array-of-sequences-summary.md), [ABCs](chapter-13-interfaces-protocols-abcs-summary.md). Reference: [sequence ABCs](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence).

## Closing Thoughts
Define the indexing and slicing contract first, then add the protocols callers need. Guard computed aliases against shadowing only when they must be read-only. Hash value sequences only when their equality-relevant storage is stable.
