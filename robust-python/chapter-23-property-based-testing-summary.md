# Chapter 23: Property-based testing

## Core idea
Traditional tests check specific examples. Property-based testing checks that invariants hold for *any* input a generator can produce, discovering edge cases you'd never think to write manually.

## The limitation of example-based tests
```python
def test_meal_recommendation():
    meal = recommend_meal(target_calories=900)
    assert meal.total_calories < 900
```
This tests one scenario. What about `target_calories=1`, `999999`, `-1`, `0`? Each could behave differently. Writing all those cases manually is impractical. Property-based testing automates this.

## Property-based testing with Hypothesis
Hypothesis generates test inputs automatically and searches for inputs that violate your properties (invariants):

```python
from hypothesis import given, strategies as st

@given(st.integers(min_value=1, max_value=5000))
def test_meal_recommendation_under_target(target_calories: int):
    meal = recommend_meal(target_calories=target_calories)
    assert meal.total_calories < target_calories
```
- Hypothesis runs the test on 100 generated examples by default (`@settings(max_examples=...)` changes it), biased toward boundary values such as 1 and 5000
- If it finds a failing input, it shrinks toward a simpler failing case (not a proof of the globally smallest input)
- Saved failures can be replayed through the example database; keep critical regressions as explicit examples/tests too

## What Hypothesis adds

### Shrinking
When Hypothesis finds a failing input, it automatically simplifies it:
Hypothesis reports only the shrunk case, for example `Falsifying example: test_meal_recommendation_under_target(target_calories=3)`, even if the first failure it found was 3847. A small failing input is much easier to debug.

### Falsifying example database
Hypothesis stores previously failing examples in `.hypothesis/` and always reruns them, ensuring regressions are caught even if the random seed changes.

### Contrast with traditional tests
| | Example-Based | Property-Based |
|---|---|---|
| Inputs | Hand-chosen | Auto-generated |
| Edge cases | Easy to miss | Systematically explored |
| Failure messages | At the chosen input | At the smallest failing input |
| Coverage | Limited | Broad |
| Writing effort | Grows with every case you add | Thinking up a good property takes effort; generating cases is free |

## Getting the most out of Hypothesis

### Hypothesis strategies
Strategies are generators for test data:

| Strategy | Generates |
|---|---|
| `st.integers(min_value=0)` | Non-negative integers |
| `st.text()` | Unicode strings |
| `st.floats(allow_nan=False, allow_infinity=False)` | Finite floats |
| `st.lists(st.integers(), min_size=1)` | Non-empty integer lists |
| `st.one_of(st.integers(), st.text())` | Either an int or a string |
| `st.builds(MyClass, field=st.integers())` | Instances of MyClass |
| `st.from_type(MyDataclass)` | Inferred from type hints |

Compose strategies for complex inputs:
```python
@given(st.lists(st.integers(min_value=0, max_value=1_000_000), min_size=1, max_size=100))
def test_average_is_within_bounds(values: list[int]):
    result = average(values)
    assert min(values) <= result <= max(values)
```

This bounded-integer strategy keeps a simple float-based average away from infinity and overflow. If arbitrary floats are part of the API, test NaN, infinity, overflow, and rounding behavior separately with an explicit numerical contract.

### Generating algorithms (stateful testing)
Hypothesis `RuleBasedStateMachine` tests stateful systems:
```python
from collections import deque
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule, initialize, precondition

class QueueMachine(RuleBasedStateMachine):
    @initialize()
    def init(self):
        self.queue = deque()
        self.model = []

    @rule(value=st.integers())
    def enqueue(self, value):
        self.queue.append(value)
        self.model.append(value)

    @precondition(lambda self: bool(self.model))
    @rule()
    def dequeue(self):
        assert self.queue.popleft() == self.model.pop(0)

TestQueue = QueueMachine.TestCase  # enables unittest/pytest discovery
```
Hypothesis generates sequences of operations and finds sequences that break invariants.

## What makes a good property?
- Invariants: a value is always within bounds
- Round-trip properties: `decode(encode(x)) == x`
- Idempotent properties: `f(f(x)) == f(x)` (e.g., sorting)
- Commutativity: `f(a, b) == f(b, a)` (e.g., addition)
- Metamorphic properties: `result_with_discount <= result_without_discount`

## Properties that fit data code

```python
from hypothesis import given, strategies as st

rows = st.lists(
    st.tuples(st.integers(1, 50), st.integers(0, 10), st.floats(0, 1e6, allow_nan=False)),
    max_size=200,
)   # (key, sequence number, value)

@given(rows)
def test_dedup_is_idempotent(batch):
    once = latest_by_key(batch)
    assert latest_by_key(once) == once

@given(rows)
def test_dedup_keeps_one_row_per_key(batch):
    out = latest_by_key(batch)
    assert len(out) == len({key for key, _, _ in batch})

@given(rows, st.randoms())
def test_dedup_ignores_input_order(batch, rnd):
    shuffled = batch[:]
    rnd.shuffle(shuffled)
    assert sorted(latest_by_key(shuffled)) == sorted(latest_by_key(batch))
```

The last test fails if two rows share a key and a sequence number, which is exactly the tie a real feed eventually produces. Other good properties for pipeline code: a round trip through Parquet or JSON returns the same data, a fast vectorized implementation matches a slow obvious one, and splitting a batch in two and processing both halves gives the same result as processing it whole.

## Interview questions

1. Give three properties you could test for a deduplication function.
   <details><summary>Answer</summary>

   Idempotence (running it twice equals running it once), one output row per key, and independence from input order. A fourth: every output row appears in the input. Each catches a different class of bug, and the order property usually exposes unhandled ties.

   </details>

2. When is property-based testing not worth it?
   <details><summary>Answer</summary>

   When you cannot state a property that is simpler than the implementation, or when inputs are expensive to generate and run (a full Spark job per example). Then a handful of carefully chosen examples, or a test oracle on small samples, is the better use of time.

   </details>
