# Fluent Python (2nd Ed.) — Learner Guide

[All books](../README.md)

Study notes for Luciano Ramalho's *Fluent Python*, second edition (O'Reilly, 2022). All 24 summaries have been compared with the supplied second-edition PDF's section inventory and chapter summaries, with targeted checks of source passages and major examples. They remain chapter-oriented explanations and exercises, not a replacement for the book or a line-by-line audit.

The expanded explanations, source-page references, and focused examples are included directly in each chapter summary. The optional [source coverage report](SOURCE_COVERAGE.md) records the comparison method and abbreviated material; it is not required to study the chapters. Official Python documentation links support further API reading.

## How to use these summaries

- Skim the core idea and topic sections to locate what you need.
- Run the block under **Worked example (standalone)**. Each chapter has one self-contained standard-library example with assertions; Python 3.12+ is the validation baseline.
- Answer the prediction and trade-off questions before opening the answer cues. Then implement the exercise and add failure-path assertions.
- Work through the **Focused example** in each chapter for an additional self-contained adaptation of an important book mechanism. These include returning coroutines, lexical environments, process-worker queues, descriptors, and metaclasses.
- Follow the related-chapter links when a concept depends on another protocol.

Code blocks outside the designated **Worked example (standalone)** and **Focused example** sections are often fragments or application sketches, not complete scripts. Some need imports, surrounding classes, input data, or dependencies such as HTTPX, FastAPI, NumPy, aiofiles, or tqdm. The designated examples use only the standard library. The Chapter 19 focused example must run as a script for spawned workers; the Chapter 21 focused example binds an ephemeral loopback TCP port and needs no external service.

Modern supplements are identified where introduced: `TaskGroup`, `asyncio.timeout`, and `NotRequired` (3.11+), optional free-threaded CPython and async iteration of `as_completed` (3.13+), executor `buffersize` plus changed annotation evaluation (3.14), and UTF-8-default guidance (3.15). Do not assume these were all covered in the 2022 book or are available on older interpreters.

Run all 48 designated examples directly from the Markdown:

```bash
python3 -m unittest discover -s tests -p 'test_fluent_python_examples.py' -v
```

The test harness extracts both examples from each chapter so their executable versions cannot drift into separate copied scripts. It checks runtime assertions, including process-worker completion and loopback TCP cleanup, not static type correctness or third-party sketches.

## The Book in One Minute

**Main question:** how do you write Python that uses the language fully, not just procedurally?

**Answer:** learn the data model — special methods are the API that integrates your objects with every Python feature. Then master sequences, mappings, functions-as-objects, class protocols, concurrency, and metaprogramming.

**Mental model:** many object-facing syntax features (`for`, `with`, `+`, `[]`, `async for`) use special-method protocols. Implement those contracts and your objects work with the corresponding language features. Not all syntax is overloadable, and protocol lookup often happens on the type rather than the instance.

The central theme is **idiomatic Python**: writing code that feels like it belongs in the standard library — readable, composable, and leveraging built-in machinery rather than fighting it.

## Quick Route (About 45–60 Minutes)

1. [Ch. 1: Data Model](chapter-01-python-data-model-summary.md) — understand the dunder protocol
2. [Ch. 2: Sequences](chapter-02-array-of-sequences-summary.md) — slicing, unpacking, sequence types
3. [Ch. 7: First-class functions](chapter-07-functions-as-first-class-objects-summary.md) — functions as values
4. [Ch. 9: Decorators](chapter-09-decorators-and-closures-summary.md) — closures and the decorator pattern
5. [Ch. 11: Pythonic objects](chapter-11-pythonic-object-summary.md) — build a complete class
6. [Ch. 13: Protocols and ABCs](chapter-13-interfaces-protocols-abcs-summary.md) — duck typing to static duck typing
7. [Ch. 17: Generators](chapter-17-iterators-generators-coroutines-summary.md) — iterators and generators
8. [Ch. 19: Concurrency](chapter-19-concurrency-models-summary.md) — threads vs processes vs coroutines

Then choose a deep-dive track based on your needs — see the chapter map below.

## Focused study tracks

| Goal | Suggested sequence | Apply it by building |
|---|---|---|
| Understand containers and ownership | 1 → 2 → 3 → 4 → 6 → 12 | A sequence wrapper and normalized text index with explicit copying rules |
| Write typed, composable APIs | 7 → 8 → 9 → 10 → 13 → 15 | Callable strategies, a small sink protocol, and a signature-preserving decorator |
| Design value objects | 5 → 6 → 11 → 14 → 16 | Validated immutable readings with equality, hashing, and deliberate operator semantics |
| Manage streaming and concurrent work | 17 → 18 → 19 → 20 → 21 | A bounded pipeline with cleanup, worker failures, and cancellation tests |
| Understand framework machinery | 11 → 14 → 22 → 23 → 24 | A reusable validator and plugin registry with observable creation order |

The quick route is for orientation. For retention, revisit each exercise after a day and again after a week, explaining the result without running it first.

## Chapter Map

### Part I — Data Structures

| Chapter | What to retain |
|---|---|
| [1 — Python Data Model](chapter-01-python-data-model-summary.md) | Special-method protocols integrate objects with supported syntax and built-ins |
| [2 — Sequences](chapter-02-array-of-sequences-summary.md) | List vs tuple vs array; slicing; unpacking; augmented assignment gotchas |
| [3 — Dicts and Sets](chapter-03-dictionaries-and-sets-summary.md) | Hash tables; missing-key hooks; `defaultdict`; set operators on views |
| [4 — Unicode and Bytes](chapter-04-unicode-text-versus-bytes-summary.md) | Encode/decode at boundaries; normalise before comparing; Unicode sandwich |
| [5 — Data Class Builders](chapter-05-data-class-builders-summary.md) | `namedtuple` vs `NamedTuple` vs `@dataclass`; `field()`; `__post_init__` |
| [6 — Object References](chapter-06-object-references-mutability-summary.md) | Variables are labels; shallow vs deep copy; mutable defaults trap |

### Part II — Functions as Objects

| Chapter | What to retain |
|---|---|
| [7 — First-Class Functions](chapter-07-functions-as-first-class-objects-summary.md) | Nine callable types; `partial`; `operator` module; `inspect.signature` |
| [8 — Type Hints in Functions](chapter-08-type-hints-in-functions-summary.md) | Gradual typing; `Any`, `Optional`, `Union`, `TypeVar`, `Protocol` |
| [9 — Decorators and Closures](chapter-09-decorators-and-closures-summary.md) | Import-time vs call-time; `nonlocal`; `functools.cache`; `singledispatch` |
| [10 — Design Patterns](chapter-10-design-patterns-first-class-functions-summary.md) | Strategy and Command simplified by first-class functions |

### Part III — Classes and Protocols

| Chapter | What to retain |
|---|---|
| [11 — A Pythonic Object](chapter-11-pythonic-object-summary.md) | `__repr__`, `__hash__`, `__eq__`, `@property`, `__slots__` |
| [12 — Special Methods for Sequences](chapter-12-special-methods-sequences-summary.md) | `__getitem__`, `__len__`, slicing, `__getattr__`/`__setattr__` pairing |
| [13 — Interfaces, Protocols, ABCs](chapter-13-interfaces-protocols-abcs-summary.md) | Typing map; duck/goose/static-duck typing; Protocol design |
| [14 — Inheritance](chapter-14-inheritance-summary.md) | MRO; multiple inheritance; mixins; favour composition |
| [15 — More Type Hints](chapter-15-more-type-hints-summary.md) | Overloads; `TypedDict`; variance; generic classes |
| [16 — Operator Overloading](chapter-16-operator-overloading-summary.md) | Forward/reverse methods; return `NotImplemented`; rich comparisons |

### Part IV — Control Flow

| Chapter | What to retain |
|---|---|
| [17 — Iterators, Generators, Coroutines](chapter-17-iterators-generators-coroutines-summary.md) | Generator functions; `yield from`; `itertools`; classic coroutines |
| [18 — with, match, else](chapter-18-with-match-else-summary.md) | Context managers; `@contextmanager`; pattern matching; `for/else` |
| [19 — Concurrency Models](chapter-19-concurrency-models-summary.md) | GIL; threads vs processes vs coroutines; when each applies |
| [20 — Concurrent Executors](chapter-20-concurrent-executors-summary.md) | `ThreadPoolExecutor`; `ProcessPoolExecutor`; `Future`; `as_completed` |
| [21 — Asynchronous Programming](chapter-21-asynchronous-programming-summary.md) | `async/await`; tasks; semaphores; blocking calls; `run_in_executor` |

### Part V — Metaprogramming

| Chapter | What to retain |
|---|---|
| [22 — Dynamic Attributes and Properties](chapter-22-dynamic-attributes-properties-summary.md) | `__getattr__` vs `__getattribute__`; property factories; `cached_property` |
| [23 — Attribute Descriptors](chapter-23-attribute-descriptors-summary.md) | Overriding vs non-overriding; methods as descriptors; `__set_name__` |
| [24 — Class Metaprogramming](chapter-24-class-metaprogramming-summary.md) | `type()`; `__init_subclass__`; class decorators; metaclasses |

## Do Not Confuse

- **`__str__` vs `__repr__`**: `__repr__` is for developers (unambiguous, ideally eval-able); `__str__` is for users. If only one is defined, `__repr__` is the fallback.
- **`__getattr__` vs `__getattribute__`**: `__getattr__` fires only on misses; `__getattribute__` fires on every access — overriding it risks infinite recursion.
- **Overriding vs non-overriding descriptor**: a descriptor with `__set__` or `__delete__` is a data descriptor; if it also has `__get__`, it takes read precedence over instance `__dict__`. A non-data descriptor (`__get__` only) can be shadowed. A read-only property is still a data descriptor.
- **Iterator vs iterable**: reusable collections return independent iterators. An iterator has `__next__`, remembers its position, and is itself iterable (`iter(it) is it`). Generators and files are legitimate one-shot iterators.
- **`is` vs `==`**: `is` checks identity; `==` checks value equality. Use identity for `None`, sentinel objects, or intentional alias checks, not to compare numeric or string values.
- **Thread vs process for CPU-bound work**: on the default (GIL) build, threads do NOT bypass the GIL; only `ProcessPoolExecutor` or C extensions that release the GIL give true CPU parallelism. Optional free-threaded builds (3.13+, PEP 703) are the exception.
- **`await` ≠ parallel**: `await` yields control cooperatively; it is not multi-threaded. A blocking call inside an `async` function freezes the event loop.
- **Covariant vs invariant collections**: `list[Dog]` is NOT a subtype of `list[Animal]`; `Sequence[Dog]` IS (read-only view, covariant).

## Practice (30–40 Minutes)

Implement a `Measured` descriptor that validates a numeric value is within a range, then build a `Sensor` dataclass using it:

Declare each descriptor as the field's default. Python then calls `__set_name__` when the class is created, and the generated `__init__` validates through `__set__`. Attaching descriptors *after* `@dataclass` skips `__set_name__`, so `_name` never exists.

```python
from dataclasses import dataclass

class Measured:
    def __init__(self, lo, hi, default):
        self.lo, self.hi, self.default = lo, hi, default

    def __set_name__(self, owner, name):
        self.name = name
        self._name = '_' + name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self.default          # dataclass reads this as the field default
        return getattr(obj, self._name)

    def __set__(self, obj, value):
        if not (self.lo <= value <= self.hi):
            raise ValueError(f'{self.name} must be in [{self.lo}, {self.hi}]')
        setattr(obj, self._name, value)

@dataclass
class Sensor:
    temperature: float = Measured(-40, 85, default=20.0)
    humidity: float = Measured(0, 100, default=50.0)

print(Sensor(humidity=60.0))   # Sensor(temperature=20.0, humidity=60.0)
# Sensor(temperature=200)      -> ValueError: temperature must be in [-40, 85]
```

Extend it in stages:

1. Make `Sensor` iterable, yielding `(name, value)` pairs. Keep the dataclass-generated `__repr__` unless a different representation is needed.
2. Test valid initialization, invalid initialization, valid updates, and rejected updates that preserve the old value. Define a numeric validation policy, including booleans, NaN, and infinities.
3. Keep the mutable `Sensor` unhashable. Create a separate frozen `Reading` snapshot with immutable fields when stable set elements or mapping keys are required. Do not add value-based hashing to a mutable sensor.
4. Add a generator that parses a stream into readings. Define who owns and closes the stream, and test early termination plus malformed records.

The descriptor defaults above are a supported runtime dataclass mechanism, but the field assignments may need special treatment by a static checker. Runtime validation and annotation compatibility are separate concerns.

## Self-Check

1. What is the difference between a classmethod alternative constructor and a regular `__new__` override? When would you choose each?
2. Why does subclassing `dict` directly sometimes fail to trigger your overridden `__setitem__`? What should you do instead?
3. Explain the "all-or-nothing" problem with async functions. Why can't you call `await` inside a regular function?
4. A `TypeVar` is declared `covariant=True`. What does that mean for a `Container[T]`? Can you append to a `Container[int]` if it is typed as `Container[float]`?
5. What is the MRO for `class D(B, C)` where both `B` and `C` inherit from `A`? In what order are methods resolved?

<details>
<summary>Answer cues</summary>

1. Use a classmethod for alternate parsing/construction and `__new__` when controlling allocation or the returned object's type, particularly for immutable subclasses.
2. Some built-in methods bypass Python overrides. `UserDict` or a `MutableMapping` implementation can provide more predictable extension points.
3. `await` is legal only in an async function, so direct awaiting callers become async. Synchronous helpers can still run normally; a synchronous top-level entry can bridge with `asyncio.run` when no loop is running in that thread.
4. Covariance preserves the element subtype relationship for the generic interface. Appending through a covariant read-only contract is not allowed; it could put a float into an underlying integer-only container. `list` is invariant.
5. D → B → C → A → object for this cooperative diamond.

</details>

## Further reading

- [Official book site and second-edition examples](https://www.fluentpython.com/)
- [Python data model](https://docs.python.org/3/reference/datamodel.html)
- [Typing specification](https://typing.python.org/en/latest/spec/index.html)
- [Descriptor HOWTO](https://docs.python.org/3/howto/descriptor.html)
- [Asyncio tasks and cancellation](https://docs.python.org/3/library/asyncio-task.html)
