# Chapter 9 – Decorators and Closures

## Core Idea
Decorators are callable objects that replace a function with another function (or class). Understanding how they work requires understanding **when Python executes decorators**, **variable scoping**, and **closures** — concepts that are also the foundation of callbacks and functional-style programming.

## Decorators 101
```python
@decorate
def func():
    ...
# Equivalent to:
func = decorate(func)
```
A decorator is applied when its function definition executes, commonly during module import. A nested decorated definition is recreated and decorated each time execution reaches it. The wrapper, if any, runs when the resulting callable is called.

## Import Time vs Runtime
- **Import time**: the module body executes, function bodies are compiled, decorators are applied
- **Runtime**: when a function is actually called

```python
registry = []

def register(func):    # registration decorator — side effect only
    registry.append(func)
    return func        # returns function unchanged

@register
def f1(): pass
@register
def f2(): pass

# After import: registry == [f1, f2]
```

## Variable Scope Rules (LEGB)
Python resolves names in: **L**ocal → **E**nclosing → **G**lobal → **B**uilt-in

```python
b = 6
def f(a):
    print(a)
    print(b)   # reads global b
    b = 9      # MAKES b local to f — now print(b) above raises UnboundLocalError!
```
The `global` declaration makes a name always refer to the module-level variable. `nonlocal` refers to the nearest enclosing scope's variable.

## Closures
A closure is a function that retains bindings from an **enclosing scope** that has already finished executing:
```python
def make_averager():
    series = []

    def averager(new_value):
        series.append(new_value)   # series is a free variable
        return sum(series) / len(series)

    return averager

avg = make_averager()
avg(10)  # 10.0
avg(11)  # 10.5
avg(12)  # 11.0
```

## `nonlocal`
Required when you need to **rebind** (not just mutate) a free variable:
```python
def make_averager():
    count = 0
    total = 0.0

    def averager(new_value):
        nonlocal count, total   # rebind, not just read
        count += 1
        total += new_value
        return total / count

    return averager
```

## Implementing a Simple Decorator
```python
import functools, time

def clock(func):
    @functools.wraps(func)        # preserves __name__, __doc__, etc.
    def clocked(*args, **kwargs):
        t0 = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - t0
        print(f'{func.__name__}({args}) → {result!r} [{elapsed:.8f}s]')
        return result
    return clocked
```

## Standard Library Decorators
### `functools.cache` / `functools.lru_cache`
```python
@functools.cache                    # unbounded memoisation (3.9+)
def fibonacci(n):
    return n if n < 2 else fibonacci(n-1) + fibonacci(n-2)

@functools.lru_cache(maxsize=128)   # bounded LRU cache
def expensive(x): ...
```

### `functools.singledispatch`
Overload a function based on the **type of the first argument**:
```python
from functools import singledispatch

@singledispatch
def process(obj):
    raise NotImplementedError

@process.register(int)
def _(obj):
    return f'integer {obj}'

@process.register(str)
def _(obj):
    return f'string {obj}'
```

## Parameterised Decorators
A decorator with parameters requires three levels of nesting:
```python
def clock(fmt='[{elapsed:.8f}s] {name}({args}) → {result}'):
    def decorate(func):
        @functools.wraps(func)
        def clocked(*_args):
            t0 = time.perf_counter()
            _result = func(*_args)
            elapsed = time.perf_counter() - t0
            name = func.__name__
            args = ', '.join(repr(a) for a in _args)
            print(fmt.format(elapsed=elapsed, name=name, args=args, result=_result))
            return _result
        return clocked
    return decorate

@clock(fmt='{name}: {elapsed:.2f}s')
def my_func(): ...
```

Alternatively, implement a class with `__init__` (stores parameters) and `__call__` (wraps the function).

## Late binding, stacking, and cache limits

Closures retain bindings rather than snapshots of values. Callbacks created in a loop can therefore all see the loop variable's final value. Bind the current value with a default argument or `partial` when each callback should retain a separate choice.

Stacked decorators apply from the inside out: `@outer` above `@inner` means `f = outer(inner(f))`. For transparent wrappers, `functools.wraps` preserves metadata and adds `__wrapped__`, allowing introspection tools to find the original function. Registration decorators that return the function unchanged need no wrapper.

Memoization requires hashable arguments and retains references to arguments and results. Avoid caching functions whose result depends on untracked mutable state or whose side effects must happen on every call. Thread-safe cache bookkeeping does not guarantee a miss is computed exactly once. Do not cache coroutine objects with ordinary `cache`; a coroutine cannot be awaited repeatedly.

## Class-based decorators and type-directed dispatch

The class-based `clock` decorator stores configuration in an instance and uses its `__call__` to receive the decorated function and return a wrapper. This is the same two-stage lifecycle as a decorator factory: configure first, decorate second, execute the wrapped function later.

The `htmlize` generic function dispatches on its first argument's runtime type. Registrations for ABCs, such as `numbers.Integral` or `collections.abc.Sequence`, can cover multiple implementations. A `bool` registration can override the broader integral behavior. Registered functions can themselves be called normally; `singledispatch` is not dispatch over all arguments or a runtime equivalent of `typing.overload`.

### Focused example: configuration, decoration, and invocation are separate phases

A decorator instance stores configuration; the wrapper closure retains the decorated function. This follows the lifecycle of the class-based clock without making timing assertions.

```python
from functools import wraps

class Trace:
    def __init__(self, events, label):
        self.events = events
        self.label = label
        events.append(('configure', label))

    def __call__(self, func):
        self.events.append(('decorate', func.__name__))

        @wraps(func)
        def wrapper(*args, **kwargs):
            self.events.append(('call', self.label))
            return func(*args, **kwargs)
        return wrapper

events = []

@Trace(events, 'sum')
def add(a, b):
    return a + b

assert events == [('configure', 'sum'), ('decorate', 'add')]
assert add(2, 3) == 5
assert events[-1] == ('call', 'sum')
assert add.__name__ == 'add'
assert add.__wrapped__(3, 4) == 7
```

This decorator creates a normal function wrapper, so ordinary method binding is preserved if it decorates a method. Returning a callable object instead requires considering the descriptor protocol. The generic `htmlize` uses a different axis: dispatch selection happens on each call, based on the first argument's type, not during decoration.

Source: single dispatch, pp. 324–329; class-based clock, pp. 335–336.

## Worked example (standalone)

```python
from functools import lru_cache, wraps

callbacks = [lambda: n for n in range(3)]
assert [callback() for callback in callbacks] == [2, 2, 2]
bound_callbacks = [lambda n=n: n for n in range(3)]
assert [callback() for callback in bound_callbacks] == [0, 1, 2]

def tagged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        return '[' + func(*args, **kwargs) + ']'
    return wrapper

@tagged
@lru_cache(maxsize=4)
def greet(name):
    return f'Hello {name}'

assert greet('Ada') == '[Hello Ada]'
assert greet('Ada') == '[Hello Ada]'
assert greet.__name__ == 'greet'
assert greet.__wrapped__.cache_info().hits == 1
```

Here tagging runs on every call, but the greeting's underlying computation is cached. Reversing decorator order caches the tagged result instead.

## Practice and self-check

1. Predict: what does a loop-created closure read if its free variable is rebound before the callback runs?
2. Implement: make the timing decorator report elapsed time even when the wrapped function raises, without swallowing the exception.
3. Decide: should an HTTP request function be cached solely by URL if authorization or server state can change?

<details>
<summary>Answer cues</summary>

1. The current binding's value at call time.
2. Return from a `try` block and report in `finally`; preserve `*args`, `**kwargs`, and metadata.
3. Not without a defined freshness, identity, and invalidation policy. The URL alone may not identify the response.

</details>

Related: [callable adapters](chapter-07-functions-as-first-class-objects-summary.md), [cached properties](chapter-22-dynamic-attributes-properties-summary.md). Reference: [functools](https://docs.python.org/3/library/functools.html).

## Closing Thoughts
Decorators are concise only because closures exist. The pattern `outer (config) → decorator (func) → wrapper (*args)` appears everywhere in Python frameworks. `functools.wraps` is mandatory in production decorators — without it, debugging becomes hard. Mastering closures and `nonlocal` also unlocks async callbacks, event handlers, and the Strategy pattern.
