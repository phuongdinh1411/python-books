# Chapter 7: Adopting typechecking practically

## Core idea
Most codebases already exist and have no annotations. Adding them everywhere at once costs more than it returns, so the chapter is about choosing where to start, using tools to generate a first pass, and raising strictness gradually.

## The trade-offs
- Cost: time to write annotations, address new typechecker errors, keep them up to date
- Benefit: caught bugs, improved readability, better IDE support, safer refactoring
- The break-even point comes sooner than expected: especially in high-churn areas

> Michael Feathers defines legacy code as code without tests. The book adds a related problem: code whose original author you can no longer ask what it means. Annotations record part of that answer.

## Strategy: breaking even earlier

### 1. Find your pain points
- Where do bugs most often originate?
- Which modules are changed most frequently?
- Where does onboarding take the longest?
- Start annotating there: the ROI is highest in high-churn, high-complexity code

### 2. Target code strategically
Three approaches:

| Approach | Description | Best For |
|---|---|---|
| Target a module | Annotate one module completely | Isolated modules with clear interfaces |
| Target a function path | Annotate all functions in a call chain | Critical paths prone to bugs |
| Strangler Fig | Annotate new code only; let old code age out | Large codebases where full coverage is impractical |

Avoid trying to annotate the whole codebase at once: it's demoralizing and low-ROI.

### 3. Lean on your tooling
MonkeyType: automatically infers and inserts annotations by running your test suite:
```bash
monkeytype run pytest
monkeytype apply my_module
```
- Great for generating a first pass; requires human review and cleanup
- Generates runtime-observed types, which may be too specific (e.g., `int` instead of `float`)

Pytype (Google): infers types statically without running code:
- More conservative than MonkeyType and works on untested code
- Can generate stub files (`.pyi`)
- Google has wound down pytype development (it does not follow new Python versions), so check its status before adopting it

`pyright --createstub <package>`: generates draft stubs for a third-party library that ships none

## Handling third-party libraries
- Many libraries have `py.typed` marker and bundled stubs
- For others, install type stubs: `pip install types-requests`, `types-PyYAML`, etc.
- `typeshed` is the central repo of community-maintained stubs
- Use `# type: ignore` sparingly for truly unresolvable cases

## Incremental mypy configuration
Start with no strictness flags, then add them one at a time as coverage improves:
1. `--ignore-missing-imports`
2. `--disallow-untyped-defs`
3. `--disallow-any-generics`
4. `--strict`

## Applying it on a data team

Start with the code where a type error becomes wrong data rather than a crash: transform functions, the code that maps vendor rows to internal records, and anything that handles identifiers and dates. A mistaken `str` vs `date` comparison often runs without error and silently filters out every row. Shared libraries used by many pipelines come next, because annotations there help every caller.

## Interview questions

1. Where do you start annotating an existing codebase?
   <details><summary>Answer</summary>

   Where bugs cost the most and code changes most often: core domain logic, shared libraries, and module boundaries. Annotate public functions first, use MonkeyType or a similar tool to draft annotations from test runs, review them by hand (they are often too specific), and add stub packages for third-party libraries.

   </details>

2. What is the risk with types inferred from running the tests?
   <details><summary>Answer</summary>

   They record what the tests happened to pass, not what the function is meant to accept. A function called only with `int` in tests gets `int` even if it is meant to take any number, and code paths the tests never reach get no annotation at all. Treat them as a draft.

   </details>
