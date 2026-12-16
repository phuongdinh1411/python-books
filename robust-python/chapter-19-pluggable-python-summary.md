# Chapter 19: Pluggable Python

## Core idea
Pluggable code has a stable core with defined extension points where new behavior plugs in. The book's image is a stand mixer: the motor stays the same and the attachments change.

## The goal
You can't predict all future needs. Instead of trying to be prescient, build a solid foundation with well-defined extension points. Future collaborators extend via new plugins, not edits to existing code.

## Pattern 1: Template method pattern
Define a skeleton algorithm in a base class; let subclasses fill in the variable steps:
```python
from abc import ABC, abstractmethod

class MealPreparer(ABC):
    def prepare(self) -> None:       # the template method
        self.gather_ingredients()
        self.cook()
        self.plate()

    def gather_ingredients(self) -> None: ...  # default or abstract

    @abstractmethod
    def cook(self) -> None: ...      # subclass fills this in

    def plate(self) -> None: ...     # default behavior
```
- The invariant steps live in the base class
- The variable steps are `@abstractmethod`: subclasses provide specializations
- Adding a new meal type = new subclass, no changes to `MealPreparer`

Use when: the algorithm structure is fixed but specific steps vary by type.

## Pattern 2: Strategy pattern
Inject behavior as an object/function rather than inheriting it:
```python
class KitchenAssistant:
    def __init__(self, cooking_strategy: CookingStrategy):
        self._strategy = cooking_strategy

    def prepare_meal(self, ingredients: list[str]) -> Meal:
        return self._strategy.cook(ingredients)
```
- Behavior is a dependency: passed in, not inherited
- Swap strategies at runtime or via configuration
- Cleaner than Template Method when the strategy is truly independent

Use when: the varying behavior is completely independent of the object using it; or when you need runtime behavior swapping.

## Template method vs. strategy

| | Template Method | Strategy |
|---|---|---|
| Variation mechanism | Inheritance | Composition |
| Coupling | Tight (IS-A) | Loose (HAS-A) |
| Runtime swap | No | Yes |
| Best for | Fixed algorithm, variable steps | Completely interchangeable behaviors |

## Plug-in architectures
For maximum extensibility: third parties or users provide plugins at deploy time, not at compile time:

### Discovery mechanisms
1. Entry points (via `setuptools`/`importlib.metadata`):
   ```python
   from importlib.metadata import entry_points
   plugins = entry_points(group="my_app.plugins")
   ```
   Third-party packages declare themselves as plugins in their `pyproject.toml`.

2. Explicit registration:
   ```python
   PLUGIN_REGISTRY: dict[str, type] = {}

   def register_plugin(name: str):
       def decorator(cls):
           PLUGIN_REGISTRY[name] = cls
           return cls
       return decorator

   @register_plugin("grilled_cheese")
   class GrilledCheeseMaker: ...
   ```

3. Directory scanning: dynamically import all `.py` files in a plugins directory.

### Design principles for plug-in systems
- Define a clear, minimal protocol/interface that all plugins must satisfy
- Validate plugins at load time (not at use time)
- Fail loudly if a plugin is malformed
- Keep the plugin interface stable: it's a public API

## Declaring an entry point

The plugin package declares itself in its own `pyproject.toml`, and the host discovers it after installation without importing anything by name:

```toml
# pyproject.toml of the plugin package
[project.entry-points."pipeline.sources"]
vendor_x = "vendor_x_plugin:VendorXSource"
```

```python
from importlib.metadata import entry_points

def load_sources() -> dict[str, type]:
    sources = {}
    for ep in entry_points(group="pipeline.sources"):
        cls = ep.load()
        if not callable(getattr(cls, "fetch", None)):          # validate at load time
            raise TypeError(f"plugin {ep.name} has no fetch()")
        sources[ep.name] = cls
    return sources
```

## Interview questions

1. Template method or strategy?
   <details><summary>Answer</summary>

   Template method when the overall algorithm is fixed and only some steps vary, and a subclass per variant is acceptable. Strategy when the varying behavior is independent, should be swappable at runtime, or should be tested on its own. Strategy uses composition, so it is usually the more flexible default.

   </details>

2. How would you let other teams add new data sources to your ingestion framework?
   <details><summary>Answer</summary>

   Define a small protocol (for example `fetch(interval) -> Iterable[Record]` plus metadata such as name and schedule), discover implementations through entry points or a registry, validate them when they load, and run each source isolated so one plugin's failure does not stop the others. Keep the protocol small and versioned, because every change to it breaks every plugin.

   </details>
