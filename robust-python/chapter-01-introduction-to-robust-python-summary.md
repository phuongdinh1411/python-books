# Chapter 1: Introduction to Robust Python

## Core idea
Robust code keeps working while other people change it. The book argues that the main lever is how clearly code states its intent: most bugs in long-lived code come from a later maintainer misreading what the original author meant. It opens with Tony Hoare's line that a design can be "so simple that there are obviously no deficiencies", and treats that as the target.

## What is robustness?
- Healthy: system meets expectations for years
- Strong: obviously built to stand the test of time
- Capable: doesn't fail as changes are introduced
- Software is not a building that is finished once. It keeps changing, and robustness is what keeps those changes safe.

## Why it matters
- Bugs compound over time; the later they're found, the costlier they are
- Developers spend most of their time reading code, not writing it
- Code that is hard to change slows every later change and makes each one riskier
- Communicating intent clearly reduces misunderstandings between past and future contributors

## Intent in code
The central thesis is that robustness comes from communicating intent clearly.

### Asynchronous communication
Code is asynchronous communication between developers across time. Unlike synchronous conversation, you can't ask for clarification. The code must be self-explanatory. Tools for communicating intent include:
- Variable and function names
- Type annotations
- Comments and docstrings
- Code structure and organization

### Examples of intent in Python

Collections:
- `list` → ordered, mutable, duplicates allowed → implies ordered processing
- `set` → unordered, unique items → implies membership checking
- `dict` → key→value mapping → implies lookup
- Choosing the wrong collection misleads readers about intent

Iteration:
- `for i in range(len(items))` → suggests index-based access; hides the real intent
- `for item in items` → communicates "process each item"; clearer intent
- Prefer expressive iteration patterns

Law of Least Surprise:
- Code should do exactly what readers expect
- Surprising side effects or counter-intuitive behavior erodes trust in the codebase
- Ask: "Would a developer unfamiliar with this code be surprised by its behavior?"

## Applying it on a data team

A pipeline outlives its first author. Someone will change the dedup rule, the partition key, or the retry logic years later, and the code is often the only record of why it was written that way. Names such as `latest_by_source_sequence` instead of `clean`, a `TradeDate` type instead of `str`, and a docstring that says why ordering is by WAL position save that person a day of archaeology.

## Interview questions

1. What makes code robust, in your own words?
   <details><summary>Answer</summary>

   Code is robust when other people can change it without breaking it. That depends mostly on how clearly it states its intent and assumptions: precise names and types, invariants enforced in one place, small interfaces, and tests that fail when behavior changes. Clever code that only its author understands is fragile even if it is correct today.

   </details>

2. Give an example of code that is correct but communicates the wrong intent.
   <details><summary>Answer</summary>

   Using a `list` for a collection whose order does not matter and whose items must be unique: readers will assume order matters and duplicates are allowed. Or `for i in range(len(items))` when the index is never used. Both work, but each sends the next reader looking for a reason that does not exist.

   </details>
