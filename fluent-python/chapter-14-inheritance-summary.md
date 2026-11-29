# Chapter 14 – Inheritance: For Better or for Worse

## Core Idea
Inheritance is often overused. Python's `super()` and MRO make multiple inheritance workable, but the best guide is: **favour composition over inheritance**, and use mixins and ABCs rather than deep concrete hierarchies.

## `super()` and the MRO
```python
class C(B):
    def method(self):
        super().method()   # delegates to next in MRO, not necessarily B directly
```
The **Method Resolution Order (MRO)** is computed by the C3 linearisation algorithm:
```python
D.__mro__   # (<class 'D'>, <class 'B'>, <class 'C'>, <class 'A'>, <class 'object'>)
```
Always call `super()` in cooperative multiple inheritance — it forwards the call through the entire MRO chain.

## Subclassing Built-Ins Is Tricky
Python built-ins (list, dict, str) are implemented in C and **do not call overridden methods** from Python subclasses in all situations:
```python
class MyDict(dict):
    def __setitem__(self, key, value):
        super().__setitem__(key, value * 2)

d = MyDict(a=1)   # __init__ calls C code directly, bypasses our __setitem__
d['a']            # 1, not 2!
```
Subclass `UserDict`, `UserList`, `UserString` from `collections` instead — they are implemented in Python and properly delegate.

## Multiple Inheritance and MRO

```python
class A:
    def ping(self): print('A')

class B(A):
    def ping(self): print('B'); super().ping()

class C(A):
    def ping(self): print('C'); super().ping()

class D(B, C):
    def ping(self): print('D'); super().ping()

D().ping()   # D, B, C, A  — follows MRO order
```

## Mixin Classes
A mixin provides methods for reuse without representing an "is-a" relationship:
- Should not be instantiated directly
- Should not have a primary `__init__`
- Typically overrides or adds a few specific methods
- Name conventionally with `Mixin` suffix

```python
class CaseInsensitiveMixin:
    def __contains__(self, key):
        return key.upper() in {k.upper() for k in self}
```

## Real-World Multiple Inheritance
Django generic class-based views use mixins extensively:
- `TemplateResponseMixin` → provides `render_to_response`
- `ContextMixin` → provides `get_context_data`
- `View` → provides `dispatch`
- `TemplateView(TemplateResponseMixin, ContextMixin, View)` → assembles them

Tkinter is a cautionary example: deep mixed hierarchies without clear roles, a class named `Misc` with 100+ methods that all widgets inherit — a design that should be split into focused mixins.

## Guidelines for Coping with Inheritance
1. **Favour composition over inheritance** — consider whether a `has-a` relationship better models reality than `is-a`
2. **Use ABCs for explicit interface contracts** — makes the required protocol visible
3. **Use mixins for code reuse** — keep them small and focused, name them `*Mixin`
4. **Provide aggregate classes** — one class that inherits from multiple ABCs/mixins for user convenience
5. **Only subclass classes designed for subclassing** — check the docs; classes not intended for subclassing often have internal state that breaks
6. **Avoid subclassing concrete classes** — internal state can easily be corrupted when methods are overridden

> "All non-leaf classes should be abstract." — Scott Meyers, *More Effective C++*

## Cooperative initialization

`super()` means the next implementation after the current class in the actual instance's MRO. It is not shorthand for calling a fixed parent. In a diamond, directly calling both parents can run a shared ancestor twice; cooperative `super()` traverses each class once when every participant follows the contract.

Cooperating methods need compatible signatures. For initialization, each mixin can consume its own keyword-only arguments and forward the rest with `**kwargs`; the final call to `object.__init__` must receive none. A class that stops forwarding breaks the chain.

Composition avoids these constraints when two independently useful objects need to collaborate. Built-in subclassing remains appropriate when the documented extension points fit; `UserDict` and `UserList` are often safer for overriding mutation behavior, not mandatory replacements in every case.

## Mapping mixins and real-world inheritance policies

`UpperCaseMixin` normalizes keys before delegating `__setitem__`, `__getitem__`, `get`, and membership checks via `super()`. It must precede the concrete mapping implementation in the MRO so its overrides run. The book combines it with `UserDict` and `Counter`, showing why composition order and each underlying method's behavior need tests.

`ThreadingMixIn` and `ForkingMixIn` customize the concurrency policy of `socketserver` servers. Django generic-view mixins assemble focused capabilities; Tkinter illustrates the maintenance cost of less disciplined hierarchies. ABCs also provide mixin implementations: interface inheritance and code reuse can coexist, but documenting which purpose each base serves makes a hierarchy understandable.

### Focused example: mixin order changes which implementation runs

The mixin normalizes keys, then delegates to the next implementation in the MRO. A Python-level wrapper provides a predictable route for inherited operations to call the overrides.

```python
from collections import UserDict

class UpperCaseMixin:
    def __setitem__(self, key, value):
        return super().__setitem__(key.upper(), value)

    def __getitem__(self, key):
        return super().__getitem__(key.upper())

    def __contains__(self, key):
        return super().__contains__(key.upper())

    def get(self, key, default=None):
        return super().get(key.upper(), default)

class UpperDict(UpperCaseMixin, UserDict):
    pass

class WrongOrder(UserDict, UpperCaseMixin):
    pass

mapping = UpperDict({'name': 'Alice'})
mapping.update(city='Paris')
assert mapping['NAME'] == mapping['name'] == 'Alice'
assert mapping.get('CITY') == 'Paris'
assert 'city' in mapping
assert mapping.data == {'NAME': 'Alice', 'CITY': 'Paris'}
assert UpperDict.__mro__.index(UpperCaseMixin) < UpperDict.__mro__.index(UserDict)
assert 'NAME' not in WrongOrder({'name': 'Alice'}).data
```

This adaptation intentionally assumes string keys. A complete mapping extension must also decide how deletion, `pop`, non-string keys, and serialization behave. Correct behavior for four overridden methods does not prove the full mapping contract. Similar reasoning applies to framework mixins: document the methods they require and the ordering that makes their delegation work.

Source: pp. 500–510 and inheritance guidelines, pp. 510–514.

## Worked example (standalone)

```python
class Root:
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.events = ['root']

class NamedMixin:
    def __init__(self, *, name, **kwargs):
        super().__init__(**kwargs)
        self.name = name
        self.events.append('name')

class TaggedMixin:
    def __init__(self, *, tag, **kwargs):
        super().__init__(**kwargs)
        self.tag = tag
        self.events.append('tag')

class Item(NamedMixin, TaggedMixin, Root):
    pass

item = Item(name='sensor', tag='indoor')
assert item.events == ['root', 'tag', 'name']
assert [cls.__name__ for cls in Item.__mro__] == [
    'Item', 'NamedMixin', 'TaggedMixin', 'Root', 'object']
```

Calls enter in MRO order, but the assignments after `super()` execute while the calls unwind, hence the reverse event order.

## Practice and self-check

1. Predict: what happens if `TaggedMixin.__init__` omits its `super()` call here?
2. Implement: add a `TimestampMixin` consuming a keyword-only timestamp; preserve all existing initialization.
3. Decide: should an HTTP client inherit from a cache or hold a cache object?

<details>
<summary>Answer cues</summary>

1. `Root` does not initialize `events`; subsequent access raises `AttributeError`.
2. Consume the timestamp, forward other keywords, and initialize state after or before forwarding according to dependencies.
3. Usually hold the cache: an HTTP client is not a cache, and composition permits independent replacement/testing.

</details>

Related: [ABCs](chapter-13-interfaces-protocols-abcs-summary.md), [subclass creation hooks](chapter-24-class-metaprogramming-summary.md). Reference: [super](https://docs.python.org/3/library/functions.html#super).

## Closing Thoughts
Python's MRO makes multiple inheritance well-defined, but not necessarily simple. The real question is whether inheritance is the right tool at all. Many frameworks that look like they need deep hierarchies work better with composition and small, well-named mixins. The pitfalls of subclassing C built-ins (`dict`, `list`) are a specific gotcha that trips many developers — use `UserDict`/`UserList` when you need to subclass.
