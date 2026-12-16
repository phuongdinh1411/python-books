# Chapter 24: Mutation testing

## Core idea
Mutation testing checks whether your tests would notice a bug. A tool makes small changes to the code (a mutant), runs the tests, and reports the mutants no test caught. Each survivor is either a missing assertion or a change that does not alter behavior.

## What is mutation testing?
1. A tool makes a small, targeted change to your source code: a mutant (e.g., changes `>` to `>=`)
2. Your test suite runs against the mutant
3. If tests fail → the mutant is killed (your tests caught the bug)
4. If tests pass → the mutant survived (your tests missed a real bug pattern)

The goal: kill as many mutants as possible.

### Example mutants
Original code:
```python
def is_valid_age(age: int) -> bool:
    return age >= 0 and age <= 150
```
Possible mutants:
- `age >= 0` → `age > 0` (off-by-one on zero)
- `age <= 150` → `age < 150` (off-by-one on 150)
- `and` → `or` (logical operator change)
- `return True` (constant replacement)

If your tests don't cover `age == 0` or `age == 150`, those mutants survive.

## Mutation testing with mutmut
Version note: mutmut 3 changed the workflow: `mutmut run`, then `mutmut browse` (an interactive viewer) or `mutmut results` and `mutmut show <name>`. The reporting and coverage flags below describe older 2.x workflows. Check your installed version's `mutmut --help` and configuration documentation before using `results`, `html`, `--use-coverage`, or `--paths-to-mutate`; newer versions organize these differently.
```bash
pip install mutmut
mutmut run
mutmut results
```

### Reading results
```
🎉 Killed mutants: 142
🤔 Suspicious mutants: 3
🙁 Survived mutants: 18
```
- Killed: a test failed, so the suite caught the change
- Survived: every test passed, so either an assertion is missing or the mutant is equivalent
- Suspicious: interpretation depends on the mutmut version (often unusually slow runs); inspect details rather than assuming a flaky test

A survivor is not automatically a missing test: some mutants are behaviorally equivalent to the original for valid inputs. Distinguish equivalent mutants from meaningful gaps before adding assertions.

### Fixing surviving mutants
For each survivor, inspect it:
```bash
mutmut show 42
```
Output shows the mutation. Write a test that would catch it:
```python
def test_age_boundary_zero():
    assert is_valid_age(0) == True

def test_age_boundary_150():
    assert is_valid_age(150) == True

def test_age_above_max():
    assert is_valid_age(151) == False
```

### Mutation testing reports
Integrate with coverage reports:
```bash
mutmut run --use-coverage
```
Focuses mutation on lines actually covered: avoids wasting time on dead code.

HTML reports:
```bash
mutmut html
```

## The fallacy of coverage metrics
Code coverage (line/branch coverage) is commonly misused:
- Coverage measures what was executed: not whether the test actually *verified* anything
- 100% coverage with useless assertions (`assert True`) means nothing
- A test can execute a line and make no assertion about its behavior

Mutation testing exposes this: a line may be "covered" but a mutation on it survives because no assertion checks its effect.

> Coverage answers "was this code run?"  
> Mutation testing answers "would a test fail if this code were wrong?"

### Combining coverage and mutation testing
Use both:
1. Coverage to find untested code paths (cheap, fast)
2. Mutation testing to find weakly tested code paths (expensive, slow: run less frequently)

## Adopting mutation testing
Mutation testing is slow: runs the full test suite for every mutant. Practical adoption:
- Run on CI weekly, not every commit
- Target critical modules first (billing, auth, data processing)
- Use `--paths-to-mutate` to scope mutation to high-risk code
- Track mutation score over time as a quality metric alongside coverage

## Interview questions

1. Your team has 95% line coverage. Is the test suite good?
   <details><summary>Answer</summary>

   Not necessarily. Coverage shows which lines ran, not whether any assertion checked what they did. A test that calls a function and asserts nothing raises coverage. Mutation testing on the critical modules, or simply reading the assertions of the tests that cover them, tells you whether the suite would catch a bug.

   </details>

2. How do you fit mutation testing into a normal workflow, given its cost?
   <details><summary>Answer</summary>

   Run it on a schedule (nightly or weekly) rather than on every commit, limit it to critical modules, and review survivors in batches. Some survivors are equivalent mutants that change nothing observable; mark them instead of writing tests for them.

   </details>
