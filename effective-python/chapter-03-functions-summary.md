# Chapter 3: Functions

## Core idea
Python functions have features many languages lack: closures, variable positional and keyword arguments, keyword-only and positional-only parameters, and decorators. Used well they make call sites clear; used carelessly they cause bugs that are hard to see, such as shared default values and closures that capture the wrong variable.

## Items summary

### Item 19: Never unpack more than three variables when functions return multiple values
- Python allows returning multiple values via implicit tuples: `return min_val, max_val`
- Temptation: return 4, 5, 6 values to avoid creating a class
- Rule: never unpack more than three variables from a return
- Beyond three: create a small class or `dataclass` instead: it names things and prevents ordering mistakes

### Item 20: Prefer raising exceptions to returning `None`
- Returning `None` to signal error is dangerous because `None` is falsy: just like `0`, `""`, `[]`
  ```python
  # Bug trap: an API returning None for failure is easy to confuse with valid 0.0
  result = divide(0, 5)
  if not result:  # wrongly triggers for valid result of 0.0
      print("error")
  ```
- Instead, raise an exception on error conditions:
  ```python
  def divide(a, b):
      if b == 0:
          raise ValueError("Cannot divide by zero")
      return a / b
  ```
- Exceptions propagate if not handled; callers can catch specific errors at a deliberate recovery boundary

### Item 21: Know how closures interact with variable scope
- Inner functions can *read* variables from enclosing scopes (closure)
- But to *assign* to an enclosing scope variable, you need `nonlocal`:
  ```python
  def make_counter():
      count = 0
      def increment():
          nonlocal count  # required to rebind, not just read
          count += 1
          return count
      return increment
  ```
- LEGB rule: Local → Enclosing → Global → Built-in
- `global` for module-level rebinding; `nonlocal` for enclosing function scope
- Avoid `global` and `nonlocal` in complex code: they make reasoning about state hard

### Item 22: Reduce visual noise with variable positional arguments (`*args`)
- `*args` accepts any number of positional arguments:
  ```python
  def log(message, *values):
      print(message, values)
  ```
- Use when a function legitimately takes a variable number of same-type arguments
- Caution: passing a generator to `*args` will exhaust it into memory immediately, problematic for large inputs
- Don't insert a new positional parameter *before* existing `*args`: it may silently consume an argument previously captured there. Parameters *after* `*args` are already keyword-only.

### Item 23: Provide optional behavior with keyword arguments
- Ordinary positional-or-keyword parameters can be passed by keyword: `divide(a=10, b=2)`. Positional-only parameters (see Item 25) cannot.
- Keyword arguments provide self-documenting call sites
- Use default values to make parameters optional:
  ```python
  def flow_rate(weight_diff, time_diff, period=1, units_per_kg=1):
      ...
  ```
- Best practice: add new optional parameters as keyword arguments with defaults, backward compatible

### Item 24: Use `None` and docstrings to specify dynamic default arguments
- Default values are evaluated once, when the `def` statement runs. That breaks dynamic defaults such as the current time, and mutable defaults such as `[]` or `{}`, which every call then shares:
  ```python
  def log(message, when=datetime.now()):  # BUG: evaluated once at definition
      print(f"{when}: {message}")
  ```
- Use `None` as the default and create the value inside the function:
  ```python
  def log(message, when=None):
      if when is None:
          when = datetime.now()
      print(f"{when}: {message}")
  ```
- Document the dynamic default behavior in the docstring

### Item 25: Enforce clarity with keyword-only and positional-only arguments
- Keyword-only (after `*` or `*args`): callers *must* use keyword syntax
  ```python
  def safe_division(number, divisor, *, ignore_overflow=False):
      ...
  safe_division(1, 0, ignore_overflow=True)  # required keyword
  ```
- Positional-only (before `/`, Python 3.8+): callers *must not* use keyword syntax
  ```python
  def safe_division(number, divisor, /, *, ignore_overflow=False):
      ...
  ```
- Positional-only lets you rename parameters without breaking callers
- Combine both for APIs where some args are flexible, some are fixed

### Item 26: Define function decorators with `functools.wraps`
- Decorators wrap a function to add behavior (logging, retry, timing)
- Without `functools.wraps`, the wrapper hides the original function's metadata:
  ```python
  from functools import wraps

  def my_decorator(func):
      @wraps(func)  # preserves __name__, __doc__, __module__, etc.
      def wrapper(*args, **kwargs):
          # ... pre/post logic ...
          return func(*args, **kwargs)
      return wrapper
  ```
- Always use `@wraps(func)` in decorators: it preserves introspection, debugging, and documentation

## Key takeaways
- Keep multi-return functions to ≤3 unpacked values; use classes for more
- Raise exceptions rather than returning `None` for errors
- Use keyword-only args (`*`) for boolean flags and optional parameters to prevent positional confusion
- Always default mutable/dynamic arguments to `None`
- Use `@functools.wraps` in every decorator

## Since the book

- `functools.cache` (3.9) and `functools.lru_cache(maxsize=...)` memoize pure functions. The cache holds references to every argument and result, so on long-running services prefer a bounded `lru_cache`, and never cache methods with mutable `self` state without thinking about it.
- `ParamSpec` (3.10) lets a decorator keep the wrapped function's signature for the typechecker:
  ```python
  import functools
  import logging
  import time
  from collections.abc import Callable

  log = logging.getLogger(__name__)

  def timed[**P, R](fn: Callable[P, R]) -> Callable[P, R]:     # Python 3.12 syntax
      @functools.wraps(fn)
      def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
          start = time.perf_counter()
          try:
              return fn(*args, **kwargs)
          finally:
              log.info("%s took %.3fs", fn.__qualname__, time.perf_counter() - start)
      return wrapper
  ```

## Interview questions

1. What does this print, and why? `fns = [lambda: i for i in range(3)]; print([f() for f in fns])`
   <details><summary>Answer</summary>

   `[2, 2, 2]`. Closures capture variables, not values, and all three lambdas refer to the same `i`, which is 2 when they are finally called. Bind the current value with a default argument (`lambda i=i: i`) or `functools.partial`.

   </details>

2. How do you write a decorator that takes arguments?
   <details><summary>Answer</summary>

   Add one more level: a function that takes the arguments and returns the actual decorator. `def retry(times): def decorator(fn): @wraps(fn) def wrapper(*a, **kw): ...; return wrapper; return decorator`. Then `@retry(times=3)` calls `retry(3)` first and applies the result.

   </details>

3. Why use keyword-only arguments for flags?
   <details><summary>Answer</summary>

   `process(rows, True, False)` says nothing at the call site, and swapping the two booleans is a silent bug. With `def process(rows, *, dry_run=False, strict=True)`, callers must write `process(rows, dry_run=True)`, which is readable and lets you add or reorder options without breaking anyone.

   </details>
