# Chapter 16: Dependencies

## Core idea
Every codebase is a graph of dependencies, and some of them never appear in an import statement. The chapter names three kinds (physical, logical, and temporal) and shows tools for seeing the graph.

## Relationships
A dependency exists when one piece of code requires another to behave in a specific way. Dependencies provide code reuse but introduce coupling, a change in the depended-upon code can break everything that depends on it.

## Three types of dependencies

### 1. Physical dependencies
The most visible: module A imports module B.
```python
# module_a.py
from module_b import SomeClass
```
- Creates a hard link: `module_a` cannot run without `module_b`
- Risks: circular imports, slow import chains, tight coupling
- Manage by: keeping dependencies directional (no cycles), using dependency injection

Dependency inversion: depend on abstractions, not concretions:
```python
# Bad: depends on a specific class
class OrderProcessor:
    def __init__(self):
        self._notifier = EmailNotifier()  # hard dependency

# Good: depends on an abstraction
class OrderProcessor:
    def __init__(self, notifier: Notifier):
        self._notifier = notifier  # injected dependency
```

### 2. Logical dependencies
Subtler: module A doesn't import module B, but A relies on B's behavior:
- A assumes B will always return a sorted list
- A assumes B's global state is in a certain condition
- Not visible in imports; only discovered when things break

Manage by: making assumptions explicit via types, assertions, and documentation; minimizing shared mutable state.

### 3. Temporal dependencies
The trickiest: code must execute in a specific order:
```python
db.connect()    # must come before
db.query(...)   # must come before
db.close()      # must come last
```
If the order is violated, bugs or errors occur: but nothing in the type system prevents it.

Manage by: using context managers, builder patterns, or state machines to enforce ordering structurally.

## Visualizing your dependencies

### Visualizing packages
Use `pipdeptree` to see your third-party dependency tree:
```bash
pipdeptree
```
Spot transitive dependencies and version conflicts.

### Visualizing imports
Use `pydeps` to graph module-level imports (and `import-linter`, below, to enforce the direction you want):
```bash
pydeps my_package
```
Visualize as a directed graph; look for cycles and unexpected edges.

### Visualizing function calls
Use `pycallgraph2` to generate a runtime call graph:
- Shows which functions call which
- Helps identify hot spots and unexpected coupling

### Interpreting your dependency graph
Healthy signs:
- Directed acyclic graph (DAG): no cycles
- Layered architecture: keep dependency direction explicit. With dependency inversion, business logic depends on owned abstractions while infrastructure implements them, not simply "high-level imports low-level".
- Few long-range edges: isolated modules with well-defined interfaces

Danger signs:
- Cycles: mutual imports indicate tight coupling
- Hub nodes: one module imported by everything: a change there ripples everywhere
- Violation of layer boundaries: business logic importing infrastructure details

## Enforcing the layers

`import-linter` turns the intended dependency direction into a CI check:

```toml
# pyproject.toml
[tool.importlinter]
root_package = "pipeline"

[[tool.importlinter.contracts]]
name = "Layers"
type = "layers"
layers = [
    "pipeline.jobs",        # may import everything below
    "pipeline.domain",      # business rules
    "pipeline.adapters",    # Postgres, S3, vendor clients
]
# Note: with dependency inversion, adapters implement interfaces defined in domain,
# so many teams put adapters above domain instead. Pick one direction and enforce it.

[[tool.importlinter.contracts]]
name = "Domain does not depend on infrastructure libraries"
type = "forbidden"
source_modules = ["pipeline.domain"]
forbidden_modules = ["psycopg", "boto3", "requests"]
```

Run `lint-imports` in CI. A new import that crosses a boundary then fails the build instead of turning up a year later as a circular import.

## Interview questions

1. Give an example of a temporal dependency and how to remove it.
   <details><summary>Answer</summary>

   `client.connect()` must be called before `client.query()`, and `close()` after. Callers can get the order wrong and nothing stops them. A context manager (`with Client() as c:`) acquires and releases in the right order; alternatively `connect()` returns a separate `Connection` object, so `query` simply cannot be called on an unconnected client.

   </details>

2. What is dependency inversion, and why does it help testing?
   <details><summary>Answer</summary>

   High-level code depends on an interface it owns, and the low-level implementation (database, HTTP client) implements that interface and is passed in. The business logic then has no import of the infrastructure, so tests can pass a fake, and you can swap the infrastructure without touching the logic.

   </details>
