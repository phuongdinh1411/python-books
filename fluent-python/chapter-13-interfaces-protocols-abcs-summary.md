# Chapter 13 – Interfaces, Protocols, and ABCs

## Core Idea
Python supports **four approaches to typing**, each with different trade-offs. Choosing the right approach — duck typing, goose typing, static duck typing, or static typing — depends on how much you need runtime safety, static checking, and flexibility with third-party types.

## The Typing Map (Figure 13-1)

| Approach | How compatibility is determined | Checked at |
|---|---|---|
| **Duck typing** | Does the object have the right methods? (dynamic) | Runtime |
| **Goose typing** | Does the object inherit from an ABC or is it registered? | Runtime (`isinstance`) |
| **Static duck typing** | Does the object structurally match a `Protocol`? | Static analysis |
| **Static nominal typing** | Does the object's declared type match? | Static analysis |

## Duck Typing
Python goes to great lengths to make built-in protocols work with partial implementations:
- A class with only `__getitem__` is iterable and supports `in`
- A class with `__len__` + `__getitem__` is treated as a sequence
- Monkey-patching (adding methods at runtime) can make an object satisfy a protocol

```python
# fragment
from collections import abc

class Struggle:
    def __len__(self): return 23

isinstance(Struggle(), abc.Sized)   # True: Sized.__subclasshook__ only checks for __len__
# ...but for, `in` and reversed() all raise TypeError: iteration falls back on __getitem__, not __len__

# Monkey-patch to satisfy the shuffle protocol:
FrenchDeck.__setitem__ = lambda self, pos, card: self._cards.__setitem__(pos, card)
random.shuffle(deck)   # now works
```

Defensive coding: use `try/except` rather than `hasattr`/`isinstance` (EAFP style).

## Goose Typing (ABCs)
Abstract Base Classes enforce explicit contracts:
```python
from collections.abc import MutableMapping

class MyMap(MutableMapping):
    def __getitem__(self, key): ...
    def __setitem__(self, key, val): ...
    def __delitem__(self, key): ...
    def __iter__(self): ...
    def __len__(self): ...
    # get, pop, update, etc. provided by MutableMapping mixin methods
```

### Standard ABCs in `collections.abc`

| ABC | Required methods |
|---|---|
| `Iterable` | `__iter__` |
| `Container` | `__contains__` |
| `Sized` | `__len__` |
| `Callable` | `__call__` |
| `Sequence` | `__getitem__`, `__len__` |
| `MutableSequence` | + `__setitem__`, `__delitem__`, `insert` |
| `Mapping` | `__getitem__`, `__len__`, `__iter__` |
| `MutableMapping` | + `__setitem__`, `__delitem__` |
| `Set` | `__contains__`, `__iter__`, `__len__` |

### Virtual Subclasses (Registration)
A class can satisfy an ABC without inheriting from it:
```python
@MyABC.register
class ThirdPartyClass: ...

isinstance(ThirdPartyClass(), MyABC)  # True
```
Or use `__subclasshook__` to define structural ABCs (like checking for a method name).

## Static Protocols (Python 3.8+)
```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Drawable(Protocol):
    def draw(self) -> None: ...

def render(obj: Drawable) -> None:
    obj.draw()
```
Any class with a `draw()` method satisfies `Drawable` — no inheritance needed. Static checkers verify the signature; `@runtime_checkable` enables shallow `isinstance` checks.

### Designing Good Protocols
- Keep protocols small — one or two methods
- Name them after the behaviour: `Sortable`, `Hashable`, `Closeable`
- Extend by composing: `class SortableHashable(Sortable, Hashable, Protocol): ...`
- Use `Protocol` for third-party/legacy types; use ABCs when you control all the types

### Extending Protocols
```python
from collections.abc import Iterator
from typing import Protocol, TypeVar

T_co = TypeVar('T_co', covariant=True)

class SizedIterable(Protocol[T_co]):
    def __len__(self) -> int: ...
    def __iter__(self) -> Iterator[T_co]: ...
```
Define the structural members directly; a protocol cannot freely inherit from ordinary concrete classes or ABCs.

## Numbers ABCs vs Numeric Protocols
| | `numbers.Number` hierarchy | `SupportsFloat`, `SupportsInt`, etc. |
|---|---|---|
| Runtime `isinstance` | ✅ Reliable | ⚠️ Issues with `complex` interplay |
| Static type checking | ❌ Not recommended | ✅ Works well |

Prefer `numbers` ABCs for runtime checks; numeric `Supports*` protocols for static checking.

## Recognition does not establish correctness

ABC registration changes `isinstance` and `issubclass` recognition; it does not add mixin methods, validate implementations, or put the ABC in the registered class's MRO. ABC inheritance prevents instantiation until abstract members are implemented, but does not prove their behavior is correct.

A `@runtime_checkable` protocol performs shallow member-presence checks, not full signature or annotation checks. A class with `draw(self, color)` may pass a runtime `Drawable` check yet fail `render(obj)` because a required argument is missing.

Use the smallest useful parameter contract: a function that only writes text needs `write`, not an entire file API. Protocols can describe third-party types and classes you own. ABCs are useful when you want shared implementations or explicit runtime membership. Neither tool validates external data values.

## Abstract contracts, inherited mixins, and virtual subclasses

`Tombola` makes `load` and `pick` abstract but implements `loaded` and `inspect` using those operations. Its default `inspect` repeatedly picks until empty, restores the items, and returns a sorted tuple. That mixin behavior is useful only if implementations honor the loading and exhaustion contracts; an ABC checks abstract method availability, not semantic correctness.

`BingoCage` and `LotteryBlower` inherit the ABC and therefore receive its concrete methods. `TomboList` is registered as a virtual subclass: registration changes recognition but does not insert `Tombola` into its MRO or give it the mixin methods. `__subclasshook__` can recognize structural relationships, but should return `NotImplemented` when it cannot decide rather than reject unrelated cases prematurely.

The static `SupportsDouble` example requires only multiplication by an integer, not the whole numeric tower. Small protocols make the actual operation contract explicit and easier to implement. Runtime protocol checks recognize attribute presence, not full annotated signature compatibility.

### Focused example: registration supplies recognition, not implementation

This deterministic miniature of the `Tombola` contract isolates ABC mechanics from random-number policy.

```python
from abc import ABC, abstractmethod

class Tombola(ABC):
    @abstractmethod
    def load(self, items):
        pass

    @abstractmethod
    def pick(self):
        raise LookupError('empty')

    def inspect(self):
        items = []
        while True:
            try:
                items.append(self.pick())
            except LookupError:
                break
        self.load(items)
        return tuple(sorted(items))

    def loaded(self):
        return bool(self.inspect())

class Cage(Tombola):
    def __init__(self, items):
        self.items = list(items)

    def load(self, items):
        self.items.extend(items)

    def pick(self):
        if not self.items:
            raise LookupError('empty')
        return self.items.pop()

@Tombola.register
class ExternalBag:
    pass

cage = Cage([3, 1, 2])
assert cage.inspect() == (1, 2, 3)
assert cage.loaded() and len(cage.items) == 3
assert isinstance(ExternalBag(), Tombola)
assert Tombola not in ExternalBag.__mro__
assert not hasattr(ExternalBag(), 'inspect')
```

Registering the deliberately incomplete external class demonstrates the limit of recognition: it even accepts a class without the required behavior. In real usage, the adapter or implementation must provide the whole contract and pass behavioral tests. The default inspection also assumes items are mutually sortable and may alter selection order while restoring contents.

Source: pp. 451–466 and 466–481.

## Worked example (standalone)

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class TextSink(Protocol):
    def write(self, text: str) -> int: ...

class MemorySink:
    def __init__(self):
        self.parts: list[str] = []

    def write(self, text: str) -> int:
        self.parts.append(text)
        return len(text)

def emit(sink: TextSink, lines: list[str]) -> None:
    for line in lines:
        sink.write(line + '\n')

sink = MemorySink()           # no Protocol inheritance
assert isinstance(sink, TextSink)
emit(sink, ['Ada', 'Grace'])
assert ''.join(sink.parts) == 'Ada\nGrace\n'
```

The runtime assertions show this implementation works. A static checker checks whether its method signature satisfies `TextSink`; tests still need to establish the intended write behavior.

## Practice and self-check

1. Predict: does registering a class with `Sequence.register` give it `.index()`?
2. Implement: a `Flushable` protocol and a function that flushes after writing. State whether your function needs one combined protocol or two separate objects.
3. Decide: protocol or ABC for plugins that need both a shared default implementation and explicit runtime membership?

<details>
<summary>Answer cues</summary>

1. No. Registration adds recognition, not methods.
2. Define `flush() -> None`; combine protocol members if one object must support both operations.
3. An ABC is a reasonable fit; a protocol alone specifies compatibility without supplying those guarantees.

</details>

Related: [function annotations](chapter-08-type-hints-in-functions-summary.md), [generic protocols](chapter-15-more-type-hints-summary.md). Reference: [Protocol and runtime checking](https://docs.python.org/3/library/typing.html#typing.runtime_checkable).

## Closing Thoughts
Duck typing is Python's foundation; it is fluid and powerful but provides no static guarantees. Goose typing adds runtime contracts through ABCs, enabling `isinstance` checks and mixin methods. Static protocols bridge duck typing and static analysis. The right choice depends on context: use duck typing by default, ABCs when you want explicit runtime contracts on a class hierarchy you control, and protocols when writing typed library code.
