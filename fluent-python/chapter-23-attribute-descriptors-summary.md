# Chapter 23 – Attribute Descriptors

## Core Idea
A **descriptor** is a class that defines `__get__`, `__set__`, or `__delete__` and is assigned to a **class attribute**. Descriptors power properties, methods, class methods, static methods, and `__slots__` — they are the underlying machinery of Python's attribute access protocol.

## What a Descriptor Is
```python
class Validator:
    def __set_name__(self, owner, name):   # called when class is created
        self.storage_name = name

    def __get__(self, instance, owner):
        if instance is None:
            return self             # accessed from class, return descriptor
        return instance.__dict__.get(self.storage_name, 0)

    def __set__(self, instance, value):
        if value <= 0:
            raise ValueError(f'{self.storage_name} must be > 0')
        instance.__dict__[self.storage_name] = value

class LineItem:
    quantity = Validator()    # descriptor instance assigned as class attribute
    price = Validator()

item = LineItem()
item.quantity = 5    # triggers Validator.__set__
item.quantity        # triggers Validator.__get__
```

## Overriding vs Non-Overriding Descriptors

| Type | Methods | Behaviour |
|---|---|---|
| **Overriding** (data descriptor) | `__get__` + `__set__` (or `__delete__`) | Class-level descriptor takes priority over instance `__dict__` |
| **Overriding without `__get__`** | `__set__` only | Class-level for writes; instance `__dict__` for reads |
| **Non-overriding** | `__get__` only | Instance `__dict__` takes priority; instance attribute shadows it |

```python
# Non-overriding: instance attribute CAN shadow the descriptor
class NonOverride:
    def __get__(self, instance, owner):
        return 'descriptor'

class C:
    x = NonOverride()

obj = C()
obj.x         # 'descriptor'  — calls __get__
obj.x = 7     # sets instance __dict__['x'] = 7
obj.x         # 7             — instance attr shadows descriptor
```

## Methods Are Descriptors
Regular functions are non-overriding descriptors. `obj.method` triggers `function.__get__(obj, type(obj))`, which returns a **bound method** that prepends `obj` as the first argument:
```python
class C:
    def spam(self):
        pass

C.spam             # <function C.spam at ...>
C().spam           # <bound method C.spam of <C object>>
C.spam.__get__(C(), C)  # same as C().spam
```
This is why methods work: the function descriptor binds `self` automatically.

## `__set_name__`
Called by `type.__new__` during class creation — lets descriptors know their attribute name without manual configuration:
```python
class Validated:
    def __set_name__(self, owner, name):
        self.public_name = name
        self.private_name = '_' + name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return getattr(obj, self.private_name, None)

    def __set__(self, obj, value):
        setattr(obj, self.private_name, self.validate(value))

    def validate(self, value): ...
```

## Descriptor Usage Tips
1. **Validation descriptors**: use `__set__` only — store validated value directly in instance `__dict__` for fast reads
2. **Caching descriptors**: use `__get__` only (non-overriding) — cache by setting same-name attribute on instance, which then shadows the descriptor
3. **Read-only descriptors**: implement both `__get__` AND `__set__` (raise `AttributeError` in `__set__`)
4. **Don't shadow non-special methods**: functions and methods are non-overriding; `obj.method = 7` will shadow the method for that instance

## `functools.cached_property` Is a Non-Overriding Descriptor
It implements `__get__` only. On first access it computes the value, stores it in the instance `__dict__`, and subsequent accesses hit `__dict__` directly — without calling `__get__` again.

## Attribute lookup precedence

For ordinary instance reads with the default `object.__getattribute__`, the simplified order is:

1. A data descriptor found on the class MRO, if it defines `__get__`.
2. The instance dictionary.
3. A non-data descriptor or other class attribute found on the MRO.
4. `__getattr__`, if normal lookup raises `AttributeError`.

Descriptor methods are found on the descriptor's type. Putting a descriptor in an instance dictionary does not activate descriptor behavior. A property remains a data descriptor even without a setter: assignment invokes its rejecting setter machinery rather than silently shadowing it.

A descriptor is shared across all owner instances. Store each instance's value on the instance, not on `self` inside the descriptor, unless sharing is intentional. `__set_name__` runs automatically for attributes in the class namespace during creation; attaching a descriptor later requires calling it manually. Reusing one name-aware descriptor under several names can overwrite its stored name.

## A reusable validation hierarchy and managed attribute deletion

The `LineItem` progression starts with explicit storage names, automates naming through `__set_name__`, then separates storage from validation. An abstract `Validated` descriptor implements assignment by calling `validate` before storing. `Quantity` requires a positive value; `NonBlank` strips whitespace and rejects an empty string. Validation may therefore transform the accepted value rather than merely approve it.

A descriptor implementing `__set__` but no `__get__` still intercepts assignment; normal reads can come from the instance dictionary. Descriptor status alone does not define every read behavior. Conversely, replacing the descriptor attribute on the owning class replaces the descriptor itself—instance-level validation does not police class mutations.

Functions bind through `__get__`: the resulting bound method carries `__self__` and `__func__`. Read-only properties still reject assignment because their descriptor type provides assignment handling. A descriptor may also implement `__delete__` and expose a meaningful docstring; managed deletion and documentation are part of the public attribute contract.

### Focused example: separate descriptor storage from validation rules

The common descriptor owns naming and access. Subclasses implement validation, which may return a transformed value before it is stored.

```python
from abc import ABC, abstractmethod

class Validated(ABC):
    def __set_name__(self, owner, name):
        self.storage_name = '_' + name

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.storage_name)

    def __set__(self, instance, value):
        accepted = self.validate(value)
        setattr(instance, self.storage_name, accepted)

    @abstractmethod
    def validate(self, value):
        pass

class Quantity(Validated):
    def validate(self, value):
        if value <= 0:
            raise ValueError('quantity must be positive')
        return value

class NonBlank(Validated):
    def validate(self, value):
        value = value.strip()
        if not value:
            raise ValueError('text must not be blank')
        return value

class LineItem:
    description = NonBlank()
    weight = Quantity()
    price = Quantity()

    def __init__(self, description, weight, price):
        self.description, self.weight, self.price = description, weight, price

item = LineItem('  Brazil nuts  ', 2, 10)
assert item.description == 'Brazil nuts'
try:
    item.weight = -1
except ValueError:
    pass
else:
    raise AssertionError('negative quantity accepted')
assert item.weight == 2
assert LineItem.weight is LineItem.__dict__['weight']
```

Validation happens before storage, so a rejected assignment preserves the old value. Returning the descriptor on class access supports introspection. These simple validators follow the teaching progression; production numeric rules must additionally address booleans, NaN, infinities, and accepted types. They do not prohibit direct writes to private storage or replacement of the descriptor on the class.

Source: pp. 880–892 and 892–903.

## Worked example (standalone)

```python
class Positive:
    def __set_name__(self, owner, name):
        self.name = name
        self.storage = '_' + name

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.storage)

    def __set__(self, instance, value):
        if value <= 0:
            raise ValueError(f'{self.name} must be positive')
        setattr(instance, self.storage, value)

class Item:
    quantity = Positive()

    def __init__(self, quantity):
        self.quantity = quantity

first, second = Item(2), Item(5)
first.__dict__['quantity'] = 999
assert first.quantity == 2    # data descriptor beats same-name instance entry
assert second.quantity == 5   # per-instance storage
assert isinstance(Item.quantity, Positive)
try:
    first.quantity = 0
except ValueError:
    pass
else:
    raise AssertionError('invalid assignment must fail')
assert first.quantity == 2
```

Validation rejects the new value before touching existing state. This deliberately demonstrates the positive-number protocol only; production numeric validation also needs a policy for booleans, non-numeric values, infinities, and NaN.

## Practice and self-check

1. Predict: if a descriptor stores `self.value`, what happens when two owner instances assign different values?
2. Implement: add `__delete__` with an explicit deletion policy and test class access plus instance access.
3. Decide: property or descriptor when the same validation is needed on ten fields across several classes?

<details>
<summary>Answer cues</summary>

1. They overwrite shared descriptor state and observe the same value.
2. Delete the private storage or reject with `AttributeError`; define what an unset read does.
3. A reusable descriptor avoids repeating setter logic; one simple field is often clearer as a property.

</details>

Related: [properties](chapter-22-dynamic-attributes-properties-summary.md), [class creation order](chapter-24-class-metaprogramming-summary.md). Reference: [descriptor HOWTO](https://docs.python.org/3/howto/descriptor.html).

## Closing Thoughts
Descriptors are the unified mechanism behind properties, functions, class methods, static methods, and `__slots__`. Understanding them demystifies Python's attribute lookup. The key practical guideline: use overriding descriptors (data descriptors) for validation, use non-overriding descriptors for computed or cached attributes, and always implement both `__get__` and `__set__` for read-only attributes to prevent silent shadowing.
