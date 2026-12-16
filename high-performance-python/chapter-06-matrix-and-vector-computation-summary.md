# Chapter 6: Matrix and vector computation

*High Performance Python, 3rd edition. Code: [06_matrix](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/06_matrix)*

This chapter takes one numerical problem, a 2D diffusion simulation, from pure Python to NumPy to the GPU, and measures each step. Along the way it explains why Python lists are slow for numbers, why memory allocation matters, and why a library that "should" be faster sometimes is not.

## The problem: 2D diffusion

Diffusion describes how heat or dye spreads. On a grid, each step updates every cell from its four neighbors using the discrete Laplacian:

```
new[i][j] = old[i][j] + D * dt * (old[i+1][j] + old[i-1][j] + old[i][j+1] + old[i][j-1] - 4 * old[i][j])
```

The book wraps the edges around (periodic boundaries), so the neighbor of the last row is the first row. Every cell does the same arithmetic, which makes the problem a good fit for vector instructions.

The pure Python version from the book:

```python
grid_shape = (512, 512)

def evolve(grid, dt, D=1.0):
    xmax, ymax = grid_shape
    new_grid = [[0.0] * ymax for x in range(xmax)]
    for i in range(xmax):
        for j in range(ymax):
            grid_xx = grid[(i + 1) % xmax][j] + grid[(i - 1) % xmax][j] - 2.0 * grid[i][j]
            grid_yy = grid[i][(j + 1) % ymax] + grid[i][(j - 1) % ymax] - 2.0 * grid[i][j]
            new_grid[i][j] = grid[i][j] + D * (grid_xx + grid_yy) * dt
    return new_grid
```

## Why lists are slow for this

The book names two problems.

The first is memory fragmentation. A list of lists holds pointers to rows, and each row holds pointers to separate float objects. Reading `grid[5][2]` follows a pointer to the row and then a pointer to the float. The floats are scattered across RAM, so the CPU cannot pull a run of them into cache in one transfer. Most of each cache line it loads is data the loop does not use.

The second is the lack of vectorization. The interpreter runs one bytecode at a time and cannot issue SIMD instructions for a loop, even though every cell does the same work.

### Seeing it with `perf`

On Linux, `perf stat -e cycles,instructions,cache-references,cache-misses,branches,branch-misses,task-clock,faults python diffusion_python.py` reports what the CPU did:

| Counter | What it tells you |
|---|---|
| `instructions` and `cycles` | instructions per cycle; low IPC means the CPU is waiting, often on memory |
| `cache-references` and `cache-misses` | how often data was not in cache and had to come from RAM |
| `branches` and `branch-misses` | mispredicted branches flush the CPU pipeline |
| `page-faults` (or `faults`) | first touches of newly allocated memory, which the kernel has to map |
| `context-switches` | how often the OS interrupted the program |

`perf` is Linux only. On macOS, Instruments shows similar counters.

## Step 1: stop allocating in the loop

The pure Python version builds a new 512 by 512 grid every iteration. The fix is to allocate two grids once and swap them:

```python
def evolve(grid, dt, out, D=1.0):
    ...                                  # write results into out instead of a new list

for _ in range(num_iterations):
    evolve(grid, 0.1, next_grid)
    grid, next_grid = next_grid, grid    # swaps references, copies nothing
```

The book reports about a 16% speedup from this change alone. Measured here (Apple M3 Pro, CPython 3.12), a 512 by 512 step went from 45.5 ms to 38.5 ms. Allocation costs more than the allocator call. New memory has to be filled with zeros and, the first time it is touched, mapped by the kernel (the page faults in the `perf` output).

## Step 2: NumPy

A NumPy array stores raw numbers of one type in one contiguous block. Arithmetic on whole arrays runs in compiled loops that use vector instructions. The book first shows this on a smaller problem, the squared norm of a vector (the sum of each value squared):

```python
def norm_square_list(vector):
    norm = 0
    for v in vector:
        norm += v * v
    return norm

def norm_square_numpy(vector):
    return numpy.sum(vector * vector)

def norm_square_numpy_dot(vector):
    return numpy.dot(vector, vector)
```

For one million integers:

| Method | Book | Measured here |
|---|---|---|
| Python loop over a list | 48.3 ms | 23.2 ms |
| `sum` of a generator over a list | 44.8 ms | 23.2 ms |
| Python loop over `array.array` | 66.4 ms | 25.6 ms |
| `numpy.sum(vector * vector)` | 0.999 ms | 0.39 ms |
| `numpy.dot(vector, vector)` | not recorded in these notes | 0.28 ms |

`array.array` stores raw values contiguously, but a Python loop over it has to create a new Python `int` object for every element it reads, so it is no faster than the list. NumPy is about 60 times faster here because the whole loop runs in C. `numpy.dot` is faster again because it multiplies and adds in one pass without creating the temporary `vector * vector` array.

The NumPy diffusion step uses `numpy.roll` to shift the grid for each neighbor:

```python
from numpy import roll

def laplacian(grid):
    return roll(grid, +1, 0) + roll(grid, -1, 0) + roll(grid, +1, 1) + roll(grid, -1, 1) - 4 * grid

def evolve(grid, dt, D=1):
    return grid + dt * D * laplacian(grid)
```

Measured here, a 512 by 512 step took 0.49 ms, about 90 times faster than pure Python.

## Step 3: fewer temporary arrays

Each `roll` and each `+` in that expression creates a new full-size array. The book's next versions remove them:

- Use in-place operations that write into an existing array: `numpy.add(a, b, out=a)`, `a *= 2`, `numpy.copyto(out, grid)`.
- Replace `roll`, which always allocates, with a `roll_add` function that adds shifted slices directly into an output buffer:

```python
from numpy import add, copyto, multiply

def roll_add(rollee, shift, axis, out):
    if shift == 1 and axis == 0:
        out[1:, :] += rollee[:-1, :]
        out[0, :] += rollee[-1, :]
    elif shift == -1 and axis == 0:
        out[:-1, :] += rollee[1:, :]
        out[-1, :] += rollee[0, :]
    elif shift == 1 and axis == 1:
        out[:, 1:] += rollee[:, :-1]
        out[:, 0] += rollee[:, -1]
    elif shift == -1 and axis == 1:
        out[:, :-1] += rollee[:, 1:]
        out[:, -1] += rollee[:, 0]

def laplacian(grid, out):
    copyto(out, grid)
    multiply(out, -4.0, out)
    for shift, axis in ((+1, 0), (-1, 0), (+1, 1), (-1, 1)):
        roll_add(grid, shift, axis, out)

def evolve(grid, dt, out, D=1):
    laplacian(grid, out)
    multiply(out, D * dt, out)
    add(out, grid, out)
```

The book's results show this version clearly ahead of the plain NumPy one, and `%memit` shows far less memory allocated per step. Measured here with NumPy 2.5 on an Apple M3 Pro, it was not faster:

| Grid | Plain NumPy | In place with `roll_add` |
|---|---|---|
| 256 by 256 | 0.13 ms | 0.17 ms |
| 512 by 512 | 0.49 ms | 0.65 ms |
| 1024 by 1024 | 2.12 ms | 2.67 ms |
| 2048 by 2048 | 10.07 ms | 10.81 ms |

Newer NumPy releases reuse temporary buffers better, and this machine's large caches and fast memory make allocation cheaper. An optimization measured on one machine and library version is a hypothesis to test on yours.

### `numexpr`

`numexpr` compiles an array expression and runs it in cache-sized chunks across several threads, without building full-size temporaries:

```python
import numexpr as ne
ne.evaluate("out * D * dt + grid", out=out)
```

The book finds it helps most once arrays are much bigger than the CPU cache, and that on small grids the setup cost outweighs the gain. Measured here, it only matched plain NumPy at 2048 by 2048 (10.4 ms against 10.1 ms) and was slower on smaller grids.

## A warning about "obvious" wins: `scipy.ndimage.laplace`

`scipy.ndimage.laplace(grid, mode="wrap")` computes the same Laplacian in one call. The book found it no faster than the hand-written NumPy version, and slower on large grids. `perf` showed it running about twice as many instructions and many more branches. The SciPy function handles any number of dimensions and several boundary modes, and that generality has a cost. Measured here it was the slowest NumPy-based option, at 2.28 ms for 512 by 512 against 0.49 ms. (Older code imports it as `scipy.ndimage.filters.laplace`. That path is deprecated, so use `scipy.ndimage.laplace`.)

## Step 4: the GPU with PyTorch

A GPU has thousands of simple cores built for doing the same floating-point operation on many values. An NVIDIA RTX 2080 Ti, for example, has 4,352 CUDA cores. PyTorch tensors look like NumPy arrays and can live in GPU memory:

```python
import torch

def laplacian(grid):
    return (torch.roll(grid, +1, 0) + torch.roll(grid, -1, 0)
            + torch.roll(grid, +1, 1) + torch.roll(grid, -1, 1) - 4 * grid)

def evolve(grid, dt, D=1):
    return grid + dt * D * laplacian(grid)

grid = torch.zeros((2048, 2048)).to(device="cuda")   # copy once to the GPU
for _ in range(1000):
    grid = evolve(grid, 0.1)
```

Moving data between the CPU and GPU crosses the PCIe bus, which is much slower than GPU memory. GPU calls are also asynchronous: Python queues work and continues. Three operations force a copy back to the CPU, and they also make Python wait until the GPU has finished:

- `tensor.cpu()` copies to host memory.
- `tensor.item()` copies a single value back.
- `tensor.numpy()` needs a CPU tensor, so for GPU data you write `tensor.cpu().numpy()`.

In the book, adding one `grid.cpu()` per step made a 2048 by 2048 simulation 2.54 times slower. Move data to the GPU once, keep it there, and bring back only the results you need.

### Convolutions

The Laplacian is a 3 by 3 convolution, and GPUs have hardware and libraries tuned for convolutions. The book reports about four times more speed on large grids from expressing the step that way. Be careful when you copy the book's repository code for this (`diffusion_pytorch_conv.py`). It has two mistakes. The kernel is the negative of the Laplacian, and `evolve` assigns `out = conv(grid)`, which rebinds a local name instead of writing into the buffer. When run, the grid never advances; it flips back to its starting state every two steps. The timing still measures the convolution, but the result is wrong. A version checked here against the NumPy result (largest difference 1.3e-18 after 50 steps):

```python
import torch
import torch.nn.functional as F

laplacian_kernel = torch.tensor(
    [[0., 1., 0.],
     [1., -4., 1.],
     [0., 1., 0.]], dtype=torch.float64).reshape(1, 1, 3, 3)

def evolve(grid, dt, out, D=1.0):
    # grid and out have shape (1, 1, height, width)
    padded = F.pad(grid, (1, 1, 1, 1), mode="circular")     # periodic edges
    torch.mul(F.conv2d(padded, laplacian_kernel), D * dt, out=out)
    out += grid
```

### Precision

Smaller floating-point types move half or a quarter of the data and often run faster. The book's timings for one diffusion step:

| Type | NumPy on CPU | PyTorch on GPU |
|---|---|---|
| float64 | 40.3 ms | 1.24 ms |
| float32 | 20.2 ms | 0.623 ms |
| float16 | 256 ms | 0.314 ms |

float16 is slow on the CPU, because most CPUs have no fast instructions for it and NumPy converts values one at a time. On the GPU it is the fastest. Fewer bits also means more rounding error, which can make a long simulation drift or become unstable. `torch.autocast` (automatic mixed precision) uses lower precision only for operations that tolerate it. Check your results against a float64 run before you keep the change.

### When the GPU does not help

The book's `torch_branching_task.py` follows a chain through an array, where each step's index comes from the previous value. Each step depends on the one before, so there is nothing to run in parallel, and every `A[i]` on a GPU tensor goes through a separate small GPU operation. In the book's runs the NumPy version on the CPU is much faster. (There was no CUDA GPU available to rerun this here.)

Use a GPU when:

- the work is large array arithmetic: matrix multiplication, convolutions, FFTs, or most of what NumPy expresses well
- the data fits in GPU memory (often 12 to 80 GB)
- you can do many steps on the GPU before you need results back

Avoid it when:

- each step depends on the previous result, or the code branches heavily per element
- you would copy data back and forth every step

## How the versions compare

The book's summary chart plots speedup over pure Python for each grid size. In the book's figures, NumPy versions are around two orders of magnitude faster than pure Python. In-place NumPy and `numexpr` add a little more, PyTorch on a GPU adds several thousand times, and the convolution version is the fastest. The exact numbers depend heavily on the CPU, the GPU and the library versions. This chapter's own measurements show that an in-place rewrite can stop paying off on newer hardware.

## Takeaways

1. Store numbers contiguously with one type (NumPy) so the CPU can use its caches and vector instructions.
2. Look for allocations inside hot loops. Reuse buffers when profiling shows allocation matters, and check that it still matters on your hardware.
3. Measure library functions before assuming they are faster. A general-purpose function pays for features you may not use.
4. On a GPU, the transfers between CPU and GPU usually decide the speed. Keep data on the device.
5. Lower precision trades accuracy for speed. Validate the results.

## Try it

Copy `diffusion_numpy_naive.py` and `diffusion_numpy_memory2.py` from the book's repository and time a single step at 256, 1024 and 4096. Run each under `/usr/bin/time` (`-l` on macOS, `--verbose` on Linux) to see peak memory, and decide whether the in-place version is worth its extra code on your machine.

## Self-check

1. Why is a loop over `array.array` no faster than one over a list?
2. Why is `numpy.dot(v, v)` faster than `numpy.sum(v * v)`?
3. Which three PyTorch calls force data back to the CPU and make Python wait?
4. Why does float16 run slower than float64 in NumPy on most CPUs?

Answers: (1) each element read in Python is converted into a new Python object; (2) it does the multiply and add in one pass without a temporary array; (3) `.cpu()`, `.item()` and `.cpu().numpy()`; (4) most CPUs lack fast float16 instructions, so values are converted in software.
