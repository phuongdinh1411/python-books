# Robust Python: learner guide

[All books](../README.md)

## The book in one minute

The book asks how code can state its intent so that later changes are safe. Its answer: choose meaningful types, enforce constraints at boundaries, design interfaces that subtypes can honor, manage dependencies, and test behavior in several complementary ways.

The mental model is a pipeline: untrusted input, then validated domain values, then small operations behind explicit interfaces, then observable, tested outcomes.

The theme is maintainability, not annotating everything. Static checking, runtime validation, encapsulation, and tests each protect against different mistakes.

The book's examples predate several Python releases. Each chapter here notes the newer features that change the advice (PEP 695 generics, `@override`, `assert_never`, Pydantic v2, ruff, mutmut 3) and ends with interview questions.

## For the WorldQuant interview

The [Senior Software Engineer posting](https://job-boards.greenhouse.io/worldquant/jobs/4672066006) asks for "mypy/type annotations" and pytest, design patterns and software architecture "applied in production, not just theory", and testing and CI/CD as engineering practices. This book is the best source in this repository for all three:

| Posting topic | Where |
|---|---|
| mypy and type annotations | Ch. 3 to 7, including variance, exhaustiveness, and a strict mypy configuration |
| Data validation at boundaries (FastAPI uses pydantic) | Ch. 14, with Pydantic v2 and when not to validate per row |
| Design patterns and architecture | Ch. 12 (LSP), 13 (protocols), 15 to 19 (extension, dependencies, composition, events, plugins) |
| Event-driven architecture | Ch. 18, linked to Pillar 7 of the [data engineering course](../data-engineering/07-streaming-data/README.md) |
| Testing and CI/CD | Ch. 20 (ruff, pre-commit, audits), 21 (pytest), 23 (properties for data code), 24 (mutation testing) |

Study order before an interview: Ch. 4, 5, 9, 13, 14, 12, 16, 18, 21, 23, then the rest. Pair it with [Effective Python](../effective-python/README.md) for the language internals and concurrency side.

## Quick route (30 to 45 minutes)

1. [Ch. 1: Intent](chapter-01-introduction-to-robust-python-summary.md): understand the book's purpose.
2. [Ch. 4: Constraints](chapter-04-constraining-types-summary.md): model valid alternatives and missing values.
3. [Ch. 9: Data classes](chapter-09-user-defined-types-data-classes-summary.md): name domain data.
4. [Ch. 13: Protocols](chapter-13-protocols-summary.md): depend on required behavior rather than concrete implementations.
5. [Ch. 14: Runtime validation](chapter-14-runtime-checking-with-pydantic-summary.md): check external input.
6. [Ch. 21: Test strategy](chapter-21-testing-strategy-summary.md) and [Ch. 23: Properties](chapter-23-property-based-testing-summary.md): check outcomes and invariants.

If typing is new, read Ch. 2 and 3 first. If a codebase is already typed, prioritize Ch. 11 to 19 on interfaces and change.

## Chapter map

### Types and adoption

| Chapter | What to retain |
|---|---|
| [1: Introduction](chapter-01-introduction-to-robust-python-summary.md) | Robustness starts with communicating intent |
| [2: Python types](chapter-02-introduction-to-python-types-summary.md) | Runtime behavior and semantic meaning are different roles |
| [3: Annotations](chapter-03-type-annotations-summary.md) | Hints enable static checks; Python does not enforce them automatically |
| [4: Constraining types](chapter-04-constraining-types-summary.md) | Model alternatives, missing values, distinct IDs, and constants |
| [5: Collection types](chapter-05-collection-types-summary.md) | Describe both stored data and required operations |
| [6: Typechecker configuration](chapter-06-customizing-your-typechecker-summary.md) | Choose useful checks and progressively increase strictness |
| [7: Practical adoption](chapter-07-adopting-typechecking-practically-summary.md) | Start with high-risk, frequently changed code, not a rewrite of everything |

### Domain values and interfaces

| Chapter | What to retain |
|---|---|
| [8: Enums](chapter-08-user-defined-types-enums-summary.md) | Name a closed set of domain choices |
| [9: Data classes](chapter-09-user-defined-types-data-classes-summary.md) | Group named fields; distinguish frozen from deeply immutable |
| [10: Classes](chapter-10-user-defined-types-classes-summary.md) | Establish and preserve invariants through all mutation paths |
| [11: Interfaces](chapter-11-defining-your-interfaces-summary.md) | Design from call sites and use natural Python protocols |
| [12: Subtyping](chapter-12-subtyping-summary.md) | Preserve the parent contract, not merely structural similarity |
| [13: Protocols](chapter-13-protocols-summary.md) | Structural interfaces support unrelated implementations |
| [14: Pydantic](chapter-14-runtime-checking-with-pydantic-summary.md) | Parse and validate at boundaries; know when coercion hides bad input |

### Designing for change

| Chapter | What to retain |
|---|---|
| [15: Extensibility](chapter-15-extensibility-summary.md) | Add extension points only where variation justifies them |
| [16: Dependencies](chapter-16-dependencies-summary.md) | Recognize import, behavioral, and ordering dependencies |
| [17: Composability](chapter-17-composability-summary.md) | Separate reusable mechanism from application policy |
| [18: Events](chapter-18-event-driven-architecture-summary.md) | Decouple reactions, but design delivery, ordering, and failures |
| [19: Plugins](chapter-19-pluggable-python-summary.md) | Keep extension contracts small, stable, and validated |

### Verifying behavior

| Chapter | What to retain |
|---|---|
| [20: Static analysis](chapter-20-static-analysis-summary.md) | Automate useful type, lint, complexity, and security checks |
| [21: Test strategy](chapter-21-testing-strategy-summary.md) | Spend test effort according to risk; prefer behavioral assertions |
| [22: Acceptance testing](chapter-22-acceptance-testing-summary.md) | Agree with stakeholders on examples of success |
| [23: Property-based testing](chapter-23-property-based-testing-summary.md) | Search generated inputs for violations; shrinking aids diagnosis |
| [24: Mutation testing](chapter-24-mutation-testing-summary.md) | Ask whether tests detect changes, not just execute lines |

## Do not confuse

- Annotated vs. validated: `TypedDict`, `NewType`, and `Literal` do not check external data at runtime.
- `list[float]` vs. `Sequence[float]`: a `list[int]` is accepted by the second and rejected by the first, because mutable containers are invariant.
- Optional vs. optional argument: `T | None` means the value may be `None`; a default determines whether a caller may omit the argument.
- Frozen vs. deeply immutable: frozen dataclass fields cannot normally be reassigned, but a list field can still mutate.
- Protocol presence vs. signature validation: `runtime_checkable` is a shallow runtime check; a static checker verifies compatible method signatures.
- Coverage vs. correctness: executing a line does not show that an assertion checks its effect. Mutation testing adds evidence, not proof.

## Practice (15 to 25 minutes)

Model an order and inject a notification dependency:

```python
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Order:
    quantity: int

    def __post_init__(self):
        if self.quantity < 1:
            raise ValueError("quantity must be positive")

class Notifier(Protocol):
    def send(self, message: str) -> None: ...

def confirm(order: Order, notifier: Notifier) -> None:
    notifier.send(f"Confirmed {order.quantity} items")

class RecordingNotifier:
    def __init__(self):
        self.messages: list[str] = []

    def send(self, message: str) -> None:
        self.messages.append(message)

notifier = RecordingNotifier()
confirm(Order(2), notifier)
assert notifier.messages == ["Confirmed 2 items"]
```

Add tests rejecting zero and negative quantities. Explain why `quantity: int` alone would not reject zero. If input comes from JSON, add a validated boundary model rather than relying on the dataclass annotation to check runtime types.

## Self-check

1. What belongs in runtime validation rather than static typing?
2. How would a subclass strengthen a precondition and violate substitutability?
3. Which kind of dependency makes `connect`, `query`, `close` a required order, and how can you encode it?
4. Why might a surviving mutant not justify a new test?
5. Why would you not build one pydantic model per row for a ten-million-row file?

Answer cues: external types and value ranges; accepting fewer inputs than the parent accepted; a temporal dependency, encoded with a context manager or a separate connected object; the mutant may behave the same for every valid input; per-object cost dominates, so validate the table with vectorized checks.
