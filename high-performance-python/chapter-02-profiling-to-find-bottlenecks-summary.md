# Chapter 2: Profiling to find bottlenecks

*High Performance Python, 3rd edition. Code: [02_profiling](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/02_profiling)*

Profiling tells you where a program spends its time and memory, so you fix the part that matters instead of the part you suspect. The chapter walks through a set of tools from coarse to fine and uses each one on the same example. Its rule is to form a hypothesis first, then measure, and to keep your tests running while you change code.

## The running example: a Julia set

The example builds a 1,000 by 1,000 grid of complex numbers and, for each point, counts how many times `z = z * z + c` can repeat before `abs(z)` reaches 2, up to 300 iterations:

```python
def calculate_z_serial_purepython(maxiter, zs, cs):
    """Calculate output list using Julia update rule"""
    output = [0] * len(zs)
    for i in range(len(zs)):
        n = 0
        z = zs[i]
        c = cs[i]
        while abs(z) < 2 and n < maxiter:
            z = z * z + c
            n += 1
        output[i] = n
    return output
```

The script checks `sum(output) == 33219980`, which is a cheap way to confirm any optimized version still gives the same answer. The work is CPU-bound and uneven: some points escape after one step, others run all 300 iterations. That unevenness comes back in chapter 10, when the work is split across processes.

## The tools, from coarse to fine

### Timing with `print` and a decorator

The simplest measurement is a timer around a function. Use `time.perf_counter()`, which is monotonic and high resolution:

```python
import time
from functools import wraps

def timefn(fn):
    @wraps(fn)
    def measure_time(*args, **kwargs):
        t1 = time.perf_counter()
        result = fn(*args, **kwargs)
        t2 = time.perf_counter()
        print(f"@timefn: {fn.__name__} took {t2 - t1:.2f} seconds")
        return result
    return measure_time
```

For small pieces of code, use `timeit`, which repeats the statement and reports the best run. From the command line: `python -m timeit -n 5 -r 1 -s "import julia1" "julia1.calc_pure_python(1000, 300)"`. In IPython, `%timeit` does the same.

### The Unix `time` command

`/usr/bin/time -p python julia1_nopil.py` reports three numbers. `real` is wall-clock time, `user` is CPU time spent in your code, and `sys` is CPU time spent in the kernel on your behalf. If `real` is much larger than `user + sys`, the program is waiting on something, usually I/O. GNU `time --verbose` (on Linux) and `time -l` (on macOS) also report the maximum resident set size, which is the peak RAM used. None of this needs code changes.

### `cProfile`: which functions take the time

```bash
python -m cProfile -s cumulative julia1_nopil.py
python -m cProfile -o profile.stats julia1_nopil.py   # save for later analysis
```

Output measured here (Apple M3 Pro, CPython 3.12):

```
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    2.705    2.705    3.957    3.957 julia1_nopil.py:9(calculate_z_serial_purepython)
 34219980    1.252    0.000    1.252    0.000 {built-in method builtins.abs}
  2002000    0.096    0.000    0.096    0.000 {method 'append' of 'list' objects}
```

`tottime` is time inside the function itself, and `cumtime` includes the functions it calls. The function took 1.67 seconds without the profiler and 3.96 seconds with it, so expect the profiler to slow your code by roughly two times. Load saved stats with the `pstats` module to sort them and print callers and callees. SnakeViz (`pip install snakeviz`, then `snakeviz profile.stats`) draws them as a zoomable chart.

The most useful number here is `ncalls` for `abs`: 34,219,980 calls. That is the total number of inner-loop iterations, and it tells you the inner loop is where the time goes.

### `line_profiler`: which lines take the time

```bash
pip install line_profiler
kernprof -l -v julia1_lineprofiler.py
```

Decorate the function to measure with `@profile`. `kernprof` adds that name when it runs the script. In the book's run, the `while abs(z) < 2 and n < maxiter:` line takes about 44% of the time, `z = z * z + c` about 29% and `n += 1` about 22%. Almost all the time is in three lines of the inner loop, which leaves little to optimize elsewhere in pure Python.

The book then tests a hypothesis: since `n < maxiter` is cheaper than `abs(z) < 2`, does putting it first make the loop faster? The book's code has both versions (`julia1_nopil_originalif.py` and `julia1_nopil_swappedif.py`). Measured here, the two orders took 1.67 and 1.70 seconds, which is no real difference. Both conditions are true on almost every one of the 34 million iterations, so `and` evaluates both of them either way. The order only matters on the final check for each point, about one million times. A guess that sounds reasonable can turn out wrong, and a few minutes of measuring settles it.

### `memory_profiler`: which lines use RAM

```bash
pip install memory_profiler
python -m memory_profiler julia1_memoryprofiler.py
mprof run julia1_memoryprofiler.py && mprof plot
```

It reports memory use after each line, and it slows the program by 10 to 100 times, so use a smaller input. In the book's output, the loop over one million points grows memory by about 48 MiB and peaks around 146 MiB. `mprof` records memory over time, and labeled `with profile.timestamp("name"):` blocks mark phases on the plot. In IPython, `%memit` gives a quick peak-memory figure for one statement. `--pdb-mmem=N` drops you into the debugger when memory passes N MB.

The book uses it to find that building the `zs` and `cs` lists of a million complex numbers each costs far more RAM than the calculation itself.

### Scalene: CPU, memory and GPU together

```bash
pip install scalene
scalene julia1_nopil.py
```

Scalene samples instead of tracing, so it adds little overhead. It splits time per line into Python time, native time (inside C extensions) and system time, and it reports memory allocation and copy volume per line. The split shows whether a line is slow because of interpreter overhead, which you can fix in Python, or because it waits in native code. Scalene can also send code to an LLM for suggested optimizations. Treat those suggestions like any untested change, and measure them.

### py-spy: profile a running process

```bash
pip install py-spy
py-spy top --pid 12345              # live view, like top
py-spy record -o profile.svg -- python julia1_nopil.py   # flame graph
```

py-spy reads the interpreter's memory from outside the process, so you can attach it to a long-running job or web server without changing or restarting it. Attaching to another process may need `sudo`. It can also follow subprocesses and show native frames.

### VizTracer: a timeline of every call

```bash
pip install viztracer
viztracer julia1_nopil.py && vizviewer result.json
```

VizTracer records every function entry and exit and shows them on a zoomable timeline. A flame graph adds up the time per function, while the timeline keeps the order of calls, so you can see when each call happened, how long it took and what it called. The book uses it to look inside pandas, and it also helps with threads and async code.

## Reading bytecode with `dis`

`dis.dis(fn)` shows the bytecode CPython runs. The book compares two ways to sum a range:

```python
def fn_expressive(upper=1_000_000):
    total = 0
    for n in range(upper):
        total += n
    return total

def fn_terse(upper=1_000_000):
    return sum(range(upper))
```

Measured here on CPython 3.12, `fn_expressive` has 17 bytecode instructions and takes 18.3 ms, and `fn_terse` has 7 and takes 7.5 ms, about 2.4 times faster. The loop in `fn_terse` runs inside the C implementation of `sum`, so the interpreter does not run a bytecode loop per item. Fewer instructions do not always mean faster code, because one instruction can call into a large C function. The difference is in how much of the loop happens in the interpreter.

### Specialist

On Python 3.11 and later, `specialist` (`pip install specialist`) colors source lines by how well the adaptive interpreter specialized their bytecode. Green means the interpreter found stable types and used a fast path. Red marks places where types change and it keeps falling back to the generic path.

## Keep tests running while you profile

`@profile` only exists when `kernprof` or `memory_profiler` runs the script, so a plain test run fails with `NameError`. The book's fix is a no-op decorator:

```python
if "line_profiler" not in dir() and "profile" not in dir():
    def profile(func):
        def inner(*args, **kwargs):
            return func(*args, **kwargs)
        return inner
```

With that in place, `pytest` runs the same file you profile, and you can check after each change that the answers have not changed.

## Making measurements trustworthy

- Write down what you expect before profiling. It forces you to state a model, and the result will either confirm it or show you where it is wrong.
- Profile with data shaped like production data. A Julia grid that escapes quickly behaves differently from one that does not.
- Close other heavy programs, plug in your laptop, and be aware that CPU boost modes (Turbo Boost, power saving) change clock speed between runs.
- Run each measurement several times and compare the best or the median, not a single run.
- Commit before you start, change one thing at a time, and record the result of each change.
- Check with `coverage.py` that your tests exercise the code paths you optimize.

## Which tool for which question

| Question | Tool |
|---|---|
| How long does the whole program take, and is it waiting? | `/usr/bin/time` |
| Which function is slow? | `cProfile` with SnakeViz, or py-spy |
| Which line is slow? | `line_profiler`, Scalene |
| Is the time in Python or in native code? | Scalene |
| Which line allocates memory? | `memory_profiler`, Scalene |
| What is a running server doing right now? | `py-spy top` |
| In what order do calls happen? | VizTracer |
| What does the interpreter actually execute? | `dis`, `specialist` |

## Try it

Clone the book's repository and run `02_profiling/cpu_profiling/julia1_nopil.py` under `cProfile`, then under py-spy with `--format speedscope`. Compare the total time with and without each profiler. Then change `desired_width` from 1000 to 500 and predict how `ncalls` for `abs` will change before you run it.

## Self-check

1. `cumtime` for a function is 10 seconds and its `tottime` is 0.1 seconds. Where is the time going?
2. Why would you use py-spy instead of `cProfile` on a production web server?
3. `real` is 60 seconds, and `user` plus `sys` is 5 seconds. What kind of bottleneck is this?
4. Why keep a no-op `@profile` decorator in the code?

Answers: (1) in the functions it calls; (2) py-spy attaches from outside without restarting or changing the code, and its sampling adds little overhead; (3) the program is mostly waiting, probably on I/O, so CPU optimizations will not help much; (4) so the same file runs under the test suite as well as under the profiler.
