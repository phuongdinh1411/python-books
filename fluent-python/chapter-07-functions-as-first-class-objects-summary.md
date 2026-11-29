# Chapter 7 – Functions as First-Class Objects

## Core Idea
Functions in Python are **first-class objects**: they can be assigned to variables, stored in data structures, passed as arguments, and returned from other functions. This enables functional programming patterns and powerful higher-order abstractions.

## Functions Are Objects
```python
def factorial(n):
    return 1 if n < 2 else n * factorial(n - 1)

fact = factorial       # assign to variable
fact(5)                # 120
map(factorial, range(6))  # pass as argument
```
User-defined Python functions expose `__doc__`, `__name__`, `__module__`, `__code__`, `__annotations__`, `__defaults__`, and `__kwdefaults__`. Other callable types need not expose the same attributes.

## Higher-Order Functions
A function that takes a function as argument or returns one. Classic examples: `map`, `filter`, `sorted`.

Modern Pythonic alternatives:
```python
# map + filter → list comprehension or generator expression
list(map(factorial, range(5)))         # traditional
[factorial(n) for n in range(5)]       # Pythonic

list(filter(lambda n: n % 2, range(5)))  # odds
[n for n in range(5) if n % 2]          # clearer

# reduce → sum, any, all, max, min
from functools import reduce
from operator import add
reduce(add, range(5))   # 10; same as sum(range(5))
```

## Anonymous Functions (lambda)
```python
sorted(fruits, key=lambda word: word[::-1])  # sort by reversed spelling
```
Limited to a single expression. For anything complex, use a named function.

## Nine Flavours of Callable
| Kind | Example |
|---|---|
| User-defined function | `def f()` |
| Built-in function | `len`, `open` |
| Built-in method | `dict.get` |
| Instance method | `obj.method` |
| Class | `MyClass()` calls `__new__` then `__init__` |
| Class method | `@classmethod` |
| Static method | `@staticmethod` |
| Generator function | `def f(): yield ...` |
| Callable instance | class with `__call__` |

Test with `callable(obj)`.

## User-Defined Callable Types
Any object with `__call__` behaves like a function:
```python
class BingoCage:
    def __init__(self, items):
        import random
        self._items = list(items)
        random.shuffle(self._items)

    def __call__(self):
        return self._items.pop()
```

## Keyword-Only and Positional-Only Parameters
```python
def f(a, b, *, c):    # c is keyword-only (after *)
    ...

def f(a, b, /, c):    # a and b are positional-only (before /)
    ...
```

## `operator` Module
Replaces lambdas with reusable callables:
```python
from functools import partial
from operator import mul, itemgetter, attrgetter, methodcaller

sorted(data, key=itemgetter('name'))
sorted(data, key=attrgetter('country', 'city'))

upcase = methodcaller('upper')
upcase('hello')   # 'HELLO'

triple = partial(mul, 3)  # see below
```

## `functools.partial`
Freeze some arguments of a function to create a new callable with fewer parameters:
```python
from functools import partial
from operator import mul

triple = partial(mul, 3)
triple(7)   # 21
list(map(triple, range(10)))
```
Also useful to adapt a function to an API requiring a specific signature.

## Inspecting Functions
```python
import inspect
sig = inspect.signature(factorial)
str(sig)            # '(n)'
for name, param in sig.parameters.items():
    print(param.kind, name, param.default)
```
`inspect.Parameter.kind` values: `POSITIONAL_ONLY`, `POSITIONAL_OR_KEYWORD`, `VAR_POSITIONAL`, `KEYWORD_ONLY`, `VAR_KEYWORD`.

## Callable contracts and argument binding

`callable(obj)` tells you whether Python can attempt a call; it does not verify argument compatibility or guarantee the call will succeed. A callable instance is useful when behavior needs state, while a bound method already packages behavior with its owning instance.

`partial` stores references to bound arguments rather than copying them. Bound keyword arguments can be overridden by call-time keywords. Positional-only parameters prevent keyword callers from depending on their names; keyword-only parameters make configuration explicit.

`inspect.signature(...).bind(...)` checks how arguments bind without running the function. This is useful for command routers and dependency injection, though some built-ins and extension callables do not expose inspectable signatures.

## Signature-driven APIs and callable factories

The `tag` example combines a positional name, variadic content, keyword-only options, and arbitrary HTML attributes. It illustrates how a signature can communicate an API's rules before any validation runs. A callable object such as `BingoCage` instead retains shuffled state between calls and delegates `__call__` to its ordinary `pick` method.

`itemgetter(1, 0)` produces a tuple of selected items; dotted names in `attrgetter('address.city')` follow nested attributes. `methodcaller('replace', ' ', '-')` invokes a named method with pre-bound arguments. These helpers are small callable factories, not separate execution models. `partial` retains references to its arguments rather than deep-copying their state.

### Focused example: keyword-only options and frozen arguments

This small `tag` adaptation separates content from options and escapes text. `partial` fixes selected arguments while leaving the remaining call contract available.

```python
from functools import partial
from html import escape
from inspect import signature

def tag(name, *content, class_=None, **attrs):
    if class_ is not None:
        attrs['class'] = class_
    attributes = ''.join(
        f' {key}="{escape(str(value), quote=True)}"'
        for key, value in sorted(attrs.items())
    )
    if content:
        return '\n'.join(
            f'<{name}{attributes}>{escape(str(text))}</{name}>'
            for text in content
        )
    return f'<{name}{attributes} />'

paragraph = partial(tag, 'p', class_='note')
assert paragraph('A & B') == '<p class="note">A &amp; B</p>'
assert tag('img', src='photo.png') == '<img src="photo.png" />'
bound = signature(tag).bind('p', 'hello', class_='note')
assert bound.arguments['content'] == ('hello',)
assert bound.arguments['class_'] == 'note'
```

Binding checks the shape of a call without executing its body. It does not validate HTML attribute names, types, or domain rules. A callable object is preferable when behavior needs evolving state; a partial or closure is often enough when it merely needs retained configuration.

Source: pp. 239–242 and 243–249.

## Worked example (standalone)

```python
from functools import partial
from inspect import signature
from operator import itemgetter

def render(message, /, *, prefix='INFO'):
    return f'{prefix}: {message}'

warning = partial(render, prefix='WARN')
assert warning('low battery') == 'WARN: low battery'
assert warning('offline', prefix='ERROR') == 'ERROR: offline'

bound = signature(render).bind('ready', prefix='DEBUG')
assert bound.arguments == {'message': 'ready', 'prefix': 'DEBUG'}

rows = [{'name': 'Bo', 'score': 9}, {'name': 'Ana', 'score': 9}]
ordered = sorted(rows, key=itemgetter('score', 'name'))
assert [row['name'] for row in ordered] == ['Ana', 'Bo']
```

## Practice and self-check

1. Predict: can `render(message='ready')` bind successfully?
2. Implement: a callable `Counter` whose calls return successive integers. Compare its use with a closure.
3. Decide: use `partial`, a bound method, or a new class to adapt a logger that already has its own state?

<details>
<summary>Answer cues</summary>

1. No; `message` is positional-only.
2. Keep the counter on `self` and increment in `__call__`; a closure uses an enclosing binding and `nonlocal` instead.
3. Start with its bound method; use `partial` for configuration. A new class is useful only if it introduces a meaningful additional contract or lifecycle.

</details>

Related: [closures](chapter-09-decorators-and-closures-summary.md), [function-based strategies](chapter-10-design-patterns-first-class-functions-summary.md). Reference: [functools.partial](https://docs.python.org/3/library/functools.html#functools.partial).

## Closing Thoughts
First-class functions are the foundation of Python's functional capabilities. `map`/`filter`/`reduce` are usually replaced by comprehensions or built-ins, but `operator.itemgetter`, `functools.partial`, and callable objects fill important gaps. Understanding function attributes and `inspect.signature` matters when writing frameworks or decorators.
