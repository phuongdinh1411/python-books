# Chapter 2: Introduction to Python types

## Core idea
A type carries information to two audiences: the interpreter, which uses it to decide what operations are legal, and the next developer, who uses it to understand what a value means. The chapter separates those two roles because the rest of the book is about the second one.

## What's in a type?

### Mechanical representation
- At the CPU level, everything is bits. Without type information, `01010000 01000001 01010100` could be the integer `5259604` or the string `"PAT"`.
- Python uses type information to interpret memory correctly at runtime.
- Types tell Python how to behave: what operations are valid, how much memory to allocate, how to compare values.

### Semantic representation
- Beyond the machine, types carry meaning to human readers.
- Example: a function taking `datetime.datetime` vs. one taking a raw `float` for "time": the former expresses far more about intent.
- Types are documentation that the type system can actually check.

## Typing systems

### Strong vs. weak typing
- Strong: type errors are not silently ignored (Python is strong: `"5" + 5` raises `TypeError`)
- Weak: implicit coercions allow mixing types freely (e.g., JavaScript `"5" + 5 == "55"`)
- Stronger typing catches more errors early

### Dynamic vs. static typing
- Dynamic (Python): types are attached to *values* at runtime; variables can be rebound to any type
- Static (Java, C++): types are attached to *variables* and checked at compile time
- Dynamic typing offers flexibility but shifts error detection to runtime

### Duck typing
- If an object supports the required behaviors, it can be used, whatever its declared type
- "If it walks like a duck and quacks like a duck, it's a duck"
- Enables flexible, reusable code but can obscure intent: a key tension the book addresses

## Why this matters for robustness
- Understanding Python's type system helps you make deliberate choices about how to express intent
- Dynamic typing is a feature *and* a liability: you gain flexibility but lose compile-time guarantees
- Type annotations (covered in Chapter 3) bridge the gap: keep Python's dynamism while adding static safety

## Interview questions

1. Is Python strongly or weakly typed, static or dynamic?
   <details><summary>Answer</summary>

   Strongly and dynamically typed. Types belong to values, not variables, and are checked when operations run; Python rarely converts types implicitly (`"5" + 5` raises `TypeError`). Annotations add optional static checking through external tools, but the interpreter does not enforce them.

   </details>

2. What is duck typing, and what does it cost?
   <details><summary>Answer</summary>

   Code works with any object that has the methods it calls, whatever its class. That makes code flexible and easy to test with fakes. The cost is that the required interface is implicit: a reader has to find every method call to know what an argument needs, and a mistake shows up only at runtime. Protocols (Chapter 13) make the interface explicit and checkable.

   </details>
