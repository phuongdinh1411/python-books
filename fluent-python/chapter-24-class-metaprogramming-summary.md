# Chapter 24 – Class Metaprogramming

## Core Idea
Python provides multiple tools for **creating or customising classes at runtime**: class factory functions, `type()`, `__init_subclass__`, class decorators, and metaclasses. Each successive tool is more powerful but also more complex — use the simplest one that solves the problem.

## Classes as Objects
Every class has a metaclass, normally `type` or a subclass of it. Classes have attributes (`__name__`, `__bases__`, `__dict__`, `__mro__`) and can be inspected and modified at runtime.

```python
MyClass.__bases__      # (BaseClass,)
MyClass.__mro__        # (MyClass, BaseClass, object)
MyClass.__dict__       # class namespace
```

## `type`: The Built-In Class Factory
```python
# type(name, bases, dict) creates a new class
MyClass = type('MyClass', (Base,), {'x': 42, 'hello': lambda self: 'Hello'})
```
This is equivalent to:
```python
class MyClass(Base):
    x = 42
    def hello(self): return 'Hello'
```

## Class Factory Functions
Use when many similar classes need to be generated programmatically:
```python
def record_factory(cls_name, field_names):
    field_names = field_names.replace(',', ' ').split()
    cls_attrs = {}
    def __init__(self, *args, **kwargs):
        ...
    cls_attrs['__init__'] = __init__
    return type(cls_name, (object,), cls_attrs)

Dog = record_factory('Dog', 'name weight')
```

## `__init_subclass__`
Runs in the **superclass** whenever a subclass is created — a lightweight hook to validate or register subclasses without metaclasses:
```python
class Checked:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.field_names = tuple(name for name, val in cls.__dict__.items()
                                if isinstance(val, Field))
        # __set_name__ has already run for descriptors in this namespace
```

## Class Decorators
Apply arbitrary transformations to a class after it is created:
```python
def validate_fields(cls):
    cls.field_names = tuple(name for name, val in cls.__dict__.items()
                            if isinstance(val, Field))
    return cls

@validate_fields
class Movie:
    title = NonBlank()
    year = Validated()
```
Class decorators are simpler than metaclasses for most customisation needs.

## Import Time vs Runtime
```python
# A class body executes at import time (during class definition)
# A function body executes at call time

class C:
    print('class body runs at import time')

    def method(self):
        print('method body runs at call time')
```
Understanding this ordering is critical when debugging decorators, metaclasses, and descriptor `__set_name__` calls.

## Metaclasses
A metaclass is a class whose instances are classes. `type` is the default metaclass:
```python
class Meta(type):
    def __new__(mcs, name, bases, namespace):
        print(f'Creating class {name}')
        cls = super().__new__(mcs, name, bases, namespace)
        return cls

    def __init__(cls, name, bases, namespace):
        super().__init__(name, bases, namespace)

class MyClass(metaclass=Meta):
    pass
```

### Metaclass `__prepare__`
Returns the mapping used as the class namespace — enables ordered or custom namespaces before the class body executes:
```python
class OrderedMeta(type):
    @classmethod
    def __prepare__(mcs, name, bases):
        return collections.OrderedDict()
```

## When to Use Each Tool

| Tool | Use when |
|---|---|
| Class factory (`type()`) | Generate a series of similar classes at runtime |
| `__init_subclass__` | Validate or configure subclasses; register plugin classes |
| Class decorator | Transform a single class at definition time |
| Metaclass | Customise every class in a hierarchy; need `__prepare__` |

**Guideline**: prefer `__init_subclass__` and class decorators over metaclasses — they are easier to read, debug, and combine.

## Metaclasses in the Real World
- `abc.ABCMeta` — powers Abstract Base Classes
- Django `ModelBase` — registers model classes and builds ORM machinery
- SQLAlchemy `DeclarativeMeta` — maps Python classes to database tables
- Python 3.6 introduced `__init_subclass__` and `__set_name__`; Python 3.7 introduced `dataclasses`, replacing many older metaclass patterns

## Class creation order and inherited policies

The simplified order is: select the metaclass, call `__prepare__`, execute the class body, create the class through the metaclass, call descriptor `__set_name__` and the parent's `__init_subclass__` during `type.__new__`, finish metaclass initialization, then apply class decorators. Finally the decorated result is bound to the class name.

This means a subclass hook cannot see transformations applied by that subclass's later class decorators. Hooks are implicitly class methods, so an explicit `@classmethod` is unnecessary. Consume hook-specific keywords and forward the rest cooperatively with `super()`.

Class bodies run whenever the definition is executed, including inside a function. Import-time execution is only the common module-level case. Ordinary dictionaries already preserve insertion order; use `__prepare__` for a custom namespace policy, not merely to get ordered fields. Metaclasses also risk conflicts when combining bases with incompatible metaclasses.

## Annotation-driven fields, pre-creation slots, and prepared namespaces

`record_factory` demonstrates dynamically supplying slots, initialization, iteration, and representation to a generated record class. The more substantial `Checked` examples turn annotated attributes into `Field` descriptors. Each field's callable constructor both supplies a default when omitted and converts supplied values. This is constructor-based conversion, not general typing-spec validation: nested generic parameters are not comprehensively checked, and converting `int(3.9)` is not the same as verifying an integer input.

The first `Checked` uses `__init_subclass__` to inspect the created subclass and install fields. It needs explicit `__setattr__` handling to reject undeclared attributes. The decorator version installs corresponding methods on an explicitly decorated class without requiring the `Checked` base. Both run too late to configure slots on that same existing class; a decorator can create a replacement class, as modern builders sometimes do.

`MetaBunch.__new__` extracts declared defaults, creates slots and initializer/repr closures, and hands the revised namespace to `type.__new__`. It keeps defaults outside the slot names and omits default-valued fields from the representation. It is an example of transforming a namespace before the class exists.

`CheckedMeta.__new__` likewise examines the incoming `__annotations__`, installs descriptors, and supplies private storage slots **before** `super().__new__`. The final `Checked` has `__slots__ = ()` so its base instances do not contribute a dictionary and the metaclass skips processing that explicit-slots class. Slot enforcement removes the earlier need for custom `__setattr__`; this final version also removes `__init_subclass__`.

`AutoConstMeta.__prepare__` returns a `WilyDict` namespace whose `__missing__` creates consecutive integer constants. Bare names such as `banana`, `coconut`, and `vanilla` in a subclass body consequently become class attributes with values 0, 1, and 2. Dunder lookups raise `KeyError` so Python can find names such as `__name__` normally instead of consuming a constant number. This combines mapping hooks from Chapter 3 with class construction; it is an illuminating hack, not a substitute for the full `Enum` contract, and can disguise misspelled names.

A class can have only one effective metaclass, which must be compatible with the metaclasses of its bases. Hiding metaclass machinery behind a friendly base helps users, but does not remove those inheritance constraints.

### Focused example: configure storage before constructing a class

This compact `CheckedMeta` adaptation converts concrete annotation types into fields and slots. It also includes the prepared-namespace constant mechanism, showing the earlier and later class-creation customization points side by side.

```python
class Field:
    def __init__(self, name, constructor):
        self.storage_name = '_' + name
        self.constructor = constructor

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.storage_name)

    def __set__(self, instance, value):
        try:
            converted = self.constructor() if value is ... else self.constructor(value)
        except (TypeError, ValueError) as exc:
            raise TypeError(f'invalid value for {self.storage_name}') from exc
        setattr(instance, self.storage_name, converted)

class CheckedMeta(type):
    def __new__(meta, name, bases, namespace):
        if '__slots__' not in namespace:
            slots = []
            annotations = namespace.get('__annotations__', {})
            for field_name, constructor in annotations.items():
                field = Field(field_name, constructor)
                namespace[field_name] = field
                slots.append(field.storage_name)
            namespace['__slots__'] = slots
            namespace['_field_names'] = tuple(annotations)
        return super().__new__(meta, name, bases, namespace)

class Checked(metaclass=CheckedMeta):
    __slots__ = ()

    def __init__(self, **kwargs):
        if set(kwargs) - set(self._field_names):
            raise AttributeError('unknown field')
        for name in self._field_names:
            setattr(self, name, kwargs.get(name, ...))

class Movie(Checked):
    title: str
    year: int

movie = Movie(title='Life of Brian', year='1979')
assert movie.year == 1979
assert Movie(title='Untitled').year == 0
assert not hasattr(movie, '__dict__')
try:
    movie.rating = 5
except AttributeError:
    pass
else:
    raise AssertionError('undeclared attribute accepted')

class WilyDict(dict):
    def __init__(self):
        super().__init__()
        self.next_value = 0

    def __missing__(self, name):
        if name.startswith('__') and name.endswith('__'):
            raise KeyError(name)
        self[name] = value = self.next_value
        self.next_value += 1
        return value

class AutoConstMeta(type):
    @classmethod
    def __prepare__(meta, name, bases, **kwargs):
        return WilyDict()

class AutoConst(metaclass=AutoConstMeta):
    pass

class Flavor(AutoConst):
    banana
    coconut
    vanilla

assert (Flavor.banana, Flavor.coconut, Flavor.vanilla) == (0, 1, 2)
```

`__prepare__` controls the namespace while the body executes; metaclass `__new__` transforms that completed namespace before `type.__new__` creates slot descriptors. The field example deliberately requires actual callable annotations: postponed strings, unions, generic containers, inherited field merging, and `ClassVar` need additional handling. Constructor conversion can be lossy and is not general type validation. The constant namespace demonstrates a mechanism, but its implicit name creation can conceal typos and lacks `Enum` semantics.

Source: pp. 911–925, 931–947, and 947–952, especially `CheckedMeta`, pp. 945–946, and `AutoConst`, pp. 950–951. These compact adaptations are not full implementations of the book's builders.

## Worked example (standalone)

```python
log = []

class Field:
    def __set_name__(self, owner, name):
        self.name = name
        log.append(('field', name))

class Plugin:
    registry = {}

    def __init_subclass__(cls, *, key, **kwargs):
        super().__init_subclass__(**kwargs)
        if key in cls.registry:
            raise ValueError(f'duplicate plugin key: {key}')
        cls.registry[key] = cls
        log.append(('hook', cls.__name__))

def mark(cls):
    log.append(('decorator', cls.__name__))
    cls.marked = True
    return cls

@mark
class CSVPlugin(Plugin, key='csv'):
    log.append(('body', 'CSVPlugin'))
    delimiter = Field()

assert log == [('body', 'CSVPlugin'), ('field', 'delimiter'),
               ('hook', 'CSVPlugin'), ('decorator', 'CSVPlugin')]
assert Plugin.registry['csv'] is CSVPlugin
assert CSVPlugin.marked is True
assert CSVPlugin.delimiter.name == 'delimiter'
```

The descriptor here records its name only; it intentionally defines no attribute interception. The registry holds strong references to classes and is populated only when plugin definitions execute.

## Practice and self-check

1. Predict: can `__init_subclass__` read an attribute added only by `@mark` to that same subclass?
2. Implement: create a second plugin and reject duplicate keys; test both class creation and registry contents.
3. Decide: which tool is needed to intercept every assignment made inside a class body?

<details>
<summary>Answer cues</summary>

1. No, not from that later decoration; the hook runs first.
2. Define a second keyed subclass, then attempt a duplicate and assert the original registry entry remains.
3. A metaclass with `__prepare__` returning a custom mapping; decorators and subclass hooks run after the body.

</details>

Related: [descriptor naming](chapter-23-attribute-descriptors-summary.md), [cooperative inheritance](chapter-14-inheritance-summary.md). Reference: [customizing class creation](https://docs.python.org/3/reference/datamodel.html#customizing-class-creation).

## Closing Thoughts
Metaclasses are a stable, powerful feature — but they are rarely the right first choice. `__init_subclass__` handles most "hook into subclass creation" needs without the metaclass protocol overhead. Class decorators handle "transform this class" needs. Reserve metaclasses for framework-level machinery that must apply to an entire class hierarchy transparently. The chapter culminates Fluent Python: having seen the full data model, you can now understand and extend Python itself.
