# Chapter 6: Metaclasses and attributes

## Core idea
Python lets you intercept attribute access and class creation: properties, descriptors, `__getattr__`, `__init_subclass__`, class decorators, and metaclasses. Frameworks such as Django's ORM and attrs are built on them. Reach for the simplest tool that works, because each step up makes the code harder for the next reader.

## Items summary

### Item 44: Use plain attributes instead of setter and getter methods
- Java-style getters/setters are not Pythonic:
  ```python
  # Bad (Java style)
  r.set_ohms(r.get_ohms() + 1000)

  # Good (Python style)
  r.ohms += 1000
  ```
- Start with simple public attributes: you can always add `@property` later without changing the API
- Python's `@property` means you never need to pre-emptively wrap everything in getters/setters "just in case"

### Item 45: Consider `@property` instead of refactoring attributes
- `@property` adds computed or validated behavior to an attribute access without changing the calling code:
  ```python
  class Battery:
      def __init__(self, capacity):
          self._capacity = capacity
          self._charge = 0

      @property
      def charge_fraction(self):
          return self._charge / self._capacity

      @charge_fraction.setter
      def charge_fraction(self, value):
          if not 0 <= value <= 1:
              raise ValueError("Fraction must be 0..1")
          self._charge = value * self._capacity
  ```
- Ideal for migrating from simple attributes to validated/computed ones with zero caller changes
- Warning: avoid side effects in `@property` getters: they violate the principle of least surprise

### Item 46: Use descriptors for reusable `@property` methods
- `@property` is per-class: can't be shared across multiple attributes or classes
- Descriptors implement `__get__`, `__set__`, `__delete__` and can be reused:
  ```python
  class Validated:
      def __set_name__(self, owner, name):
          self.name = name

      def __get__(self, obj, objtype=None):
          if obj is None:
              return self
          return getattr(obj, f"_{self.name}", None)

      def __set__(self, obj, value):
          if not isinstance(value, (int, float)):
              raise TypeError(f"{self.name} must be numeric")
          setattr(obj, f"_{self.name}", value)

  class Grade:
      score = Validated()
      weight = Validated()
  ```
- Use descriptors when the same validation/logic needs to apply to multiple class attributes

### Item 47: Use `__getattr__`, `__getattribute__`, and `__setattr__` for lazy attributes
- `__getattr__(self, name)`: called only when normal attribute lookup fails: use for lazy loading:
  ```python
  class LazyDB:
      def __getattr__(self, name):
          value = self._load(name)  # load on first access
          setattr(self, name, value)
          return value
  ```
- `__getattribute__(self, name)`: called on every attribute access, including inside its own body, so careless code recurses infinitely
  - Must call `super().__getattribute__(name)` to actually get the value
- `__setattr__(self, name, value)`: called on every attribute assignment: useful for logging, validation, or proxy objects
- Avoid `__getattribute__` unless you truly need to intercept every access

### Item 48: Validate subclasses with `__init_subclass__`
- Classic `__init_subclass__` validates subclass definitions at class creation time, before any instance is created:
  ```python
  class Polygon:
      def __init_subclass__(cls, sides, **kwargs):
          super().__init_subclass__(**kwargs)
          if sides < 3:
              raise ValueError("Polygon needs >= 3 sides")
          cls.sides = sides

  class Triangle(Polygon, sides=3): pass   # OK
  class Line(Polygon, sides=2): pass       # Raises ValueError
  ```
- Prefer `__init_subclass__` over metaclasses for subclass validation: cleaner and composable

### Item 49: Register class existence with `__init_subclass__`
- Use `__init_subclass__` to auto-register subclasses in a global registry: enables plugin patterns:
  ```python
  registry = {}

  class Base:
      def __init_subclass__(cls, **kwargs):
          super().__init_subclass__(**kwargs)
          registry[cls.__name__] = cls

  class Dog(Base): pass
  class Cat(Base): pass

  print(registry)  # {'Dog': <class '__main__.Dog'>, 'Cat': <class '__main__.Cat'>}
  ```
- Eliminates the need for manual registration calls; works automatically on subclass definition
- Useful for serialization, plugin systems, command registries

### Item 50: Annotate class attributes with `__set_name__`
- Descriptors don't know their own attribute name: `__set_name__` tells them:
  ```python
  class Field:
      def __set_name__(self, owner, name):
          self.name = name
          self.internal = f"_{name}"

      def __get__(self, obj, objtype=None):
          return getattr(obj, self.internal, None)

      def __set__(self, obj, value):
          setattr(obj, self.internal, value)

  class Customer:
      first_name = Field()
      last_name = Field()
  ```
- Called automatically when the class is defined; `owner` = the class, `name` = attribute name
- Descriptor-based libraries (ORM column objects, validation fields) use it to learn their attribute names. `dataclasses` works differently: it reads the class's `__annotations__`

### Item 51: Prefer class decorators over metaclasses for composable class extensions
- Metaclasses: powerful but hard to compose (only one metaclass per class); confusing syntax
- Class decorators: just a function that takes a class and returns a modified class, simple and composable:
  ```python
  def add_logging(cls):
      original_init = cls.__init__
      def new_init(self, *args, **kwargs):
          print(f"Creating {cls.__name__}")
          original_init(self, *args, **kwargs)
      cls.__init__ = new_init
      return cls

  @add_logging
  class MyClass:
      def __init__(self, x):
          self.x = x
  ```
- Multiple class decorators can be stacked. A class can have only one metaclass, so combining two libraries that each need their own metaclass requires a third metaclass that inherits from both
- Use class decorators for most class extension needs; reserve metaclasses for framework-level infrastructure

## Key takeaways
- Start with plain attributes; upgrade to `@property` only when needed
- Use descriptors to share property logic across attributes/classes
- Use `__getattr__` for lazy loading; avoid `__getattribute__` unless necessary
- `__init_subclass__` is the modern, composable way to validate/register subclasses
- Prefer class decorators over metaclasses: they're simpler and composable

## How attribute lookup works

`obj.name` is resolved by `type(obj).__getattribute__`, which for normal classes checks, in order:

1. A data descriptor on the class (an object defining `__set__` or `__delete__`, such as a `property`)
2. The instance's `__dict__`
3. A non-data descriptor or plain attribute on the class (functions are non-data descriptors; that is how methods bind `self`)
4. `__getattr__`, if defined, only after all of the above failed

This order explains several behaviors in this chapter: a `property` cannot be shadowed by assigning to the instance, a method can be shadowed by an instance attribute, and `__getattr__` is the safe place for lazy loading because it runs only on a miss.

## Interview questions

1. How does `@property` work under the hood?
   <details><summary>Answer</summary>

   `property` is a data descriptor: a class attribute with `__get__`, `__set__`, and `__delete__` methods. Because data descriptors take precedence over the instance dictionary, `obj.x` calls the getter and `obj.x = v` calls the setter, even if the instance has an `x` in its `__dict__`.

   </details>

2. What is the difference between `__getattr__` and `__getattribute__`?
   <details><summary>Answer</summary>

   `__getattribute__` runs on every attribute access; overriding it is rarely needed and easy to get wrong (any `self.x` inside it recurses). `__getattr__` runs only when normal lookup fails, which makes it suitable for lazy attributes, proxies, and delegation.

   </details>

3. When is a metaclass justified?
   <details><summary>Answer</summary>

   Rarely in application code. `__init_subclass__` covers subclass validation and registration, class decorators cover most class modification, and `__set_name__` gives descriptors their names. Metaclasses remain for frameworks that must control class creation itself, such as ORMs building tables from class definitions or ABCs.

   </details>
