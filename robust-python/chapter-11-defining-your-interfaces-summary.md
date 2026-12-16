# Chapter 11: Defining your interfaces

## Core idea
> The Paradox of Code Interfaces: You have one chance to get your interface right, but you won't know it's right until it's used.

Designing an interface means thinking like its users before any exist. Special methods and context managers let your types work with the syntax Python programmers already know.

## Natural interface design

### Thinking like a user
- Imagine yourself as a developer who has never seen your code; what would you expect?
- The Law of Least Surprise: the interface should do exactly what it looks like it does
- Test your design by writing calling code before implementing: if the call site looks awkward, the interface is wrong
- Good interfaces make the right thing easy and the wrong thing hard

### The cost of getting it wrong
Once code is in production and dependents exist, changing an interface is expensive. The cost of a backward-incompatible change is proportional to the number of callers. Design deliberately up front.

## Natural interactions

### Natural interfaces in action
Design methods to match idiomatic Python patterns users already know:
```python
# Instead of: cookbook.get_recipes_list()
# Use iteration protocol:
for recipe in cookbook:
    print(recipe)
```
Follow Python conventions so your types feel like first-class citizens.

### Magic methods (dunder methods)
Magic methods let your objects participate in Python's built-in syntax:

| Method | Enables |
|---|---|
| `__len__` | `len(obj)` |
| `__getitem__` | `obj[key]`, `for x in obj` |
| `__contains__` | `x in obj` |
| `__add__` | `obj + other` |
| `__eq__` | `obj == other` |
| `__repr__` | `repr(obj)`, debugger display |
| `__str__` | `str(obj)`, `print(obj)` |
| `__bool__` | `if obj:` truthiness |
| `__iter__` / `__next__` | full iteration protocol |

Implement the magic methods that make semantic sense for your type: don't implement `__add__` on a `User` just because you can.

### Context managers (`__enter__` / `__exit__`)
```python
class DatabaseConnection:
    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False  # don't suppress exceptions
```
Used with `with` statements:
```python
with DatabaseConnection() as db:
    db.query(...)
```
- Guarantees cleanup even when exceptions occur
- Communicates a scoped resource pattern idiomatically
- Use `contextlib.contextmanager` for a simpler decorator-based approach

## Applying it on a data team

Context managers fit most resources a pipeline touches: database transactions, temporary staging tables, locks, and timers. `contextlib.ExitStack` handles a variable number of them, for example one file per partition:

```python
from contextlib import ExitStack

with ExitStack() as stack:
    writers = {p: stack.enter_context(open(f"out/{p}.csv", "w")) for p in partitions}
    for row in rows:
        writers[row.partition].write(row.to_csv())
# every file is closed here, even if a write raised
```

An `__exit__` that returns `True` suppresses the exception. Return `False` (or nothing) unless swallowing the error is the documented purpose of the manager.

## Interview questions

1. How do you design an interface before the implementation exists?
   <details><summary>Answer</summary>

   Write the calling code first: a test or an example script that uses the interface the way a real caller would. If the call site is awkward (many arguments, flags that change behavior, steps in a fixed order), change the interface before writing the implementation. Match Python's existing protocols (iteration, `len`, `with`) so callers already know how to use it.

   </details>

2. What happens if `__enter__` raises?
   <details><summary>Answer</summary>

   The `with` body does not run and `__exit__` is not called, because the resource was never acquired. Cleanup for partial acquisition has to happen inside `__enter__` itself. That is one reason `@contextmanager` generators, with acquisition before a `try`/`finally` around the `yield`, are easier to get right.

   </details>
