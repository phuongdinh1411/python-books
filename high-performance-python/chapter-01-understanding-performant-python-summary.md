# Chapter 1: Understanding performant Python

*High Performance Python, 3rd edition (Gorelick and Ozsvald, O'Reilly 2025). Code: [mynameisfiber/high_performance_python_3e](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/01_understanding)*

The chapter gives you a model of the machine that the rest of the book keeps coming back to. A program is fast when the CPU has the data it needs, in the right place, and can do a lot of work per instruction. Python makes each of those harder by default, and the later chapters are ways to win them back.

## The parts of a computer that matter

The book splits a computer into three parts: computing units, memory units, and the connections between them.

### Computing units

A CPU is judged by two numbers: instructions per cycle (IPC) and clock speed. Clock speeds stopped rising around the mid-2000s, so newer CPUs get faster through more cores, vector instructions, and better IPC. Vector instructions (SIMD, for "single instruction, multiple data") apply one operation to several numbers at once, for example adding four pairs of doubles in a single instruction.

More cores only help if your program can use them. Amdahl's law sets the limit: if 10% of a program must run serially, no number of cores can make it more than 10 times faster.

CPython's Global Interpreter Lock (GIL) means only one thread runs Python bytecode at a time in a process, however many cores you have. The book's ways around it are separate processes (`multiprocessing`), native code that releases the GIL (much of NumPy, Numba and Cython code marked `nogil`), and spreading work over several machines. Python 3.13 added an optional free-threaded build (PEP 703) that removes the GIL. It is a separate build, and C extensions have to declare that they support it, so check your interpreter and libraries before you rely on it.

### Memory units

Every memory level trades speed for size, and every level reads sequential data much faster than scattered data.

| Level | Typical size | Relative speed |
|---|---|---|
| L1 and L2 cache | tens of KiB (L1) to a few MiB (L2) per core | fastest |
| L3 cache | tens of MiB, shared | very fast |
| RAM | tens of GB | fast |
| SSD | about 1 TB | slower, best with sequential reads |
| Spinning disk | many TB | much slower, very bad at random reads |

Most of the book's optimizations do one of two things: they keep data in the faster levels, or they lay data out so it can be read in sequence.

### Communication layers

Data moves between these parts over buses. A bus has a width (how much moves per transfer) and a frequency (how many transfers per second). Inside the CPU, data moves between cache levels very quickly. The frontside bus connects RAM and cache. The external bus and PCI Express connect devices such as GPUs and network cards, and they are much slower. That is why moving data to and from a GPU is often the real cost of GPU computing, which chapter 6 measures.

## Putting the parts together: checking for primes

The book uses a simple prime check to show what ideal computing looks like and how Python gets in the way:

```python
import math

def check_prime(number):
    sqrt_number = math.sqrt(number)
    for i in range(2, int(sqrt_number) + 1):
        if (number / i).is_integer():
            return False
    return True

print(check_prime(10_000_000))  # False
print(check_prime(10_000_019))  # True
```

In the ideal case, `number` goes into the CPU's registers once and stays there, and the CPU tests several values of `i` in one vector instruction. Very little data crosses a bus.

CPython does not get close to that, for three reasons:

1. Each Python object is a separate allocation, and a list holds pointers to those objects. The data the loop needs is scattered across RAM and has to be fetched into cache piece by piece.
2. The interpreter runs one bytecode at a time and does not turn a loop into vector instructions.
3. Types are dynamic. Every `number / i` checks the operand types at run time before it can do the division. CPython 3.11 and later specialize bytecode for types they keep seeing, which cuts some of this cost but does not remove it.

The remedies come later in the book. NumPy (chapter 6) stores numbers contiguously and runs vectorized C loops. Cython and Numba (chapter 8) compile loops with fixed types. `multiprocessing` (chapter 10) runs several interpreters at once.

## Why use Python anyway

The authors' argument is that developer time usually costs more than machine time, and Python is fast to write and easy to read. Its standard library includes `array`, `collections`, `asyncio`, `math`, `sqlite3` and more. The scientific libraries (NumPy, SciPy, pandas, Polars, scikit-learn, PyTorch) do their heavy work in C, C++, Fortran or Rust, so Python code that calls them well can run close to native speed.

## How to be a highly performant programmer

The book's order of work is "make it work, make it right, make it fast":

1. Make it work: build something that gives correct answers, even if slowly.
2. Make it right: add tests and documentation, and make it reproducible.
3. Make it fast: profile, find the real bottleneck, and fix only that.

The practices it recommends around this:

- Keep code in version control and commit in small steps, so you can compare an optimization against the version before it.
- Write unit tests, and use `coverage.py` to see which lines your tests actually run. An optimization without tests can change the result without you noticing.
- Write docstrings for modules, classes and functions.
- Use a formatter and linter (the book mentions `black` and `flake8`; `ruff` now covers both jobs).
- Isolate environments with `venv`, `uv`, `conda` or Docker so a benchmark can be rerun on the same versions.
- Automate tests and checks in CI.
- Prefer readable code to clever code. A small speedup that nobody can maintain often costs the team more than it saves.

The chapter also makes a point about where to spend effort: making something that takes two hours a year 100 times faster matters less than a 1% improvement to something the team runs every day.

## Small choices change the amount of work

The book's code for this chapter includes four functions that do the same search in slightly different ways:

```python
def search_fast(haystack, needle):
    for item in haystack:
        if item == needle:
            return True
    return False

def search_slow(haystack, needle):
    return_value = False
    for item in haystack:
        if item == needle:
            return_value = True
    return return_value

def search_unknown1(haystack, needle):
    return any((item == needle for item in haystack))

def search_unknown2(haystack, needle):
    return any([item == needle for item in haystack])
```

Measured here on an Apple M3 Pro with CPython 3.12, searching a 1,000-item list:

| Function | Needle at position 5 | Needle at position 995 |
|---|---|---|
| `search_fast` | 0.08 µs | 5.8 µs |
| `search_slow` | 5.8 µs | 5.9 µs |
| `search_unknown1` (generator) | 0.34 µs | 14.9 µs |
| `search_unknown2` (list) | 8.5 µs | 10.2 µs |

`search_fast` stops as soon as it finds the needle, and `search_slow` always reads the whole list. The generator version also stops early, but each item costs a generator step, so it is the slowest when the needle is near the end. The list version always builds all 1,000 results before `any` looks at them. Which version wins depends on your data, which is the reason to profile with representative input.

## Where CPython is going

- Python 3.11 added the specializing adaptive interpreter (PEP 659). It rewrites bytecode for the types it keeps seeing. The Python 3.11 release notes report it as about 25% faster than 3.10 on average.
- Python 3.13 added an experimental JIT compiler using the "copy-and-patch" technique. It is off unless CPython is built with it, and so far it gives small gains at best. It helps pure Python code, not code that already runs inside NumPy or other C extensions.
- Python 3.13 also added the optional free-threaded build described above.

None of these replace profiling. Measure your workload on the interpreter you will actually run.

## Try it

Run the four search functions above with `timeit` on your machine. Try needles at the start, the middle and the end, and a needle that is not in the list. Before you run it, write down which function you expect to be fastest in each case. Then explain each result in terms of how much work the function does.

## Self-check

1. Why does a Python list of floats use the cache worse than a C array of doubles?
2. A program spends 30% of its time in code that cannot run in parallel. What is the best possible speedup on 16 cores?
3. Why can threads speed up a NumPy-heavy program but not a pure Python loop on standard CPython?
4. Why should you have tests before you start optimizing?

Answers: (1) the list stores pointers to separate float objects spread around memory, so each read can miss the cache and fetch unneeded data; (2) about 2.9 times, since 1 / (0.3 + 0.7 / 16) ≈ 2.9; (3) many NumPy operations release the GIL while they run, and pure Python bytecode never does; (4) so you can confirm the faster version gives the same answers as the slow one.
