# Chapter 10 – Design Patterns with First-Class Functions

## Core Idea
Several classic Gang-of-Four design patterns become simpler in Python because **functions are first-class objects**. Patterns that exist to pass behaviour as an argument — Strategy, Command, Template Method — can often be replaced by plain functions or callables, eliminating class hierarchies that exist only to wrap a single method.

## The Strategy Pattern Refactored
**Classic Strategy** uses a hierarchy of classes, each implementing a `discount(order)` method:

```python
class Order:
    def __init__(self, cart, customer, promotion=None):
        self.promotion = promotion

    def due(self):
        discount = 0 if self.promotion is None else self.promotion.discount(self)
        return self.total() - discount

class FidelityPromotion:
    def discount(self, order): ...
class BulkPromotion:
    def discount(self, order): ...
```

**Function-Oriented Strategy** replaces the strategy classes with plain functions:

```python
def fidelity_promo(order):
    return order.total() * 0.05 if order.customer.fidelity >= 1000 else 0

def bulk_promo(order):
    discount = sum(item.total() * 0.1 for item in order.cart if item.quantity >= 20)
    return discount

class Order:
    def __init__(self, cart, customer, promotion=None):
        self.promotion = promotion  # just a callable now

    def due(self):
        discount = 0 if self.promotion is None else self.promotion(self)
        return self.total() - discount

Order(cart, joe, fidelity_promo)  # pass the function directly
```

Benefits: no class hierarchy, no instances to create, each strategy is a module-level function directly inspectable and testable.

### Finding All Strategies Automatically
```python
promos = [v for _, v in inspect.getmembers(promotions, inspect.isfunction)]
best_promo = lambda order: max(p(order) for p in promos)
```

### Decorator-Enhanced Strategy
```python
promos = []

def promotion(func):
    promos.append(func)
    return func

@promotion
def fidelity_promo(order): ...

@promotion
def bulk_promo(order): ...
```

## The Command Pattern
Classic Command wraps an action in an object with `.execute()`. With first-class functions:

```python
# Instead of:
class PasteCommand:
    def __init__(self, doc): self.doc = doc
    def execute(self): self.doc.paste()

# Use:
menu.add_item('Paste', lambda: doc.paste())
# Or a callable instance with state:
class MacroCommand:
    def __init__(self, commands):
        self.commands = list(commands)
    def __call__(self):
        for c in self.commands:
            c()
```

## General Principle
> "16 of 23 GoF patterns have qualitatively simpler implementations in dynamic languages." — Peter Norvig

Patterns that exist purely to pass or store behaviour as an object are **artefacts of languages without first-class functions**. In Python, look for patterns where the participant class has a single method with a generic name (`execute`, `run`, `do_it`, `discount`). These are candidates for replacement with plain callables.

## When Class-Based Patterns Still Apply
- When the strategy/command must carry significant mutable state
- When multiple methods are needed (not just one)
- When a richer protocol (cancellation, undo, priority) is required
- When type checking / introspection on the strategy object is important

## Strategy selection is domain policy

Replacing a class with a function simplifies representation; it does not decide whether promotions stack, how ties are handled, or which discounts are valid. Make that policy explicit and test it separately. Use decimal arithmetic or integer minor units when exact monetary rules matter.

Explicit registries avoid accidentally discovering helper functions as strategies. Registration is an import-time side effect for module-level definitions, so plugin loading order matters. Handle an empty registry deliberately with `max(..., default=...)`.

A command can be a bound method directly, such as `doc.paste`. Closures and `partial` attach arguments. If commands require undo, persistence, or audit metadata, a richer object often makes those requirements clearer. A macro that runs several commands is not automatically atomic; earlier commands remain applied if a later one fails.

## Order promotions and command composition

The book's order model includes customer fidelity and line items. Its strategies apply a 5% fidelity discount at 1,000 points, a 10% discount to qualifying line items with quantity at least 20, and a 7% order discount for at least 10 distinct products. `best_promo` selects the largest discount; it does not stack them. The smaller standalone example below uses different eligibility rules to isolate the callable strategy interface.

Discovery through `globals()` couples registration to naming conventions; inspecting a separate promotions module couples it to module contents. The registration decorator makes participation explicit and returns the original function so it remains independently callable. A `MacroCommand` simply retains callables and invokes them in order; transactionality and undo require additional policy.

### Focused example: the three source promotion policies

This compact adaptation keeps the book's eligibility rules and discounts, while using dataclasses to shorten the order model.

```python
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class Item:
    product: str
    quantity: int
    price: Decimal

    def total(self):
        return self.price * self.quantity

@dataclass(frozen=True)
class Order:
    fidelity: int
    cart: tuple[Item, ...]

    def total(self):
        return sum((item.total() for item in self.cart), Decimal('0'))

def fidelity_promo(order):
    return order.total() * Decimal('.05') if order.fidelity >= 1000 else Decimal('0')

def bulk_promo(order):
    return sum((item.total() * Decimal('.10') for item in order.cart
                if item.quantity >= 20), Decimal('0'))

def large_order_promo(order):
    distinct = {item.product for item in order.cart}
    return order.total() * Decimal('.07') if len(distinct) >= 10 else Decimal('0')

def best_promo(order):
    return max(promo(order) for promo in
               (fidelity_promo, bulk_promo, large_order_promo))

bulk = Order(1000, (Item('banana', 20, Decimal('1')),))
assert fidelity_promo(bulk) == Decimal('1')
assert bulk_promo(bulk) == best_promo(bulk) == Decimal('2')
varied = Order(0, tuple(Item(str(n), 1, Decimal('10')) for n in range(10)))
assert large_order_promo(varied) == Decimal('7')
```

The order knows the shared data model; promotion functions know individual eligibility policies; the selector knows the combination rule. None needs a subclass for each policy. A macro command similarly composes a sequence of callables, but it needs a separate model if undo or atomic execution becomes a requirement.

Source: pp. 342–357.

## Worked example (standalone)

```python
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class Order:
    subtotal: Decimal
    loyal: bool = False

Promotion = Callable[[Order], Decimal]

def loyalty(order: Order) -> Decimal:
    return order.subtotal * Decimal('0.05') if order.loyal else Decimal('0')

def large_order(order: Order) -> Decimal:
    return Decimal('10') if order.subtotal >= Decimal('100') else Decimal('0')

def due(order: Order, promotions: list[Promotion]) -> Decimal:
    discount = max((promo(order) for promo in promotions), default=Decimal('0'))
    if not Decimal('0') <= discount <= order.subtotal:
        raise ValueError('invalid discount')
    return order.subtotal - discount

order = Order(Decimal('200'), loyal=True)
assert due(order, [loyalty, large_order]) == Decimal('190')
assert due(order, []) == Decimal('200')
```

This selects the largest discount instead of stacking discounts. Currency quantization and rounding rules are omitted and must be chosen for a real billing system.

## Practice and self-check

1. Predict: does the order above receive a total discount of 10 or 20?
2. Implement: add a flat discount strategy and test both eligible and ineligible orders without modifying `due`.
3. Decide: when would an undoable command deserve a class instead of a plain callback?

<details>
<summary>Answer cues</summary>

1. 10; the selection policy uses `max`, not `sum`.
2. Define another `Order -> Decimal` function and pass it in the registry.
3. When it must retain before-state, expose `execute` and `undo`, or carry metadata with its action.

</details>

Related: [callables](chapter-07-functions-as-first-class-objects-summary.md), [registration decorators](chapter-09-decorators-and-closures-summary.md). Reference: [decimal arithmetic](https://docs.python.org/3/library/decimal.html).

## Closing Thoughts
This chapter illustrates a broader theme: Python's dynamism makes some OO machinery unnecessary. The right question is not "which pattern fits?" but "what is the simplest representation of this behaviour?" Often a function is simpler than a class. The refactored Strategy and Command examples demonstrate the power of treating functions as values rather than wrapping them in objects.
