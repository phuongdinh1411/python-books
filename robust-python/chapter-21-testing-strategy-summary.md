# Chapter 21: Testing strategy

## Core idea
Tests are a safety net only if they test the right things and stay cheap to maintain. The chapter treats a test strategy as a plan for spending testing effort where the risk is, and covers the Python mechanics (pytest, fixtures, test doubles) that keep tests cheap.

## Defining your test strategy
A test strategy is a deliberate plan for spending testing effort to mitigate risk. It answers:
- What questions does this system need to answer?
- What tests will answer those questions?
- How often should those tests run?
- Who is responsible for writing them?

Example strategy questions:
- Does the system function as expected? → Unit + acceptance tests, run daily
- Will it perform under load? → Performance tests, run weekly
- Is it secure? → Security audits, ongoing

Every team's strategy will differ: tailor it to your risk profile.

## What is a test?
A test is an executable specification: it defines expected behavior and verifies it automatically. Good tests:
- Are deterministic (same result every run)
- Are independent (don't rely on run order or shared state)
- Are fast (slow tests get skipped)
- Have a single reason to fail (easy to diagnose)

### Test pyramid
```
        /\
       /  \  ← E2E / Acceptance (few, slow, high-confidence)
      /    \
     /      \  ← Integration (moderate)
    /        \
   /          \  ← Unit (many, fast, targeted)
  /____________\
```
Invest heavily in unit tests, moderately in integration, sparingly in E2E.

## Reducing test cost

### AAA testing (arrange, act, assert)
A consistent structure reduces cognitive load:
```python
def test_apply_discount():
    # Arrange
    menu_item = MenuItem(name="Burger", price=10.00)
    discount = Discount(percentage=0.10)

    # Act
    discounted = apply_discount(menu_item, discount)

    # Assert
    assert discounted.price == 9.00
```
- Arrange: set up the system under test and its dependencies
- Act: invoke the behavior being tested
- Assert: verify the outcome

Keep each section small. If Arrange is huge, your code may need dependency injection. If Assert is huge, the test may be doing too much.

### Test doubles
Replace real dependencies with controlled stand-ins:

| Double | Purpose |
|---|---|
| Stub | Returns pre-defined values |
| Mock | Records calls; asserts interactions |
| Fake | Simplified working implementation (in-memory DB) |
| Spy | Records calls but still executes real code |

Python's `unittest.mock` / `pytest-mock`:
```python
def test_notify_on_order(mocker):
    mock_notifier = mocker.Mock(spec=Notifier)
    processor = OrderProcessor(mock_notifier)

    processor.process(order)

    mock_notifier.send.assert_called_once_with("Order confirmed")
```

### pytest best practices
- Use fixtures (`@pytest.fixture`) for reusable setup/teardown
- Use parametrize (`@pytest.mark.parametrize`) to run the same test with multiple inputs
- Keep fixtures small and focused
- Use `conftest.py` for shared fixtures
- Name tests clearly: `test_<what>_when_<condition>_returns_<expected>`

### What not to test
- Private implementation details (test behavior, not internals)
- Third-party library code
- Generated code (auto-generated migrations, etc.)
- Simple attribute accessors with no logic

## pytest features used daily

```python
import pytest

@pytest.fixture
def store(tmp_path):                         # tmp_path: a fresh temporary directory per test
    return ParquetStore(tmp_path)

@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1,234.50", 1234.5), ("-0.5", -0.5), ("0", 0.0)],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == pytest.approx(expected)    # approx for floats

def test_reads_env(monkeypatch):
    monkeypatch.setenv("LAKE_PATH", "/tmp/lake")            # undone after the test
    assert load_settings().lake_path == "/tmp/lake"

def test_rejects_negative():
    with pytest.raises(ValueError, match="negative"):
        parse_amount("-")
```

Fixture scope (`function`, `module`, `session`) controls how often setup runs. Use `session` for expensive resources such as a database container started once, and give each test its own transaction or schema so tests stay independent.

The book's test pyramid is a starting point. For data code, the most valuable tests are often small integration tests that run the real SQL or Spark transform on a handful of rows, because a mocked database cannot tell you that the query is wrong.

## Interview questions

1. What makes a test flaky, and how do you fix it?
   <details><summary>Answer</summary>

   Dependence on things the test does not control: the current time, random seeds, test order, shared state between tests, network calls, timing and sleeps. Fix it by injecting the clock and the random generator, isolating state in fixtures, replacing network calls with fakes, and waiting on conditions instead of sleeping.

   </details>

2. When is mocking the wrong choice?
   <details><summary>Answer</summary>

   When the mock replaces the thing you most need to verify: a mocked database cannot tell you the SQL is wrong, and a mocked HTTP client cannot tell you the request format is wrong. Mock at the edges you do not own and cannot run locally; for databases and brokers, run the real thing in a container.

   </details>

3. How do you test a function that uses the current time?
   <details><summary>Answer</summary>

   Pass the time (or a clock function) in as a parameter with a default, so tests can supply a fixed value. Libraries such as `time-machine` or `freezegun` can patch the clock, but an explicit parameter keeps the dependency visible.

   </details>
