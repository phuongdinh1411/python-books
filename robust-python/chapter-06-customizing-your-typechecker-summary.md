# Chapter 6: Customizing your typechecker

## Core idea
A typechecker finds only what its configuration asks it to find. The chapter covers how to configure mypy, how strictness flags change what it reports, and when Pyright or Pyre is the better tool.

## Configuring mypy

### Key configuration options (`mypy.ini` or `pyproject.toml`)
| Option | Effect |
|---|---|
| `--strict` | Enables a bundled set of strictness checks, not every possible mypy check; the bundle can change by version |
| `--disallow-untyped-defs` | Require annotations on all functions |
| `--disallow-any-generics` | Forbid bare `list`, `dict` without type params |
| `--warn-return-any` | Warn when returning `Any` from annotated functions |
| `--ignore-missing-imports` | Suppress errors for untyped third-party libraries |
| `--check-untyped-defs` | Typecheck bodies of unannotated functions too |

Start lenient and incrementally increase strictness as the codebase gains coverage.

### Mypy reporting
- `--html-report` / `--txt-report`: generate coverage reports showing what percentage of your code is type-annotated
- Useful for tracking progress when adding annotations to a legacy codebase

### Speeding up mypy
- Incremental mode (default): caches results, only re-checks changed files
- `dmypy run -- mypy <paths>`: persistent daemon workflow; speeds up repeated checks on large codebases
- Use `.mypy_cache/`: don't delete it unless debugging

## Alternative typecheckers

### Pyre (Facebook/Meta)
- Built for large-scale codebases; designed for speed and parallelism
- Integrates with Pysa (Python Static Analyzer) for security taint analysis
- `pyre check` for one-shot; `pyre` server for persistent daemon mode
- More opinionated strictness; less configurable than mypy in some areas

### Pyright (microsoft)
- Powers VS Code's Pylance extension: excellent IDE integration
- Very fast, written in TypeScript
- `pyrightconfig.json` for configuration
- Useful `reportMissingImports`, `reportGeneralTypeIssues` settings
- Good choice if VS Code / Pylance is your primary editor

## Choosing a typechecker
- mypy: most mature, widest community support, most tutorials
- Pyright: best VS Code integration and speed
- Pyre: best for very large codebases and security analysis
- Mix is fine: run mypy in CI, Pyright in your editor

## A starting configuration

```toml
# pyproject.toml
[tool.mypy]
python_version = "3.12"
strict = true                     # the bundle: disallow untyped defs, no implicit Optional, warn on Any returns, ...
warn_unreachable = true
plugins = ["pydantic.mypy"]       # understands pydantic models

[[tool.mypy.overrides]]           # legacy package: checked, but not strictly yet
module = ["legacy.*"]
disallow_untyped_defs = false

[[tool.mypy.overrides]]           # third-party package with no stubs
module = ["vendor_sdk.*"]
ignore_missing_imports = true
```

Per-module overrides are how a strict configuration coexists with code that is not ready for it. Prefer them to a global `ignore_missing_imports = true`, which hides typos in import names too.

Since the book, Pyright has gained a community fork (basedpyright) and Astral (ty) and Meta (Pyrefly) have released fast Rust-based checkers. They were young in 2025, so check how mature they are before you standardize on one.

## Interview questions

1. How would you introduce mypy to a large untyped codebase?
   <details><summary>Answer</summary>

   Run it in CI from the start with a lenient global configuration so it catches obvious errors without blocking everyone. Then make new and frequently changed modules strict through per-module overrides, track the share of typed functions, and tighten the global settings as coverage grows. Never allow new `# type: ignore` comments without an error code and a reason.

   </details>

2. What does `strict = true` enable, roughly?
   <details><summary>Answer</summary>

   A bundle of flags that changes between versions: require annotations on every function, reject untyped calls from typed code, forbid bare generics such as `list`, warn when an annotated function returns `Any`, warn about unused `# type: ignore` comments, disallow implicit re-exports, and more. Check `mypy --help` for your version.

   </details>
