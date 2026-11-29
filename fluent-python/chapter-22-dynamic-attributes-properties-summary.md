# Chapter 22 – Dynamic Attributes and Properties

## Core Idea
Python gives classes fine-grained control over attribute access through `__getattr__`, `__setattr__`, `__getattribute__`, properties, and `__new__`. These mechanisms enable computed attributes, lazy loading, validation, and dynamic data wrangling — all transparently to callers.

## Dynamic Attributes with `__getattr__`
`__getattr__` is called **only when normal lookup fails** (not in `__dict__`, not in class):
```python
class FrozenJSON:
    def __init__(self, mapping):
        self.__data = dict(mapping)

    def __getattr__(self, name):
        try:
            return getattr(self.__data, name)   # delegate to dict methods
        except AttributeError:
            try:
                value = self.__data[name]
            except KeyError:
                raise AttributeError(name) from None
            if isinstance(value, dict):
                return FrozenJSON(value)        # convert nested dicts
            return value
```

### Invalid Attribute Names
JSON keys can be Python keywords or contain special characters. Escape them:
```python
# keyword clash: feed.class → feed.class_
if keyword.iskeyword(name):
    name += '_'
# non-identifier: feed['123abc'] → feed.get('123abc', ...)
```

## Flexible Object Creation with `__new__`
`__new__` is the actual constructor (called before `__init__`); override it to return a different type:
```python
class FrozenJSON:
    def __new__(cls, arg):
        if isinstance(arg, abc.Mapping):
            return super().__new__(cls)
        elif isinstance(arg, abc.MutableSequence):
            return [cls(item) for item in arg]   # return a list, not a FrozenJSON
        else:
            return arg
```

## Properties for Computed Attributes
```python
class Event:
    def __init__(self, record):
        self.__dict__.update(record)

    @property
    def venue(self):
        key = f'venue.{self.venue_serial}'
        return self.__class__.fetch(key)    # lazy load linked record
```

### Caching with `functools.cached_property`
```python
class Circle:
    def __init__(self, radius):
        self.radius = radius

    @functools.cached_property
    def area(self):
        return math.pi * self.radius ** 2
```
**Caveat**: `cached_property` stores the result in the instance `__dict__`, so it needs a writable one: it raises `TypeError` on a `__slots__` class without `__dict__`, and it can't be used on metaclasses (a class's `__dict__` is a read-only proxy). The value goes stale if `radius` changes; invalidate it with `del c.area`.

### Anti-pattern: `@property` + `@functools.cache`
```python
class Circle:
    @property
    @functools.cache
    def area(self):
        return math.pi * self.radius ** 2
```
Use this cautiously on methods. The wrapper's cache retains each cached `self` until eviction or `cache_clear()` (flake8-bugbear B019), and instances must be hashable. There is no built-in per-instance invalidation; clearing this shared cache removes all entries.

## Validation with Properties
```python
class LineItem:
    def __init__(self, product, quantity, price):
        self.quantity = quantity   # triggers setter
        self.price = price

    @property
    def quantity(self):
        return self.__quantity

    @quantity.setter
    def quantity(self, value):
        if value <= 0:
            raise ValueError('quantity must be > 0')
        self.__quantity = value
```

## Property Factory (for DRY validation)
```python
def quantity(storage_name):
    def qty_getter(instance):
        return instance.__dict__[storage_name]

    def qty_setter(instance, value):
        if value > 0:
            instance.__dict__[storage_name] = value
        else:
            raise ValueError('value must be > 0')

    return property(qty_getter, qty_setter)

class LineItem:
    weight = quantity('weight')   # class-level property
    price = quantity('price')
```
Don't name an attribute after the factory: `quantity = quantity('quantity')` rebinds `quantity` inside the class body, so the next line would call a `property` object (`TypeError`).

## `__getattribute__` vs `__getattr__`
| Method | When called |
|---|---|
| `__getattribute__` | **Every** attribute access (including existing ones); override with care |
| `__getattr__` | Only when normal lookup fails; the safer hook |

## Attribute Handling Summary
| Function | Effect |
|---|---|
| `getattr(obj, name, default)` | Get attribute; calls `__getattribute__` then `__getattr__` |
| `setattr(obj, name, value)` | Set attribute; calls `__setattr__` |
| `delattr(obj, name)` | Delete attribute; calls `__delattr__` |
| `hasattr(obj, name)` | Returns `True` if `getattr` would succeed |
| `vars(obj)` | Returns `obj.__dict__` |
| `dir(obj)` | Best-effort discoverable names; dynamic attributes may need `__dir__` |

## Attribute errors are part of the contract

`__getattr__` must raise `AttributeError` for absent attributes. Leaking `KeyError` breaks `getattr(obj, name, default)` and `hasattr`, which only interpret `AttributeError` as absence. `hasattr` can execute property getters and dynamic loading, so it is not necessarily cheap or side-effect-free.

Attribute-style wrappers also need a collision policy: a JSON key named `items` may conflict with the mapping's method, and rewriting `class` to `class_` may collide with an existing key. Keep an explicit mapping API for ambiguous names.

Cached values become ordinary instance attributes. Deleting the cached attribute recomputes it on next access. On Python 3.12+, `cached_property` no longer has its former per-property lock; simultaneous first reads may compute more than once. Keep computations idempotent or add suitable synchronization.

## JSON façades, linked records, and property deletion

`FrozenJSON` presents a JSON-like mapping as attribute-accessible data and recursively wraps nested mappings/lists. Its `__new__` can return a different kind of object for different input shapes; when it returns an object that is not an instance of the requested class, that class's `__init__` is not invoked. The façade does not inherently freeze all nested mutable state. Keyword collisions are translated, but arbitrary strings still require an explicit key-access API.

The schedule example stores records by namespaced serial keys and resolves relationships on demand: an event's venue and speaker serial numbers become linked record objects. A `speakers` property overrides the raw same-name instance attribute and can cache resolved objects separately. `cached_property` instead saves under its own name in `__dict__`, making later ordinary reads bypass the non-data descriptor. It requires an instance dictionary and an invalidation policy.

A property can define `@name.deleter`, and an object can override `__delattr__` for broader deletion policy. Deleting a property calls its deletion behavior, not removal of the property from the class. Property documentation comes from its getter or an explicit `doc` argument. `vars`, `dir`, `getattr`, `setattr`, `delattr`, and `hasattr` expose different views/operations; none is a universal schema or validation API.

### Focused example: a property resolves a raw relationship and caches it

The schedule example's key distinction is between stored identifiers and computed linked objects. A data descriptor can take precedence even when the raw identifier list occupies the same name in the instance dictionary.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Speaker:
    serial: int
    name: str

class Event:
    def __init__(self, speaker_serials, records):
        self.__dict__['speakers'] = list(speaker_serials)
        self.records = records
        self._speaker_cache = None

    @property
    def speakers(self):
        if self._speaker_cache is None:
            self._speaker_cache = tuple(
                self.records[f'speaker.{serial}']
                for serial in self.__dict__['speakers']
            )
        return self._speaker_cache

    @speakers.deleter
    def speakers(self):
        self._speaker_cache = None

records = {'speaker.7': Speaker(7, 'Alice')}
event = Event([7], records)
assert event.__dict__['speakers'] == [7]
assert event.speakers == (Speaker(7, 'Alice'),)
records['speaker.7'] = Speaker(7, 'Alicia')
assert event.speakers[0].name == 'Alice'
del event.speakers
assert event.speakers[0].name == 'Alicia'
```

The property is still on the class after deletion; the deleter invalidates its cached value. This adaptation makes invalidation explicit. A `cached_property` instead stores its result under the public name in `__dict__`, so deleting that entry makes the next access recompute. Choose caching behavior based on whether source records can change, not just whether computation is expensive.

Source: pp. 836–845, 845–857, and 860–873.

## Worked example (standalone)

```python
from functools import cached_property

class Record:
    def __init__(self, data):
        self._data = dict(data)

    def __getattr__(self, name):
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(name) from None

class Circle:
    def __init__(self, radius):
        self.radius = radius

    @cached_property
    def diameter(self):
        return self.radius * 2

record = Record({'name': 'Ada'})
assert record.name == 'Ada'
assert getattr(record, 'missing', 'fallback') == 'fallback'
assert not hasattr(record, 'missing')

circle = Circle(2)
assert circle.diameter == 4
circle.radius = 3
assert circle.diameter == 4   # stale until invalidated
del circle.diameter
assert circle.diameter == 6
```

## Practice and self-check

1. Predict: does `hasattr` suppress `ValueError` raised by a property?
2. Implement: a radius setter that invalidates the cached diameter on every successful update.
3. Decide: should a property hide a network call that can take seconds and fail?

<details>
<summary>Answer cues</summary>

1. No; only `AttributeError` signals absence.
2. Validate, update backing storage, then remove `diameter` with `self.__dict__.pop('diameter', None)`.
3. Usually prefer an explicit method for expensive fallible operations, or document the loading/cache contract clearly.

</details>

Related: [descriptors and lookup precedence](chapter-23-attribute-descriptors-summary.md). Reference: [cached_property](https://docs.python.org/3/library/functools.html#functools.cached_property).

## Closing Thoughts
Dynamic attributes blur the line between data and computation. `__getattr__` is the right hook for most dynamic access — it fires only on misses. Properties are the idiomatic Python way to add validation or computation to attribute access while keeping the calling syntax clean. Property factories reduce repetition when multiple attributes need the same logic. `functools.cached_property` gives lazy computation for free when `__dict__` is available.
