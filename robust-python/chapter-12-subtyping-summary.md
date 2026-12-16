# Chapter 12: Subtyping

## Core idea
Subtyping creates relationships *between* types. When applied correctly it allows new behaviors to be added without breaking existing code. When applied incorrectly it creates fragile hierarchies that erode robustness. The guiding principle is the Liskov Substitution Principle (LSP).

## Inheritance
A child class inherits all attributes and methods of a parent class:
```python
class Animal:
    def speak(self) -> str: ...

class Dog(Animal):
    def speak(self) -> str:
        return "Woof"
```
- Child "is-a" parent: `Dog` IS-AN `Animal`
- Inherits behavior; can override and extend
- Tempting to overuse: not every "similar thing" relationship warrants inheritance

## Substitutability (Liskov substitution principle)
> If `S` is a subtype of `T`, then objects of type `T` may be replaced with objects of type `S` without altering any of the desirable properties of the program.

In practice: any subclass must be usable wherever the parent is expected, without surprises.

### LSP violations to avoid
- Strengthening preconditions (requiring more from callers than the parent did)
- Weakening postconditions (returning less/different than the parent guaranteed)
- Raising new exceptions the parent never raised
- Overriding a method so it does something completely different

### The classic violation: square extends rectangle
```python
class Rectangle:
    def set_width(self, w): self._width = w
    def set_height(self, h): self._height = h

class Square(Rectangle):  # WRONG: violates LSP
    def set_width(self, w):
        self._width = w
        self._height = w  # surprise side effect!
```
A `Square` cannot substitute for a `Rectangle` without surprising callers. Despite the geometric is-a relationship, the behavioral contract is broken.

## Design considerations

### When to use inheritance
- When the subtype truly IS-A supertype in terms of behavior, not just structure
- When you want polymorphism: callers treat different subtypes uniformly
- Keep hierarchies shallow: deep hierarchies are hard to reason about

### Composition over inheritance
Prefer building complex types from simpler ones:
```python
class Engine:
    def start(self): ...

class Car:
    def __init__(self):
        self._engine = Engine()  # HAS-AN Engine

    def start(self):
        self._engine.start()
```
- "HAS-A" relationship instead of "IS-A"
- More flexible: swap `Engine` implementation without changing `Car`
- Avoids the fragile base class problem
- Easier to reason about in isolation

### Abstract base classes
Use `ABC` and `@abstractmethod` to define a contract without a complete implementation:
```python
from abc import ABC, abstractmethod

class Notifier(ABC):
    @abstractmethod
    def send(self, message: str) -> None: ...
```
- Subtypes *must* implement abstract methods
- Enables polymorphism with typechecker support

## What the checker enforces about overrides

A typechecker checks overrides against the parent signature: parameters may accept more (contravariance), return types may promise more (covariance), never the reverse. `@typing.override` (Python 3.12, `typing_extensions` before) marks a method as an intended override, so the checker reports an error if the parent method is renamed or removed and your method silently stops overriding anything.

```python
from typing import override

class Loader:
    def load(self, day: date) -> Sequence[Row]: ...

class CachedLoader(Loader):
    @override
    def load(self, day: date) -> list[Row]: ...   # fine: list is a Sequence (return may narrow)
```

The checker cannot see behavioral LSP violations: a subclass with the same signature that raises on inputs the parent accepted, or that skips a side effect callers rely on. Those need tests run against every subclass, for example one parametrized test suite run against each implementation.

## Interview questions

1. Explain the Liskov Substitution Principle with an example that is not shapes.
   <details><summary>Answer</summary>

   Code written against a parent type must keep working with any subtype. Example: a `PriceSource.get(day)` contract returns prices or raises `NoData`. A subclass that returns an empty list on holidays instead of raising breaks callers that rely on the exception to skip the day. Same signature, different contract, so it is not substitutable.

   </details>

2. When do you choose composition over inheritance?
   <details><summary>Answer</summary>

   By default. Inherit only when the subtype honors the parent's whole behavioral contract and you want callers to treat them uniformly. Compose when you want to reuse behavior, swap implementations, or combine several capabilities; it keeps the dependency explicit and avoids fragile base classes.

   </details>
