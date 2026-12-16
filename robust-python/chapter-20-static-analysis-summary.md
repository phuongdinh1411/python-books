# Chapter 20: Static analysis

## Core idea
Static analysis inspects code without running it. Beyond type checking, the chapter covers linters, complexity metrics, and security scanners, and argues they belong in CI so nobody has to police them by hand.

## What is static analysis?
You've already used one: `mypy` is a static analyzer for types. This chapter covers three more classes:
1. Linters: style and common programming mistakes
2. Complexity checkers: code that is too hard to understand
3. Security scanners: known vulnerability patterns

## 1. Linting with Pylint
Pylint catches:
- PEP 8 style violations
- Dead/unreachable code
- Unused variables and imports
- Access violations (private members accessed externally)
- Missing docstrings
- Class cohesion issues (methods that don't use `self`)
- Common programming errors

```bash
pylint my_module.py
```

### Writing a custom Pylint plugin
Pylint is extensible via plugins using its AST visitor interface:
```python
from pylint.checkers import BaseChecker

class MyCustomChecker(BaseChecker):
    name = "my-checker"
    msgs = {
        "W9001": ("Description of the warning", "warning-id", "Long description"),
    }

    def visit_functiondef(self, node):
        # inspect AST nodes and report violations
        ...

def register(linter):
    linter.register_checker(MyCustomChecker(linter))
```
Custom plugins enforce project-specific conventions that generic linters can't know about.

### Other linters
- flake8: lighter than Pylint, with many plugins
- ruff: a linter written in Rust that reimplements flake8, isort, pyupgrade, and many Pylint rules, and runs in well under a second on most repositories; `ruff format` is a Black-compatible formatter
- black: an opinionated formatter, so style is not debated in review

## 2. Complexity checkers

### Cyclomatic complexity
Measures the number of independent paths through code. High complexity = hard to understand and test.

radon, or flake8's built-in McCabe check (`flake8 --max-complexity 10`; ruff rule `C901`):
```bash
radon cc my_module.py -s
```
Complexity grades: A (1-5), B (6-10), C (11-20), D (21-30), E (31-40), F (41+). Target A/B where practical; use the metric to prompt investigation rather than as a correctness verdict.

### Cognitive complexity
A human-oriented metric that accounts for nesting depth and branching in ways cyclomatic complexity doesn't.
- flake8-cognitive-complexity plugin

### Halstead metrics
Measures code volume, vocabulary, difficulty, and effort based on operator/operand counts.
```bash
radon hal my_module.py
```

Rule of thumb: if a function scores badly on complexity metrics, it's a candidate for decomposition.

## 3. Security analysis

### Bandit
Scans for common security vulnerabilities:
```bash
bandit -r my_package/
```
Checks for:
- Use of `eval()` or `exec()` with untrusted input
- Hardcoded passwords and secrets
- Use of weak cryptographic algorithms (MD5, SHA1)
- SQL injection patterns
- Insecure use of `subprocess` (shell injection)
- HTTP instead of HTTPS

### Dependency audits
`pip-audit` (from the Python Packaging Authority) and Safety check installed dependencies against vulnerability databases:
```bash
pip-audit
safety scan      # newer Safety CLI; `safety check` is the deprecated older command
```
Essential in CI: catches vulnerable transitive dependencies.

## Integrating into CI
Static analysis belongs in your CI pipeline, not just local development:
```yaml
# Example GitHub Actions step
- run: |
    ruff check .
    mypy .
    bandit -r src/
    safety check
```
Gate merges on these checks. Add new rules with a baseline so existing violations do not block every merge on day one.

## A practical CI setup

```toml
# pyproject.toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "S", "C901", "SIM", "RUF"]   # pycodestyle, pyflakes, isort, bugbear, pyupgrade, bandit, complexity
ignore = ["S101"]                                                 # allow assert in tests

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S"]
```

```yaml
# .pre-commit-config.yaml: the same checks run locally before each commit
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
```

Ruff's `S` rules reimplement most of Bandit, so many teams drop a separate Bandit step. Run `mypy` and `pip-audit` in CI as well.

## Interview questions

1. What do you run in CI before merge, and why each?
   <details><summary>Answer</summary>

   A formatter check (no style debates in review), a linter (likely bugs such as unused variables, mutable defaults, bare `except`), a typechecker (contract errors between modules), unit tests, and a dependency audit (known vulnerabilities). Each is fast and catches a different class of problem; together they leave reviewers free to look at design.

   </details>

2. How do you introduce a new lint rule into a large existing codebase?
   <details><summary>Answer</summary>

   Turn it on with a baseline: fix what can be auto-fixed, suppress the existing violations per file or per line with a tracking note, and fail CI only on new violations. Then reduce the baseline gradually, ideally when someone touches the file anyway.

   </details>
