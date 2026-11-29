# Chapter 1 – The Python Data Model

## Core Idea
The Python Data Model is the API that makes objects play well with the language. It formalizes the interfaces for sequences, functions, iterators, coroutines, classes, and context managers through **special methods** (dunder methods), making Python internally consistent and extensible.

## The Data Model as a Framework
Python works like a framework: you write methods that the **interpreter** calls, not your own application code. For example, `obj[key]` triggers `obj.__getitem__(key)`. This means any class can integrate with built-in syntax just by implementing the right dunder methods.

The key insight is that `len(collection)` rather than `collection.len()` is not a quirk — it's the expression of this model. Built-ins like `len`, `iter`, `repr`, `abs`, and operators delegate to special methods.

## Special Methods You Implement
Python invokes special methods in response to:
- **Collections**: `__len__`, `__getitem__`, `__setitem__`, `__delitem__`, `__contains__`
- **Iteration**: `__iter__`, `__next__`, `__reversed__`; async variants `__aiter__`, `__anext__`
- **Operator overloading**: `__add__`, `__mul__`, `__eq__`, `__lt__`, etc.
- **String representation**: `__repr__`, `__str__`, `__format__`, `__bytes__`
- **Boolean/numeric conversion**: `__bool__`, `__int__`, `__float__`, `__hash__`
- **Attribute access**: `__getattr__`, `__setattr__`, `__getattribute__`, `__delattr__`
- **Context managers**: `__enter__`, `__exit__`; async: `__aenter__`, `__aexit__`
- **Callable objects**: `__call__`
- **Object lifecycle**: `__new__`, `__init__`, `__del__`
- **Class metaprogramming**: `__init_subclass__`, `__class_getitem__`

## A Pythonic Card Deck Example
By implementing just `__len__` and `__getitem__`, a custom `FrenchDeck` class can:
- Return its length via `len(deck)`
- Be indexed and sliced: `deck[0]`, `deck[-1]`, `deck[::2]`
- Be iterated with `for card in deck`
- Be sorted with `sorted(deck, key=spades_high)`
- Support `random.choice(deck)` and `random.shuffle(deck)` (with `__setitem__`)

All that from just two methods — by delegating to Python's built-in machinery.

## Why `len` Is Not a Method
In CPython, built-in containers expose their length through C-level slots; lists and tuples store their size, so `len()` is O(1) for them. A user-defined `__len__` can do arbitrary work, so constant-time length is not a language guarantee. The uniform `len(obj)` API lets both implementations participate.

## The Collection ABC
`collections.abc.Collection` requires three abstract methods:
- `__len__` → `Sized`
- `__iter__` → `Iterable`
- `__contains__` → `Container`

Three important specializations:
- `Sequence` (list, str) — reversible, ordered
- `Mapping` (dict) — key→value lookup
- `Set` (set, frozenset) — membership and set algebra operators

## Protocol dispatch and truth values

Implicit special-method lookup usually happens on the object's type. Assigning `obj.__len__` on one instance does not change `len(obj)`. Prefer calling `len(obj)` over calling its dunder directly: the built-in performs protocol dispatch and validates the result.

Truth testing tries `__bool__`, then `__len__`; an object with neither is truthy. Return an actual `bool` from `__bool__` and a non-negative integer from `__len__`. Defining the latter therefore changes both length and truth testing.

## Numeric emulation and collection contracts

The chapter introduces two complementary examples: `FrenchDeck` integrates with sequence operations, while a small two-dimensional `Vector` integrates with numeric syntax. For `Vector`, `__abs__` computes magnitude, `__add__` returns a new vector, and `__mul__` scales its components. `__repr__` makes the result inspectable; `__bool__` makes the zero vector false. The point is consistent behavior with built-ins, not implementing every possible operator immediately. Reflected operations and unsupported operands are developed in Chapter 16.

The collection diagram distinguishes `Sequence`, `Mapping`, and `Set` interfaces. Their common `Collection` contract combines iteration, size, and membership, but their additional operations differ: indexing is not a universal collection requirement.

### Focused example: a vector participating in Python syntax

This compact adaptation shows the numeric protocol separately from the deck's sequence protocol. Operations return new values instead of mutating their operands.

```python
import math

class Vector:
    def __init__(self, x=0, y=0):
        self.x, self.y = x, y

    def __repr__(self):
        return f'Vector({self.x!r}, {self.y!r})'

    def __abs__(self):
        return math.hypot(self.x, self.y)

    def __bool__(self):
        return bool(abs(self))

    def __add__(self, other):
        if not isinstance(other, Vector):
            return NotImplemented
        return Vector(self.x + other.x, self.y + other.y)

    def __mul__(self, scalar):
        if not isinstance(scalar, (int, float)):
            return NotImplemented
        return Vector(self.x * scalar, self.y * scalar)

v = Vector(3, 4)
assert abs(v) == 5
assert repr(v + Vector(1, 2)) == 'Vector(4, 6)'
assert repr(v * 2) == 'Vector(6, 8)'
assert not Vector() and bool(v)
```

`repr`, `abs`, `bool`, `+`, and `*` are independent entry points. Defining multiplication in this direction does not yet support `2 * v`; that requires reflected dispatch, explained in Chapter 16.

Source: Ramalho, 2nd ed., “How Special Methods Are Used,” pp. 8–15, and “Overview of Special Methods,” pp. 15–17.

## Worked example (standalone)

A read-only deck gets iteration through the legacy indexed-sequence fallback. Iteration asks for indexes starting at zero until `__getitem__` raises `IndexError`.

```python
from collections import namedtuple
from random import choice

Card = namedtuple('Card', 'rank suit')

class Deck:
    def __init__(self):
        self._cards = [Card(rank, suit)
                       for suit in ('clubs', 'diamonds', 'hearts', 'spades')
                       for rank in range(2, 15)]

    def __len__(self):
        return len(self._cards)

    def __getitem__(self, key):
        return self._cards[key]

deck = Deck()
assert len(deck) == 52
assert deck[-1] == Card(14, 'spades')
assert len(deck[:3]) == 3
assert sum(card.suit == 'hearts' for card in deck) == 13
assert choice(deck) in deck
```

Shuffling requires mutation through `__setitem__`; the read-only protocol does not provide it. A slice here returns a list because the method delegates directly to list storage.

## Practice and self-check

1. Predict: if `__len__` returns zero and `__bool__` returns `True`, what is `bool(obj)`?
2. Implement: add `__contains__` backed by a set. Which operation becomes cheaper, and what extra memory does it cost?
3. Decide: should a deck inherit from `list`, or expose only the operations its callers need?

<details>
<summary>Answer cues</summary>

1. `True`; `__bool__` takes precedence.
2. Membership changes from a linear scan to average O(1) lookup, at the cost of a second collection. Keep both representations synchronized if mutation is allowed.
3. A small protocol avoids exposing unwanted list mutations. Inherit only when the full list contract fits.

</details>

Related: [sequence implementations](chapter-12-special-methods-sequences-summary.md), [ABCs and protocols](chapter-13-interfaces-protocols-abcs-summary.md). Reference: [Python data model](https://docs.python.org/3/reference/datamodel.html#special-method-lookup).

## Closing Thoughts
Understanding the data model is the prerequisite for writing truly Pythonic code. Every part of the language — from `for` loops to `with` statements to `+` operators — is defined in terms of special methods. Build objects that speak this protocol and they immediately work everywhere Python works.
