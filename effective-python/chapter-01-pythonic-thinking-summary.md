# Chapter 1: Pythonic thinking

## Core idea
Pythonic code follows the idioms the Python community has settled on. Nothing enforces them; they come from experience of what reads well and breaks least. This chapter covers the basics: version, style, text versus bytes, formatting, unpacking, and the loop helpers.

## Items summary

### Item 1: Know which version of Python you are using
- Always use Python 3: Python 2 is end-of-life
- Check at runtime: `sys.version_info`
- Use `python3` explicitly to avoid ambiguity with system `python`

### Item 2: Follow the PEP 8 style guide
- Naming: `snake_case` for functions/variables; `CamelCase` for classes; `ALL_CAPS` for constants
- Indentation: 4 spaces (no tabs)
- Line length: 79 chars max
- Imports: one per line, stdlib → third-party → local order
- Whitespace: spaces around operators but not inside brackets
- Use `pycodestyle` / `flake8` / `ruff` to automate style checks
- Consistency matters more than personal preference

### Item 3: Know the differences between `bytes` and `str`
- `str` → Unicode text (sequence of code points)
- `bytes` → raw binary data (sequence of 8-bit values)
- They do not mix: concatenating or formatting one into the other raises `TypeError`, and comparing them is always unequal (`b"a" == "a"` is `False`, not an error)
- Always encode/decode at system boundaries (file I/O, network)
- Open text files with `encoding='utf-8'`; binary files with mode `'rb'`/`'wb'`

### Item 4: Prefer interpolated f-strings over C-style format strings and `str.format`
- C-style `%` formatting: verbose, error-prone with type mismatches
- `str.format()`: cleaner but verbose for complex expressions
- F-strings (Python 3.6+): the shortest and most readable of the three, and they accept any expression
  ```python
  name = "Alice"
  f"Hello, {name!r}, you are {len(name)} chars long"
  ```
- F-strings support arbitrary expressions, format specs, and `!r`/`!s`/`!a` conversions

### Item 5: Write helper functions instead of complex expressions
- Complex one-liners are hard to read and debug
- If an expression needs a comment to understand: extract it into a named function
- Named functions communicate intent; complex expressions obscure it

### Item 6: Prefer multiple assignment unpacking over indexing
- Unpacking is clearer and avoids magic index numbers:
  ```python
  # Bad
  item = ('Alice', 30)
  name = item[0]
  age = item[1]

  # Good
  name, age = item
  ```
- Works with any iterable; use `_` for values you don't need
- Nested unpacking is supported: `(a, (b, c)) = (1, (2, 3))`

### Item 7: Prefer `enumerate` over `range`
- `range(len(items))` then indexing is error-prone and noisy
- `enumerate` gives both index and value cleanly:
  ```python
  for i, item in enumerate(items, start=1):
      print(f"{i}: {item}")
  ```

### Item 8: Use `zip` to process iterators in parallel
- `zip` pairs items from multiple iterables:
  ```python
  for name, score in zip(names, scores):
      print(f"{name}: {score}")
  ```
- Stops at the shortest iterable: use `itertools.zip_longest` to include all
- Avoid manual index juggling with parallel lists

### Item 9: Avoid `else` blocks after `for` and `while` loops
- Python supports `for/else` and `while/else`: the `else` runs if the loop completed without `break`
- This is counterintuitive and surprises most readers
- Use a helper variable or helper function instead; avoid loop `else` for clarity

### Item 10: Prevent repetition with assignment expressions (walrus operator `:=`)
- Python 3.8+: `:=` assigns and returns a value in one expression
- Reduces repetition in conditions:
  ```python
  # Without walrus
  count = fresh_fruit.get("lemon", 0)
  if count:
      make_lemonade(count)

  # With walrus
  if count := fresh_fruit.get("lemon", 0):
      make_lemonade(count)
  ```
- Useful in `while` loops to simulate `do-while`:
  ```python
  while chunk := file.read(8192):
      process(chunk)
  ```

## Key takeaways
- Embrace Python's idioms: they exist because they make code clearer
- Use modern Python features (f-strings, walrus, unpacking) over older patterns
- Prefer readability over cleverness; the next person reading your code may be you

## Since the book

- Structural pattern matching (`match`, Python 3.10) is often clearer than chains of `isinstance` and dictionary lookups when you branch on the shape of data:
  ```python
  match event:
      case {"type": "trade", "price": float(p), "qty": int(q)}:
          record_trade(p, q)
      case {"type": "quote", "bid": b, "ask": a} if b <= a:
          record_quote(b, a)
      case _:
          quarantine(event)
  ```
- The f-string `=` specifier (3.8) prints the expression and its value: `f"{lag_seconds=}"` gives `lag_seconds=42`. Python 3.12 lets f-strings nest the same quote type and span lines.
- `ruff` covers most of PEP 8 checking and formatting (`ruff check`, `ruff format`) and is the usual choice in new projects.

## Interview questions

1. What is the difference between `is` and `==`?
   <details><summary>Answer</summary>

   `is` compares identity (the same object); `==` calls `__eq__` and compares values. Use `is` for singletons (`None`, `True`, `False`, sentinel objects) and `==` for everything else. `a is b` can be true for small integers and some strings because CPython caches them, but that is an implementation detail and must not be relied on.

   </details>

2. Which values are falsy, and why does it matter for function results?
   <details><summary>Answer</summary>

   `None`, `False`, zero of any numeric type, and empty containers and strings, plus objects whose `__bool__` returns `False` or `__len__` returns 0. It matters because `if not result:` treats `0.0` or an empty list the same as `None`; check `if result is None:` when `None` is the special case.

   </details>

3. When does `for ... else` run the `else` block?
   <details><summary>Answer</summary>

   When the loop finishes without hitting `break`, including when the iterable was empty. It is a correct idiom for "search, and handle not found", but many readers misread it, which is why the book suggests a helper function that returns early instead.

   </details>
