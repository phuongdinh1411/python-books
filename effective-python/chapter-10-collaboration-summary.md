# Chapter 10: Collaboration

## Core idea
Code that other people use or maintain needs packaging, documentation, stable APIs, controlled dependencies, and a migration path for breaking changes. This chapter covers each, from virtual environments to root exceptions, circular imports, deprecation warnings, and static typing.

## Items summary

### Item 82: Know where to find community-built modules
- PyPI (https://pypi.org) is the central repository of Python packages
- Install with: `python3 -m pip install <package>`
- Always prefer well-maintained community packages over reimplementing common functionality
- Check: download counts, GitHub stars, last release date, open issues, license
- Packages may omit license metadata or contain unclear licensing: verify the actual license before using them, especially commercially

### Item 83: Use virtual environments for isolated and reproducible dependencies
- System-wide `pip install` pollutes the global Python and breaks across projects
- Virtual environments isolate dependencies per project:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install requests
  ```
- `pip freeze > requirements.txt`: lock exact versions for reproducible installs
- Modern alternatives: `uv` (ultra-fast), `poetry`, `pipenv`: all manage venvs + lockfiles
- Always use a virtual environment: never install packages globally

### Item 84: Write docstrings for every function, class, and module
- Python docstrings are accessible at runtime via `help()` and `.__doc__`
- Every public function, class, and module should have a docstring

Module docstring: purpose, main contents, usage example  
Class docstring: what the class represents, key attributes, usage pattern  
Function docstring: what it does, arguments (type + meaning), return value, exceptions raised

  ```python
  def find_anagrams(word: str, dictionary: list[str]) -> list[str]:
      """Find all anagrams of 'word' in 'dictionary'.

      Args:
          word: The word to find anagrams of.
          dictionary: List of candidate words to search.

      Returns:
          A list of words from 'dictionary' that are anagrams of 'word'.
          Returns an empty list if none are found.
      """
  ```
- Keep docstrings updated as code changes: stale docs are worse than no docs
- Use Google style, NumPy style, or reStructuredText consistently across the project

### Item 85: Use packages to organize modules and provide stable APIs
- A package is a directory with `__init__.py`: it groups related modules
- Use `__init__.py` to expose the public API:
  ```python
  # mypackage/__init__.py
  from mypackage.models import User, Session  # re-export public types
  ```
- Use `__all__` to explicitly declare what `from package import *` exports:
  ```python
  __all__ = ["User", "Session"]
  ```
- Internal modules start with `_` (e.g., `_internal.py`) to signal "not public API"
- A clear `__init__.py` acts as a stable interface: internal restructuring doesn't break callers

### Item 86: Consider module-scoped code to configure deployment environments
- Use module-level code for environment-specific configuration:
  ```python
  # config.py
  import os
  DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
  DB_URL = os.environ.get("DATABASE_URL", "sqlite:///dev.db")
  ```
- Module-level configuration is evaluated at import time; later environment-variable changes do not automatically update those values. Use an explicit loader when reloads are needed.
- Avoid hardcoding environment-specific values in business logic
- For complex configs, consider `pydantic-settings.BaseSettings` with Pydantic v2 (`pydantic.BaseSettings` was the v1 API)

### Item 87: Define a root exception to insulate callers from APIs
- Callers who catch specific exceptions are coupled to your internal implementation
- Define a base exception class for your library; all your exceptions inherit from it:
  ```python
  class MyLibraryError(Exception):
      """Base class for all mylib errors."""

  class InvalidInput(MyLibraryError):
      pass

  class ResourceNotFound(MyLibraryError):
      pass
  ```
- Callers can catch `MyLibraryError` to handle all library errors generically
- Or catch specific subclasses for targeted handling
- When internal exceptions change, callers catching the base class are unaffected
- This is the foundation of a robust, stable public API

### Item 88: Know how to break circular dependencies
- Circular imports (`a.py` imports `b.py`; `b.py` imports `a.py`) cause `ImportError` or partial modules
- Solution 1: Reorder imports: move one import inside a function (import on use):
  ```python
  def get_something():
      from . import other_module  # deferred import
      return other_module.thing
  ```
- Solution 2: Restructure: extract shared code into a third module that both can import without circularity
- Solution 3: Defer attribute access: `import module` can sometimes avoid reading a name from a partially initialized module too early; `from module import name` often causes that failure instead
- Prefer restructuring (solution 2) as the permanent fix; deferred imports as a quick fix

### Item 89: Consider `warnings` to refactor and migrate usage
- When deprecating API behavior, use `warnings.warn()` instead of breaking callers immediately:
  ```python
  import warnings

  def old_function(x, y=None):
      if y is not None:
          warnings.warn(
              "The 'y' parameter is deprecated; use 'z' instead.",
              DeprecationWarning,
              stacklevel=2,
          )
  ```
- `stacklevel=2` makes the warning point to the *caller's* line, not inside your library
- In tests, turn warnings into errors (`warnings.filterwarnings("error")`, or `pytest -W error::DeprecationWarning`) so your own code stops using deprecated APIs before they are removed
- This gives callers time to migrate before you remove the deprecated API

### Item 90: Consider static analysis via `typing` to obviate bugs
- Type annotations + a typechecker (mypy, Pyright) find bugs before runtime
- Key annotation patterns:
  ```python
  from collections.abc import Callable

  def process(items: list[int], callback: Callable[[int], bool]) -> list[int]:
      return [x for x in items if callback(x)]
  ```
- Gradually add annotations: start with function signatures, then internal variables
- `from __future__ import annotations` (Python 3.7+) stores annotations as strings, so forward references work without quotes. Python 3.14 evaluates annotations lazily by default (PEP 649), which makes the import unnecessary there
- Typecheckers as CI gates: fail builds when type errors are introduced

## Key takeaways
- Always use virtual environments: never pollute global Python
- Document every public function, class, and module with a docstring
- Define a root exception class for every library you write
- Use `__all__` and `__init__.py` to define a stable public API
- Deprecate with `warnings.warn()`, not sudden breaks
- Use circular import restructuring (not hacks) as the permanent fix
- Run a typechecker (`mypy` or `pyright`) in CI; in a large codebase it catches contract errors between modules that tests often miss

## Since the book: packaging today

- `pyproject.toml` (PEP 621) holds project metadata, dependencies, and tool configuration; `setup.py` is needed only for custom build steps.
- `uv` manages Python versions, virtual environments, and a lock file (`uv.lock`) and is much faster than pip. `uv sync --frozen` in CI installs exactly what the lock file says.
- The `src/` layout (`src/mypackage/`) stops tests from accidentally importing the working copy instead of the installed package.
- Applications pin exact versions in a lock file; libraries declare ranges (`requests>=2.31,<3`) so they do not conflict with other libraries in the same environment.

```toml
[project]
name = "vendor-ingest"
version = "1.4.0"
requires-python = ">=3.12"
dependencies = ["pydantic>=2.7,<3", "psycopg[binary]>=3.1"]

[project.optional-dependencies]
spark = ["pyspark>=3.5"]

[dependency-groups]               # PEP 735: development-only dependencies
dev = ["pytest>=8", "mypy>=1.10", "ruff>=0.6"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

## Interview questions

1. How do you make a library's public API stable while refactoring its internals?
   <details><summary>Answer</summary>

   Export the public names from the package's `__init__.py` (with `__all__`), keep internals in `_private` modules, define a root exception that all library errors inherit from, and deprecate with `warnings.warn(..., DeprecationWarning, stacklevel=2)` for at least one release before removing anything. Version with semantic versioning so callers know when a release can break them.

   </details>

2. How do you make an environment reproducible across laptops and CI?
   <details><summary>Answer</summary>

   Pin the Python version, resolve dependencies into a lock file with hashes (uv, Poetry, or pip-tools), install from the lock file only in CI and in images, and build the production image from the same lock file. Update the lock deliberately, for example through automated dependency pull requests, not as a side effect of installing.

   </details>

3. How do you break a circular import?
   <details><summary>Answer</summary>

   Find the shared piece both modules need and move it to a third module they both import; that is the lasting fix. A deferred import inside a function is a quick workaround. `import module` instead of `from module import name` can also help, because it avoids reading an attribute from a module that is only half initialized.

   </details>
