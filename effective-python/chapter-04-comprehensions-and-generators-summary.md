# Chapter 4: Comprehensions and generators

## Core idea
Comprehensions derive new collections from iterables in one readable expression. Generators produce values lazily, one at a time, so memory stays flat however large the input is. Both have traps: comprehensions that grow too complex, and generators that are silently exhausted after one pass.

## Items summary

### Item 27: Use comprehensions instead of `map` and `filter`
- List comprehension vs. `map`+`lambda`:
  ```python
  squares = [x**2 for x in a]                    # clear
  squares = list(map(lambda x: x**2, a))          # noisy
  ```
- Filtering inline:
  ```python
  even_squares = [x**2 for x in a if x % 2 == 0]  # clear
  ```
- Dict and set comprehensions work the same way:
  ```python
  {k: v for k, v in pairs}
  {x for x in items if x > 0}
  ```
- Prefer comprehensions over `map`/`filter` except for very simple cases with named functions

### Item 28: Avoid more than two control subexpressions in comprehensions
- Nested comprehensions can get complex fast:
  ```python
  # OK: two levels
  flat = [x for row in matrix for x in row]

  # BAD: three levels — use a regular loop instead
  filtered = [x for sublist in matrix for row in sublist for x in row if x > 0]
  ```
- Rule: if a comprehension needs more than two `for`/`if` clauses, use a regular `for` loop with helper functions

### Item 29: Avoid repeated work in comprehensions by using assignment expressions
- The walrus operator (`:=`) avoids computing expensive expressions twice:
  ```python
  # Without walrus: compute_value() called twice
  results = [compute_value(x) for x in data if compute_value(x) > 0]

  # With walrus: computed once
  results = [y for x in data if (y := compute_value(x)) > 0]
  ```
- Especially valuable when the computation inside the comprehension is expensive

### Item 30: Consider generators instead of returning lists
- A function that builds and returns a `list` holds everything in memory:
  ```python
  def all_lines(path):
      result = []
      with open(path) as f:
          for line in f:
              result.append(line)
      return result
  ```
- A generator yields one item at a time: this file-reading example avoids retaining all lines:
  ```python
  def all_lines(path):
      with open(path) as f:
          for line in f:
              yield line
  ```
- Use generators when the caller may not need all values, or when input is large/infinite

### Item 31: Be defensive when iterating over arguments
- A function that iterates over an argument multiple times will silently get no data on the second pass if given a generator/iterator (exhausted after first pass):
  ```python
  def normalize(numbers):
      total = sum(numbers)    # exhausts iterator
      for value in numbers:   # nothing left!
          yield value / total
  ```
- Solutions:
  1. Accept a callable that returns a new iterator: `numbers_fn = lambda: iter(data)`
  2. Accept a container (list/tuple): always re-iterable
  3. Implement `__iter__` on a custom class that creates a fresh iterator each time
- Check for iterators passed where containers are expected:
  ```python
  if iter(numbers) is numbers:
      raise TypeError("Must supply a container, not an iterator")
  ```

### Item 32: Consider generator expressions for large list comprehensions
- A generator expression is a comprehension inside `()`: lazy, no list created:
  ```python
  it = (x**2 for x in range(1_000_000))  # allocates a generator, not a million-item list
  ```
- Chain generator expressions to compose pipelines with zero intermediate lists:
  ```python
  roots = (x**0.5 for x in (x**2 for x in range(100)))
  ```

### Item 33: Compose multiple generators with `yield from`
- `yield from` delegates to a sub-generator: eliminates manual `for/yield` loops:
  ```python
  def chain(*iterables):
      for it in iterables:
          yield from it  # instead of: for item in it: yield item
  ```
- Cleaner delegation; it also forwards `send`, `throw`, and return values. The sub-generator still executes its Python code, `yield from` does not compile it to C.
- Use whenever composing generator pipelines

### Item 34: Avoid injecting data into generators with `send`
- `generator.send(value)` injects a value and receives the next `yield`
- This creates bidirectional generators: hard to understand and test
- Prefer a class with `__iter__` and state, or redesign using separate inputs/outputs
- `send` is occasionally useful for coroutine-like patterns but should be a last resort

### Item 35: Avoid causing state transitions in generators with `throw`
- `generator.throw(exc)` injects an exception into a paused generator
- Like `send`, it makes control flow very hard to follow
- Use `try/finally` inside a generator for cleanup, but avoid `throw` from the outside
- If you need complex stateful control, use a class or `asyncio`

### Item 36: Consider `itertools` for working with iterators and generators
Key tools organized by category:

Linking iterators:
| Function | Purpose |
|---|---|
| `chain(a, b)` | Concatenate iterables |
| `chain.from_iterable(it)` | Flatten one level |
| `cycle(it)` | Repeat iterable infinitely |
| `repeat(val, n)` | Repeat value n times |
| `zip_longest(*its)` | Zip, filling shorter with fillvalue |

Filtering:
| Function | Purpose |
|---|---|
| `islice(it, n)` | First n items |
| `takewhile(pred, it)` | Items while predicate holds |
| `dropwhile(pred, it)` | Items after predicate first fails |
| `filterfalse(pred, it)` | Opposite of `filter` |
| `compress(it, selectors)` | Items where selector is truthy |

Producing combinations:
| Function | Purpose |
|---|---|
| `accumulate(it, fn)` | Running accumulation |
| `product(*its)` | Cartesian product |
| `permutations(it, r)` | All ordered r-length permutations |
| `combinations(it, r)` | All unordered r-length combinations |

## Key takeaways
- Use comprehensions for clarity, generators for memory efficiency
- Cap comprehension complexity at two nested `for`/`if` clauses
- Use `yield from` to compose generators cleanly
- Avoid `send` and `throw`: they make control flow opaque
- Know `itertools`: it eliminates many manual loop patterns

## Since the book

- `itertools.pairwise` (3.10) yields consecutive pairs, handy for differences between rows: `[b - a for a, b in pairwise(prices)]`.
- `itertools.batched` (3.12) yields fixed-size tuples, the usual way to write rows to a database or an API in chunks:
  ```python
  from itertools import batched

  def load(rows, conn, size=5_000):
      for chunk in batched(rows, size):           # rows can be a generator over a 50 GB file
          conn.executemany(INSERT_SQL, chunk)
          conn.commit()
  ```
- A generator pipeline keeps memory flat however large the input is: `parse(lines) -> validate(records) -> batched(...) -> load`. Each stage pulls one item at a time from the stage before it.

## Interview questions

1. What is the difference between a list comprehension and a generator expression?
   <details><summary>Answer</summary>

   A list comprehension builds the whole list in memory immediately. A generator expression produces items one at a time as they are requested, so memory stays constant, but it can be iterated only once and does no work until consumed. Use a list when you need the values more than once or need `len`; use a generator for large or streaming data.

   </details>

2. A function computes `sum(values)` and then loops over `values` again, but returns nothing useful when given a generator. Why?
   <details><summary>Answer</summary>

   The first pass exhausted the generator, so the second loop sees no items. Either accept a container, materialize once with `list(values)`, or do the work in a single pass. Annotating the parameter as `Sequence` (not `Iterable`) documents the requirement.

   </details>

3. What does `yield from` do beyond a `for` loop with `yield`?
   <details><summary>Answer</summary>

   It delegates completely to the sub-generator: values sent with `send()` and exceptions thrown with `throw()` go to the sub-generator, and the sub-generator's `return` value becomes the value of the `yield from` expression. For plain iteration, it is just shorter.

   </details>
