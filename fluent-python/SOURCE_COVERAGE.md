# Fluent Python, second edition: source coverage audit

[Back to the learner guide](README.md)

## Source and scope

Primary source: Luciano Ramalho, *Fluent Python: Clear, Concise, and Effective Programming*, second edition, O'Reilly, 2022. This audit used the supplied local PDF, `Fluent Python Clear, Concise, and Effective Programming, 2nd Edition (Luciano Ramalho) (Z-Library).pdf` (1,011 physical pages), rather than another summary or the first edition.

Method:

1. Extract the PDF's chapter/section outline and text.
2. Compare all 24 local summaries with the book's chapter summaries and section inventory.
3. Inspect selected source passages and major examples where coverage or semantics needed checking.
4. Add missing explanations and identify where the local worked example differs from the book's running example.

All citations below use **printed book pages**, not PDF viewer page numbers. In this PDF, physical page 33 is printed page 3, and physical page 937 is printed page 907. Across physical pages 33–988, all 934 extractable numeric footers matched **physical page minus 30**; 22 pages had no extractable numeric footer. Early temporary extracts used an incorrect minus-32 offset; those labels are not used here.

This is a **section-level coverage audit with targeted source checks**, not a line-by-line verification of every listing, sidebar, exercise, historical observation, or further-reading item. The map records conceptual coverage, not full reproduction. Runtime tests are a separate check and do not establish source fidelity or static type correctness.

## Findings and changes

The earlier notes represented each chapter's main theme but compressed several important source topics too far. The audit added explanations of:

- Chapter 4's Unicode database, character-name search, numeric classifications, and dual-mode regular expressions.
- Chapter 5's builder inspection APIs and the difference between annotations and attribute creation.
- Chapters 8 and 15's operation-based generic constraints and the relationships expressed by overloads.
- Chapter 11's positional class patterns and Chapter 13's `Tombola` implementation/virtual-subclass distinction.
- Chapter 17's callable/sentinel iteration, generator type parameters, and returning classic coroutines.
- Chapter 18's parser, environment mutation, lexical closures, and context-manager failure path.
- Chapter 19's queue-based worker termination protocol and its worker-crash limitation.
- Chapter 21's low-level TCP server, async generators/types, and runtime-independent async protocols.
- Chapters 22–24's linked-record property progression, reusable validation hierarchy, and `Checked`, `MetaBunch`, and `AutoConst` examples.

Additional checkpoints in every chapter connect the source's examples to the local explanations. These additions do not replace the existing exercises or designated executable examples.

## How to read the map

Each chapter entry lists the substantive source sections with printed **start pages**. “Local coverage” names the corresponding explanations; “Condensed” tells you what still requires the book. “What's New,” chapter summaries, and further reading were used as orientation/checks but are not reproduced as separate study topics.

### Chapter 1

[Local summary](chapter-01-python-data-model-summary.md) · Book chapter starts p. 3

- **Source map:** A Pythonic Card Deck (5); How Special Methods Are Used (8), including numeric emulation, representations, truth values, and the Collection API; Overview of Special Methods (15); Why `len` Is Not a Method (17).
- **Local coverage:** Data-model overview, deck protocol, lookup/truth-value rules, collection contracts, and numeric `Vector` checkpoint.
- **Condensed:** The complete special-method tables and every intermediate deck/vector session. The standalone deck is a local exercise, not the complete source listing.

### Chapter 2

[Local summary](chapter-02-array-of-sequences-summary.md) · Book chapter starts p. 21

- **Source map:** Built-In Sequences (22); Comprehensions/Generator Expressions (25); Tuples (30); Unpacking (35); Sequence Patterns (38); Slicing (47); Sequence `+`/`*` (50); Augmented Assignment (53); Sorting (56); Alternatives to Lists (59).
- **Local coverage:** Sequence taxonomy, Cartesian products, tuple roles, starred/nested unpacking, interpreter patterns, slicing/Ellipsis, aliasing puzzle, sorting, arrays, memory views, NumPy, and deques/queues.
- **Condensed:** NumPy sessions, binary-file and memory-view experiments, and the first interpreter listing. Chapter 18 explains the interpreter's larger structure; neither summary reproduces the full program.

### Chapter 3

[Local summary](chapter-03-dictionaries-and-sets-summary.md) · Book chapter starts p. 77

- **Source map:** Modern `dict` Syntax (78); Mapping Patterns (81); Mapping API (83); Missing Keys (90); `dict` Variants (95); Immutable Mappings (99); Views (101); Hash-Table Consequences (102); Set Theory (103); Set Implementation/Operations (107); Set Operations on Views (110).
- **Local coverage:** Comprehensions/merging, hashability, `setdefault`/`defaultdict`/`__missing__`, `UserDict`, ordered/layered/counting/persistent mappings, live proxies/views, and set algebra.
- **Condensed:** Word-index construction variants, all mapping/set method tables, and detailed shelf sessions. Persistence and pickle cautions are labeled API guidance.

### Chapter 4

[Local summary](chapter-04-unicode-text-versus-bytes-summary.md) · Book chapter starts p. 117

- **Source map:** Character Issues (118); Byte Essentials (120); Encoders/Decoders (123); Encoding Problems (125); Text Files (131); Normalization (140); Sorting (148); Unicode Database (150); Dual-Mode APIs (155).
- **Local coverage:** Encodings/error policy/BOM, Unicode sandwich, configuration-dependent file defaults, normalization versus lossy matching, collation, character-name search/numeric metadata, regex and filesystem text/bytes distinctions.
- **Condensed:** Encoding-detector and platform-specific sessions, complete `cf.py`, and third-party collation setup. Grapheme segmentation and Python 3.15 defaults are supplements, not claims about the book's API baseline.

### Chapter 5

[Local summary](chapter-05-data-class-builders-summary.md) · Book chapter starts p. 163

- **Source map:** Builder Overview (164); Classic Named Tuples (169); Typed Named Tuples (172); Type Hints 101 (173); More About Dataclasses (179); Data Classes as a Code Smell (190); Class Patterns (192).
- **Local coverage:** Builder trade-offs/inspection/default/copy APIs, annotation semantics, field options, post-init, `ClassVar`/`InitVar`, Dublin Core resource design, scaffolding/interchange uses, positional/keyword patterns.
- **Condensed:** The full `Resource` metadata schema and representation listing; every builder comparison session. Runtime builder behavior is separate from static annotation checking.

### Chapter 6

[Local summary](chapter-06-object-references-mutability-summary.md) · Book chapter starts p. 201

- **Source map:** Variables Are Not Boxes (202); Identity/Equality/Aliases (204); Shallow Copies (208); Parameters as References (213); `del`/Garbage Collection (219); Immutable-Object Tricks (221).
- **Local coverage:** Identity, nested mutability, shallow/deep copy and memoization, mutable defaults, caller-owned state, the three bus examples, weak finalization, interning limits, and ownership decisions.
- **Condensed:** Complete object-graph/copy sessions. Extensive weak-reference material is delegated to the companion website by the book itself; these notes do not pretend to supply it.

### Chapter 7

[Local summary](chapter-07-functions-as-first-class-objects-summary.md) · Book chapter starts p. 231

- **Source map:** Functions as Objects (232); Higher-Order Functions (234); Anonymous Functions (236); Callable Flavors (237); Callable Types (239); Parameter Kinds (240); Functional-Programming Packages (243).
- **Local coverage:** Function objects, comprehension alternatives, callable state, `tag` signatures, positional/keyword-only binding, `operator` factories, and `partial`.
- **Condensed:** Every callable demonstration and functional helper session. `inspect.signature` practice extends the chapter's parameter discussion rather than being a substitute for its `tag` example.

### Chapter 8

[Local summary](chapter-08-type-hints-in-functions-summary.md) · Book chapter starts p. 253

- **Source map:** Gradual Typing (254); Typing in Practice (255); Operation-Based Types (260); Annotation Types (266), including collection/tuple/mapping/iterable generics, TypeVars, protocols, callables, and `NoReturn`; Special Parameters (295); Typing and Testing (296).
- **Local coverage:** Progressive checking, `Any` versus `object`, optional values, collection contracts, type relationships/constraints/bounds, comparison/hashability requirements, callable variance, and variadic annotations.
- **Condensed:** Full `show_count`, geohash, `columnize`, `zip_replace`, `sample`, `mode`, and `top` listings and checker outputs. The checkpoints explain their operation contracts; their implementations are not all reproduced or statically tested here.

### Chapter 9

[Local summary](chapter-09-decorators-and-closures-summary.md) · Book chapter starts p. 303

- **Source map:** Decorators 101 (304); Execution Timing (306); Registration (308); Scope (308); Closures (311); `nonlocal` (315); A Simple Decorator (317); Standard-Library Decorators (320); Parameterized Decorators (329).
- **Local coverage:** Import/call phases, closure cells/late binding, stacking, wrapper metadata, memoization limits, ABC-based single dispatch, factory-based and class-based clock configuration.
- **Condensed:** Every clock variant/formatting option and all `htmlize` registrations. The local timing wrapper is a runnable teaching example, not the full source clock implementation.

### Chapter 10

[Local summary](chapter-10-design-patterns-first-class-functions-summary.md) · Book chapter starts p. 341

- **Source map:** Refactoring Strategy (342); Decorator-Enhanced Strategy (353); Command (355).
- **Local coverage:** Classical/function strategies, actual source promotion rules, best-discount policy, module/name-based discovery versus explicit registration, bound-method commands/macros, state/undo trade-offs.
- **Condensed:** Full customer/cart/order classes and all discovery implementations. The standalone exercise deliberately uses a smaller order model and different eligibility rules, explicitly distinguished from the book.

### Chapter 11

[Local summary](chapter-11-pythonic-object-summary.md) · Book chapter starts p. 363

- **Source map:** Representations (364); Vector Redux (365); Alternative Constructor (368); Class/Static Methods (369); Formatting (370); Hashable Vector (374); Positional Patterns (377); Complete Vector Listing (378); Private Attributes (382); Slots (384); Class-Attribute Overrides (389).
- **Local coverage:** Representations/bytes, alternate constructors, formatting, stable equality/hash, properties, `__match_args__`, name mangling, slot trade-offs, and subclass type-code policy.
- **Condensed:** Complete version-3 `Vector2d`, every polar-format example, and platform-specific slot memory measurements. The standalone value object is not the serialized vector class.

### Chapter 12

[Local summary](chapter-12-special-methods-sequences-summary.md) · Book chapter starts p. 397

- **Source map:** User-Defined Vector (398); Vector Take 1 (399); Duck Typing (402); Slicing (403); Dynamic Attributes (407); Hash/Faster Equality (411); Formatting (418).
- **Local coverage:** Progressive sequence design, integer/slice normalization, tuple selections, component shortcuts/write policy, length-aware zipped equality, reduction-based hashing, and hyperspherical formatting structure.
- **Condensed:** Complete successive vector classes and angle mathematics/tests. The local standalone sequence wrapper isolates indexing and slicing rather than implementing every vector feature.

### Chapter 13

[Local summary](chapter-13-interfaces-protocols-abcs-summary.md) · Book chapter starts p. 431

- **Source map:** Typing Map (432); Protocol Kinds (434); Programming Ducks (435); Goose Typing (442), including ABC implementations, registration, and structural hooks; Static Protocols (466), including runtime limitations and numeric contracts.
- **Local coverage:** Four compatibility styles, sequence fallback/monkey patching, ABC mixins, `Tombola`/virtual-subclass mechanics, small static protocols, runtime checks, and numeric-interface limitations.
- **Condensed:** Full `Tombola` implementations and shared test suite, and every `SupportsDouble`/`SupportsComplex` checker session. Recognized membership is not proof of semantic correctness.

### Chapter 14

[Local summary](chapter-14-inheritance-summary.md) · Book chapter starts p. 487

- **Source map:** `super` (488); Built-In Subclass Pitfalls (490); Multiple Inheritance/MRO (494); Mixins (500); Real-World Hierarchies (502); Inheritance Guidelines (510).
- **Local coverage:** Cooperative delegation/init, built-in override bypass, C3/MRO, uppercase mapping mixin order, ABC/server/Django/Tkinter examples, composition and extension-point guidelines.
- **Condensed:** Full framework hierarchy diagrams and mixin listings; the standalone cooperative chain is intentionally small.

### Chapter 15

[Local summary](chapter-15-more-type-hints-summary.md) · Book chapter starts p. 519

- **Source map:** Overloads (520); `TypedDict` (526); Casting (534); Runtime Annotations (537); Generic Class (541); Variance (544); Generic Static Protocol (552).
- **Local coverage:** `max` overload relationships, external-data validation versus static promises, annotation resolution cautions, `LottoBlower` generic relationships, producer/consumer variance, and `RandomPicker` interface design.
- **Condensed:** All `max` overloads, complete JSON/book-record examples, and generic lottery/dispenser/trash-can implementations. `ParamSpec`, `NotRequired`, and newer annotation evaluation guidance supplement source coverage.

### Chapter 16

[Local summary](chapter-16-operator-overloading-summary.md) · Book chapter starts p. 561

- **Source map:** Operator Rules (562); Unary Operators (563); Vector Addition (566); Scalar Multiplication (572); Matrix Operator (574); Arithmetic Dispatch (576); Comparisons (577); Augmented Assignment (580).
- **Local coverage:** Unsupported operands/reflected dispatch, unary Decimal/Counter behavior, vector dimension policies, dot product, rich comparison fallbacks, and `AddableBingoCage` versus immutable-result operators.
- **Condensed:** Complete expanded vector/cage classes and every dispatch session. `pathlib` examples are additional applications; the standalone fixed-size point uses its own explicit dimension contract.

### Chapter 17

[Local summary](chapter-17-iterators-generators-coroutines-summary.md) · Book chapter starts p. 593

- **Source map:** Word Sequence (594); `iter` (596); Iterables/Iterators (599); `Sentence.__iter__` Versions (603); Lazy Sentences (610); Generator Expressions (613); Arithmetic Progression (615); Standard Generators (619); Reductions (630); `yield from` (632); Generic Iterable Types (639); Classic Coroutines (641).
- **Local coverage:** Separate iterator state, lazy tokenization, callable/sentinel iteration, progression rounding, generator helper categories/reductions, delegation/tree traversal concept, type parameters, priming, sending, and final return values.
- **Condensed:** All five `Sentence` implementations, full `itertools` tables, tree traversal, and returning-averager delegation listings. Detailed `.throw()` coverage is referred to the companion website by the book too.

### Chapter 18

[Local summary](chapter-18-with-match-else-summary.md) · Book chapter starts p. 657

- **Source map:** Context Managers (658); `lis.py` Pattern-Matching Case Study (669), including syntax, parser, environments, REPL, evaluator, closures, and OR patterns; Loop/Try `else` (687).
- **Local coverage:** Enter/exit/suppression, generator cleanup and the `LookingGlass` failure path, context utilities, AST pipeline, `ChainMap` lookup versus `change`, lexical `Procedure` closures, guards/special forms, and normal-completion `else`.
- **Condensed:** Full interpreter, Scheme sample programs, and all evaluator cases. The earlier evaluator block is explicitly an incomplete sketch. Production interpreter validation is outside this summary.

### Chapter 19

[Local summary](chapter-19-concurrency-models-summary.md) · Book chapter starts p. 695

- **Source map:** Big Picture/Jargon (696–697); Concurrent Hello World (701); GIL Impact (713); Homegrown Process Pool (716); Multicore Survey (725).
- **Local coverage:** Spinner supervision, concurrency versus parallelism, shared versus serialized state, GIL bottlenecks, prime-worker queues/poison pills/completion counting, timing interpretation, native computation, servers, and distributed queues.
- **Condensed:** Complete spinner/pool scripts and hardware-dependent benchmarks; individual platform/product surveys. Free-threaded CPython is a later supplement. The small manual pool is not presented as crash-safe production infrastructure.

### Chapter 20

[Local summary](chapter-20-concurrent-executors-summary.md) · Book chapter starts p. 743

- **Source map:** Concurrent Downloads (744); Executor Processes (754); `Executor.map` Experiment (758); Progress/Error-Handling Downloads (762).
- **Local coverage:** Futures, submission/completion, ordered versus completion-order results, process requirements, prime-checker refactor, input context for errors, expected HTTP outcomes, progress counters, and queue/cancellation limits.
- **Condensed:** Complete `flags`/`flags2` modules, tqdm setup, and timing runs. The network-free standalone tests exercise executor behavior, not HTTPX integration. `buffersize` is a Python 3.14 supplement.

### Chapter 21

[Local summary](chapter-21-asynchronous-programming-summary.md) · Book chapter starts p. 775

- **Source map:** Definitions (777); Domain Probing (778); Awaitables (781); Async Downloads (782); Async Context Managers (786); Enhanced Downloader (787); Executor Delegation (797); Servers (799); Async Iteration (811); Curio (821); Async Types (824); Performance Model (825).
- **Local coverage:** Native coroutine lifecycle, reading async code, concurrency/throttling, multiple-request workflow, blocking offload, FastAPI versus TCP streams, server lifetime, domain async generators/comprehensions, async context utilities, generic async types, runtime independence, and CPU traps.
- **Condensed:** Complete HTTPX/aiofiles downloader and FastAPI/TCP services, multi-request flag metadata code, and Curio implementation. Modern `TaskGroup`/timeout exercises are separate from the book's baseline. Standalone validation requires no network and does not test these service sketches.

### Chapter 22

[Local summary](chapter-22-dynamic-attributes-properties-summary.md) · Book chapter starts p. 835

- **Source map:** Dynamic Data Wrangling (836); Computed Properties (845); Property Validation (857); Property Semantics (860); Property Factory (865); Deletion (868); Attribute APIs (869).
- **Local coverage:** `FrozenJSON`, invalid names and `__new__`, schedule relationship resolution, property precedence, bespoke versus dictionary caching, validating factories, deletion/docs, and attribute-lookup contracts.
- **Condensed:** Complete schedule feed/loaders and all five computed-property versions. Cache ownership/concurrency cautions are practical extensions; API details should be checked against the chosen Python version.

### Chapter 23

[Local summary](chapter-23-attribute-descriptors-summary.md) · Book chapter starts p. 879

- **Source map:** Attribute-Validation Descriptors (880); Overriding/Nonoverriding Cases (892); Methods as Descriptors (898); Usage Tips (900); Documentation/Deletion (902).
- **Local coverage:** Storage ownership, automatic naming, `Validated`/`Quantity`/`NonBlank`, read/write precedence including a write-only descriptor, class replacement, method binding, and managed deletion/docs.
- **Condensed:** All successive bulk-food modules and tracing-descriptor sessions. The local descriptor tests initialization and rejected assignment without claiming to reproduce every descriptor variant.

### Chapter 24

[Local summary](chapter-24-class-metaprogramming-summary.md) · Book chapter starts p. 907

- **Source map:** Classes as Objects (908); `type` Factory (909); Record Factory (911); `__init_subclass__` (914); Class Decorators (922); Evaluation Timing (925); Metaclasses (931), including `MetaBunch`; Metaclass `Checked` (942); Real-World Constraints (947); `__prepare__` Hack (950); Wrap-Up (952).
- **Local coverage:** Class objects/factories, creation order, annotated constructor-based fields, inherited versus explicit enhancement, pre-creation slots, `MetaBunch`, final `CheckedMeta`, one-effective-metaclass compatibility, and `AutoConst`'s missing-key namespace.
- **Condensed:** Complete builder implementations, detailed evaluation-time output experiments, and full real-world metaclass discussions. The standalone registry demonstrates hooks/descriptors, not a general runtime type validator or `Enum` replacement.

## Remaining boundaries

The chapter summaries now include the important concepts and named example mechanisms identified in this audit. They remain study notes: detailed code evolution, exhaustive API tables, platform measurements, mathematical derivations, sidebars, and bibliographies are intentionally abbreviated as documented above. Consult the book for those details, especially before implementing its interpreter, servers, process pool, or class builders.

Modern Python advice is marked separately where introduced. Documentation links refer to live official docs and may describe versions newer than the 2022 text. The designated standard-library examples are local exercises validated on Python 3.12+; a passing runtime assertion does not prove that a type checker accepts a signature, that a third-party sketch runs, or that every source statement has been audited.

Further primary sources: [official companion site](https://www.fluentpython.com/), [second-edition example repository](https://github.com/fluentpython/example-code-2e), and the official Python documentation links in each summary. The supplied PDF is the source of the chapter/page references in this report.
