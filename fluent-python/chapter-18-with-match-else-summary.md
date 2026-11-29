# Chapter 18 – with, match, and else Blocks

## Core Idea
Context managers (`with`) are not just for file handling — they factor out any pair of setup/teardown operations. Pattern matching (`match/case`) brings powerful structural destructuring. `else` clauses on `for`, `while`, and `try` encode frequently misunderstood but useful control-flow idioms.

## Context Managers and `with`
After `__enter__` succeeds, `with` calls `__exit__` when control leaves the body, including through exceptions or returns. If `__enter__` fails, it must clean up its own partially acquired resources; `__exit__` is not called. Abrupt process termination can bypass cleanup.
```python
class LookingGlass:
    def __enter__(self):
        import sys
        self.original_write = sys.stdout.write
        sys.stdout.write = self.reverse_write
        return 'JABBERWOCKY'

    def reverse_write(self, text):
        self.original_write(text[::-1])

    def __exit__(self, exc_type, exc_val, exc_tb):
        import sys
        sys.stdout.write = self.original_write
        if exc_type is ZeroDivisionError:
            print('Please DO NOT divide by zero!')
            return True    # suppress the exception
        return False       # propagate all other exceptions
```
`__exit__` receives exception info; returning `True` suppresses it.

## `contextlib` Utilities
| Utility | Purpose |
|---|---|
| `@contextmanager` | Turn a generator into a context manager |
| `suppress(*exceptions)` | Silently ignore specified exceptions |
| `redirect_stdout(f)` | Temporarily redirect stdout |
| `ExitStack` | Manage a dynamic number of context managers |
| `AbstractContextManager` | ABC for context managers |

### `@contextmanager`
```python
from contextlib import contextmanager

@contextmanager
def looking_glass():
    import sys
    original_write = sys.stdout.write

    def reverse_write(text):
        original_write(text[::-1])

    sys.stdout.write = reverse_write
    msg = ''
    try:
        yield 'JABBERWOCKY'   # value given to 'as' variable
    except ZeroDivisionError:
        msg = 'Please DO NOT divide by zero!'
    finally:
        sys.stdout.write = original_write
        if msg:
            print(msg)
```
The `yield` is where the `with` block runs. Use `try/finally` (or `try/except`) around `yield` to handle exceptions from the block.

## Pattern Matching (`match/case`) — Case Study: `lis.py`
Ramalho uses a Scheme interpreter as an extended example:
```python
def evaluate(exp, env):
    match exp:
        case int(x) | float(x):      # numeric literal
            return x
        case str(var):               # variable lookup
            return env[var]
        case ['quote', x]:           # (quote x)
            return x
        case ['if', test, consequence, alternative]:
            if evaluate(test, env):
                return evaluate(consequence, env)
            else:
                return evaluate(alternative, env)
        case ['lambda', [*parms], *body]:
            return Procedure(parms, body, env)
        case ['define', str(name), value_exp]:
            env[name] = evaluate(value_exp, env)
        case [func_exp, *args]:       # function call
            proc = evaluate(func_exp, env)
            vals = [evaluate(a, env) for a in args]
            return proc(*vals)
```

### OR-patterns
```python
match command:
    case ['quit'] | ['exit']:
        sys.exit()
```

### Guard clauses
```python
match pair:
    case [x, y] if x == y:
        print('equal pair')
```

## `else` Clauses Beyond `if`

### `for/else` and `while/else`
The `else` block runs only if the loop completed **without a `break`**:
```python
for item in collection:
    if predicate(item):
        break
else:
    # only if loop did not break — useful for "not found" logic
    raise ValueError('not found')
```

### `try/else`
The `else` block runs if **no exception** was raised in the `try` block:
```python
try:
    result = do_something()
except SomeError:
    handle()
else:
    # runs only on success; keep the "happy path" separate from exception handling
    process(result)
finally:
    cleanup()   # always runs
```
This separates: what you're trying to do (`try`), what might go wrong (`except`), what to do on success (`else`), and cleanup (`finally`).

## Acquisition order and pattern captures

`ExitStack` enters resources in order and exits them in reverse order. If acquiring a later resource fails, previously entered resources are still cleaned up. A generator-based context manager must yield exactly once; catching an exception from its `yield` without re-raising suppresses that exception.

A bare name in a pattern captures a value; it does not compare against a local constant. Use literal patterns or qualified names such as `Status.READY` for value comparisons. `_` is a wildcard. Mapping patterns allow extra keys and do not invoke `__missing__` to fabricate absent keys.

Loop `else` also runs for an empty iterable, but not if the loop exits by `return` or an exception. `try/else` runs when the try suite completes normally; exceptions raised in the else suite are not handled by the preceding except clauses. A `return` in `finally` can override an earlier return or exception, so avoid it.

## The interpreter's parser, environments, and closures

The full `lis.py` pipeline tokenizes parentheses and atoms, recursively parses them into nested Python lists, and evaluates that tree in an environment. Numeric tokens become numbers; other atoms are symbols. The REPL combines these stages rather than treating `match` as a parser by itself.

`Environment` extends `ChainMap`. Lookup walks the scope chain; ordinary assignment writes into the first mapping. Its `change` method instead searches for an existing binding and updates it where found, implementing Scheme `set!`. `define` introduces a binding in the current environment. These operations have different scope semantics.

A `Procedure` captures parameter names, body expressions, and the environment where it was defined. Calling it creates a fresh parameter mapping in front of that captured environment, evaluates the body in order, and returns the last result. This is lexical scope, not lookup in the caller's environment. The evaluator handles `quote`, `if`, `lambda`, `define`, and `set!` separately from ordinary calls. A guard prevents malformed special forms from falling through as function calls.

The `LookingGlass` context-manager examples temporarily replace `sys.stdout.write`. The first generator version is unsafe on exceptional exit because restoration follows `yield` without `finally`; the improved version guarantees restoration. This is process-wide state mutation for teaching, not a concurrent logging recipe.

### Focused example: lexical scope and assignment to an existing binding

This runnable miniature isolates the interpreter's environment and closure mechanisms. It uses Python callables for bodies rather than implementing the full Scheme parser/evaluator.

```python
from collections import ChainMap

class Environment(ChainMap):
    def change(self, name, value):
        for mapping in self.maps:
            if name in mapping:
                mapping[name] = value
                return
        raise NameError(name)

class Procedure:
    def __init__(self, parameters, body, environment):
        self.parameters = tuple(parameters)
        self.body = body
        self.environment = environment

    def __call__(self, *args):
        local = dict(zip(self.parameters, args, strict=True))
        scope = Environment(local, self.environment)
        return self.body(scope)

def make_adder(amount):
    defining_scope = Environment({'amount': amount})
    procedure = Procedure(('value',),
                          lambda scope: scope['amount'] + scope['value'],
                          defining_scope)
    return procedure, defining_scope

add_ten, captured = make_adder(10)
caller = Environment({'amount': 1000, 'function': add_ten})
assert caller['function'](5) == 15
captured.change('amount', 20)
assert add_ten(5) == 25
nested = Environment({'local': 1}, captured)
nested.change('amount', 30)
assert captured['amount'] == 30
nested['amount'] = 99
assert nested['amount'] == 99 and captured['amount'] == 30
```

The closure retains an environment reference, not a frozen copy of its values. Mutation of a captured binding therefore changes later calls. Ordinary assignment creates or replaces the current scope's binding; `change` searches outward and modifies the binding where it already exists. `strict=True` adds explicit argument-count checking to this adaptation; the book's shown `Procedure` uses ordinary `zip`.

Source: pp. 658–669 and 669–687. The evaluator block above is an incomplete sketch, not the full interpreter.

## Worked example (standalone)

```python
from contextlib import ExitStack, contextmanager

log = []

@contextmanager
def resource(name):
    log.append(('enter', name))
    try:
        yield name
    finally:
        log.append(('exit', name))

try:
    with ExitStack() as stack:
        stack.enter_context(resource('first'))
        stack.enter_context(resource('second'))
        raise ValueError('body failed')
except ValueError:
    pass
assert log == [('enter', 'first'), ('enter', 'second'),
               ('exit', 'second'), ('exit', 'first')]

def command_name(command):
    match command:
        case {'action': 'move', 'point': [x, y]} if x >= 0 and y >= 0:
            return ('move', x, y)
        case _:
            return None

assert command_name({'action': 'move', 'point': (2, 3), 'extra': True}) == ('move', 2, 3)
assert command_name({'action': 'move', 'point': (-1, 3)}) is None
```

## Practice and self-check

1. Predict: is `__exit__` called if `__enter__` raises?
2. Implement: a context manager that records cleanup and test normal exit, a raised exception, and an early return.
3. Decide: use `case name:` or `case Status.READY:` to compare a status with a constant?

<details>
<summary>Answer cues</summary>

1. No. The entry method owns cleanup of partial acquisition.
2. Put cleanup in `finally` around a single `yield`; assert it happens once on each path.
3. The qualified name compares a value; a bare name captures virtually any subject.

</details>

Related: [generator suspension](chapter-17-iterators-generators-coroutines-summary.md), [async cleanup](chapter-21-asynchronous-programming-summary.md). Reference: [contextlib](https://docs.python.org/3/library/contextlib.html).

## Closing Thoughts
`with` is more than file handling — it's a tool for factoring out setup/teardown pairs across tests, transactions, locks, redirections, and more. The `@contextmanager` decorator makes this accessible without writing a full class. `else` on loops and `try` encodes intent that would otherwise need a flag variable. Pattern matching restructures complex dispatch logic into readable, declarative cases.
