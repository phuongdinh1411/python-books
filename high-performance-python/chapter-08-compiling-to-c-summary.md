# Chapter 8: Compiling to C

*High Performance Python, 3rd edition. Code: [08_compiling](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/08_compiling)*

When a hot loop cannot be written as NumPy operations, the next step is to compile it to machine code. The chapter compares ahead-of-time compilation (Cython), just-in-time compilation (Numba and PyPy), and ways to call code written in C, Fortran or Rust. The running examples are the Julia set from chapter 2 and the diffusion step from chapter 6.

## What compiling buys you

CPython runs bytecode, and every operation checks types at run time and creates or updates Python objects. A compiler that knows `z` is always a complex double can keep it in registers and emit a few machine instructions per step. Compiling helps most on:

- tight loops over numbers, where most of the time is interpreter overhead
- code that cannot be vectorized because each step depends on the last, like the Julia inner loop

It helps little when the time is already inside NumPy, or the program is waiting on I/O, or most of the cost is calling external libraries.

The book's code includes a "diminishing returns" curve. Profiling and choosing a better algorithm give the first big gains, a compiler gives quick wins on hot loops, and after that every extra speedup costs much more effort.

## Results on the Julia set

The book's timings (1,000 by 1,000 grid, 300 iterations):

| Method | Book's time | Speedup |
|---|---|---|
| CPython | 5.80 s | 1× |
| Cython, no type annotations | 4.2 s | about 1.4× |
| Cython with C types | 0.43 s | about 13× |
| Cython with expanded math | 0.23 s | about 26× |
| Cython with NumPy memoryviews and expanded math | 0.20 s | about 29× |
| Cython with OpenMP on 8 cores | 0.03 s | about 190× |
| PyPy, pure Python with expanded math | 0.20 s | about 29× |

Measured here on an Apple M3 Pro (12 cores) with CPython 3.12, Cython 3, Numba and PyPy 3.11. Every version gave the reference sum 33,219,980:

| Method | Time |
|---|---|
| CPython, `abs(z) < 2` | 1.66 s |
| CPython, expanded math | 2.88 s |
| Cython, no type annotations | 1.01 s |
| Cython, typed memoryviews and expanded math | 0.086 s |
| Numba `@jit`, `abs(z) < 2` (second call) | 0.100 s |
| Numba `@jit`, expanded math (second call) | 0.090 s |
| Numba `@jit(parallel=True)` with `prange` (second call) | 0.027 s |
| PyPy, `abs(z) < 2` | 0.26 s |
| PyPy, expanded math | 0.12 s |

The expanded-math change shows how much depends on the tool. In CPython, `z.real * z.real + z.imag * z.imag < 4` is slower than `abs(z) < 2`, because each attribute access is a separate bytecode. In compiled code the same change removes a square root and makes the loop faster.

## Ahead of time or just in time

- Ahead-of-time (AOT) compilers such as Cython produce a compiled extension module before the program runs. You need a C compiler and a build step, and the result starts fast.
- Just-in-time (JIT) compilers such as Numba and PyPy compile while the program runs, using the types they see. There is no build step, but the first call includes the compile time. Measured here, Numba's first call took 0.84 s and the second 0.10 s.

## Cython

Cython compiles a superset of Python to C. You write a `.pyx` file, compile it, and import it like any module.

### Building

The book uses a `setup.py`:

```python
from setuptools import setup
from Cython.Build import cythonize

setup(ext_modules=cythonize("cythonfn.pyx", compiler_directives={"language_level": "3"}))
```

Run `python setup.py build_ext --inplace`. For experiments, `pyximport` compiles `.pyx` files when you import them:

```python
import pyximport
pyximport.install()
import cythonfn
```

### Annotations show the slow lines

`cython -a cythonfn.pyx` writes an HTML report of the generated C. Yellow lines call back into the Python runtime, and the darker the yellow, the more calls. Focus on the yellow lines inside the inner loop. A yellow line that runs once does not matter.

### Adding types

```cython
def calculate_z(int maxiter, double complex[:] zs, double complex[:] cs, int[:] output):
    cdef unsigned int i, n
    cdef double complex z, c
    for i in range(zs.shape[0]):
        n = 0
        z = zs[i]
        c = cs[i]
        while n < maxiter and (z.real * z.real + z.imag * z.imag) < 4:
            z = z * z + c
            n += 1
        output[i] = n
```

- `cdef` declares C variables. With `z` and `c` typed as `double complex`, the loop runs without Python objects.
- `double complex[:]` is a typed memoryview. It accepts any buffer of complex doubles, such as a NumPy array, and indexes it without Python overhead.
- Replacing `abs(z) < 2` with `z.real * z.real + z.imag * z.imag < 4` avoids a square root. The book calls this strength reduction: an equivalent but cheaper operation.

Without types, Cython only removes some interpreter dispatch. The book's 1.4× and the 1.6× measured here show that types are where the speed comes from.

You can also turn off safety checks you do not need in a hot loop with directives such as `@cython.boundscheck(False)` and `@cython.wraparound(False)`. Only do so after testing, because an out-of-range index then reads arbitrary memory instead of raising an error.

### Parallel loops with OpenMP

```cython
from cython.parallel import prange

with nogil:
    for i in prange(length, schedule="guided"):
        ...
```

- `nogil` releases the GIL inside the block, so threads run at the same time. You cannot touch Python objects inside it.
- `prange` splits the iterations among OpenMP threads.
- `schedule="guided"` hands out chunks that shrink as the work runs out, which balances uneven work like the Julia set, where some rows take far longer than others.
- Compile and link with `-fopenmp`. Apple's clang needs a separately installed OpenMP library.

## Numba

Numba compiles functions with LLVM when they are first called:

```python
from numba import jit, prange

@jit
def calculate_z(maxiter, zs, cs, output):
    for i in range(len(zs)):
        n = 0
        z = zs[i]
        c = cs[i]
        while n < maxiter and (z.real * z.real + z.imag * z.imag) < 4:
            z = z * z + c
            n += 1
        output[i] = n
```

- It understands NumPy arrays and much of the NumPy API, and works best on functions that take and return arrays and numbers.
- Since Numba 0.59, `@jit` defaults to nopython mode and raises an error if it cannot compile the function, rather than silently falling back to slow object mode.
- `calculate_z.inspect_types()` shows the type it inferred for each variable.
- `@jit(parallel=True)` with `prange` runs a loop across cores.
- `cache=True` stores the compiled code on disk so later runs skip the compile.

The book's comparison: Numba needs less code and no build step, and is usually the first thing to try on NumPy-style loops. Cython gives more control, can call C libraries directly, and suits code you package and ship.

## PyPy

PyPy is a separate Python interpreter with a tracing JIT. It runs ordinary Python code unchanged. Measured here, the pure Python Julia set ran 6.4 times faster under PyPy than CPython, with no code changes.

Things to know before switching:

- PyPy usually supports a Python version a year or two behind CPython. Check pypy.org for the current version.
- C extensions such as NumPy work through a compatibility layer and can be slower than on CPython. The book measured NumPy code running about six times slower under PyPy.
- PyPy uses a tracing garbage collector instead of reference counting, so objects are freed later. Files you forget to close may not be flushed when you expect, so always use `with open(...)`.
- It often uses more memory than CPython for the same program.

## Calling other languages

To reuse existing C, Fortran or Rust code, or write a small native function, the book wraps the C diffusion step several ways.

### `ctypes`

It is in the standard library and loads a shared library directly:

```python
import ctypes

_diffusion = ctypes.CDLL("./diffusion.so")
TYPE_DOUBLE = ctypes.c_double
TYPE_DOUBLE_SS = ctypes.POINTER(ctypes.POINTER(ctypes.c_double))
_diffusion.evolve.argtypes = [TYPE_DOUBLE_SS, TYPE_DOUBLE_SS, TYPE_DOUBLE, TYPE_DOUBLE]
_diffusion.evolve.restype = None

def evolve(grid, out, dt, D=1.0):
    _diffusion.evolve(grid.ctypes.data_as(TYPE_DOUBLE_SS), out.ctypes.data_as(TYPE_DOUBLE_SS),
                      TYPE_DOUBLE(D), TYPE_DOUBLE(dt))
```

You declare every argument and return type by hand. If you get one wrong, you get wrong results or a crash instead of an error message.

### `cffi`

You paste the C declaration instead of translating it into `ctypes` types:

```python
from cffi import FFI

ffi = FFI()
ffi.cdef("void evolve(double **in, double **out, double D, double dt);")
lib = ffi.dlopen("./diffusion.so")
```

The book also compiles C source inline with `ffi.verify(...)`. That function is deprecated; current cffi uses `ffi.set_source(...)` and `ffi.compile()` to build a module ahead of time.

### `f2py`

`f2py` ships with NumPy and wraps Fortran subroutines. Comment lines such as `!f2py intent(inplace) scratch` tell it which arguments are inputs, which are modified in place, and which (like array sizes) to hide from Python. Fortran stores arrays column-first, so the book allocates them with `np.zeros(shape, order="F")` to avoid a copy on every call.

### A CPython extension module

You can write the module in C against the CPython API, using `PyArg_ParseTuple`, reference counting, and a module definition. It gives full control and has the most boilerplate and risk. The book shows it to explain what Cython and the other tools generate for you.

### Rust with PyO3

The 3rd edition adds Rust. The book's `diffusion` crate uses the `pyo3` and `numpy` crates and builds with `maturin` (`maturin develop` installs it into the current environment):

```rust
use numpy::{ndarray::{ArrayView2, ArrayViewMut2}, PyArray2, PyReadonlyArray2};
use pyo3::prelude::*;

fn evolve(grid: ArrayView2<f64>, mut out: ArrayViewMut2<f64>, d: f64, dt: f64) {
    let shape = grid.shape();
    for i in 1..(shape[0] - 1) {
        for j in 1..(shape[1] - 1) {
            let laplacian = grid[(i + 1, j)] + grid[(i - 1, j)] + grid[(i, j + 1)]
                + grid[(i, j - 1)] - 4.0 * grid[(i, j)];
            out[(i, j)] = grid[(i, j)] + d * dt * laplacian;
        }
    }
}
```

A `#[pyfunction]` wrapper takes a `PyReadonlyArray2<f64>`, allocates the output array, and calls `evolve`. Rust checks memory safety at compile time, which removes a class of crashes that C extensions are prone to. The book's code checks the Rust result against the `cffi` version on random grids.

## Which tool when

| Situation | Tool |
|---|---|
| NumPy-style loop that cannot be vectorized | Numba |
| Code to package, or code that calls C libraries | Cython |
| Large pure Python program with few C extensions | PyPy |
| Calling an existing C shared library quickly | `ctypes` or `cffi` |
| Existing Fortran | `f2py` |
| New native extension where memory safety matters | Rust with PyO3 and maturin |

Compile the hot spot that profiling found, usually a few dozen lines, and leave the rest in Python. Keep the pure Python version as the reference your tests compare against. Do not assume hand-written C will beat Cython or Numba until you have measured it.

## Try it

Install Numba and time the Julia `calculate_z` with `abs(z) < 2`, with expanded math, and with `parallel=True` and `prange`. Time the first and second calls separately. Then try the expanded-math version in plain CPython and explain why it is slower there.

## Self-check

1. Why does Cython without type annotations give only a small speedup?
2. Why is a Numba function's first call slower than its second?
3. What can you not do inside a `with nogil:` block?
4. Why can NumPy code run slower on PyPy than on CPython?

Answers: (1) the variables are still Python objects, so most of the interpreter's work remains; (2) the first call includes compiling the function for the argument types; (3) create or use Python objects, because the GIL is not held; (4) PyPy reaches C extensions through a compatibility layer that adds overhead to every call.
