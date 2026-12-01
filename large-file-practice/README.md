# Large File Practice

We start with the most obvious code you would write, watch it fail, fix one
thing at a time, and end up with a concurrent, memory-bounded pipeline that
processes 3 million rows in under a second.

Each story beat is a runnable exercise key.

```bash
python run_all.py 1a      # run one exercise
python run_all.py         # run all in order
```

---

## Setup

```bash
python generate_data.py   # creates data/sales.csv  (~124 MB, 3 M rows)
```

The file looks like this:

```
product_id,  category,     amount,  quantity, timestamp
product_00042, electronics, 312.50,  7,       1704067200
product_00117, food,         18.99,  42,      1698765432
...
```

Five columns. 3 million rows. Small enough to generate in seconds, big enough
to surface every real-world problem you would hit at GB scale.

---

## Chapter 1 — The Obvious Way

> *"I need every row in memory so I can work with it."*

You open Python, you see `csv.DictReader`, you do the natural thing:

```python
# readers.py — naive_reader()
with open("data/sales.csv") as f:
    rows = list(csv.DictReader(f))
```

Run it and watch what happens:

```bash
python run_all.py 1a
```

```
RSS delta : +1952 MB   ← the OS gave this process ~2 GB extra RAM
Elapsed   :   13 s
```

A 124 MB file just consumed **2 GB of RAM**. Why?

Every row becomes a Python `dict`. Every value in that dict is a Python `str`
object. A Python `str` is not just the characters — it is a heap object with a
reference count, a type pointer, a hash slot, and length metadata. Those
overhead bytes add up:

```
"312.50"  as text in the file   →   6 bytes
"312.50"  as a Python str       →   ~55 bytes   (~9× bigger)
```

Multiply by 5 columns × 3 million rows and the file size becomes irrelevant.

> **Lesson:** `list(reader)` is a trap. The file size in bytes has no relation
> to the RAM a list of dicts consumes.

---

## Chapter 2 — Only Hold What You're Using Right Now

> *"What if I never kept more than one row in memory?"*

The fix is a generator. Instead of building the full list, `yield` each row
to the caller, process it, and forget it:

```python
# readers.py — generator_reader()
def generator_reader(path: str) -> Iterator[Row]:
    with open(path, newline="") as f:
        yield from csv.DictReader(f)
```

```bash
python run_all.py 1b
```

```
RSS delta : +0.1 MB   ← 3 million rows, essentially zero extra RAM
```

Here is what happens at runtime:

```
File on disk
     │  read one line
     ▼
 current row          ← only this dict exists in RAM
     │  caller consumes it → GC frees it
     ▼
  next row ...
```

`yield` suspends the function. The caller gets one row, does something with it,
and only then does the generator advance. At no point does more than one row
exist in memory at once.

> **But there is a catch.** A pure generator cannot do anything that needs to
> *compare* rows — sorting, group-by, running averages. For that you need a
> small batch. That is the next problem.

---

## Chapter 3 — Process in Batches, Not One by One

> *"I need to do some arithmetic across a few rows at once, but I still
> can't afford to load the whole file."*

The solution is to yield a *chunk* of rows — big enough to be useful,
small enough to stay cheap:

```python
# readers.py — chunked_reader()
def chunked_reader(path: str, chunk_size: int = 10_000):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        chunk = []
        for row in reader:
            chunk.append(row)
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []        # ← this line is the whole trick
        if chunk:
            yield chunk
```

```bash
python run_all.py 1c
```

```
Traced peak : 8.7 MB   ← only ever 2 chunks in RAM at once
```

The critical line is `chunk = []` immediately after `yield`. The old list
loses its last reference and Python's garbage collector reclaims it before
the next chunk is built. Peak RAM is capped at roughly:

```
2 × chunk_size × avg_row_bytes
```

no matter how large the file grows.

**How to pick `chunk_size`:**

| Size | What goes wrong |
|---|---|
| 100 | Python loop overhead dominates — slow |
| 10 000 – 100 000 | Sweet spot |
| 1 000 000 | Back to memory problems |

> **But there is still a problem.** Each row is still a dict of strings.
> Converting `"312.50"` to a float on every access is wasteful. And we are
> still doing all the work in Python. Time to bring in something faster.

---

## Chapter 4 — Let C Do the Reading

> *"The CSV parsing itself is slow. Can we move that work out of Python?"*

`pandas.read_csv` with `chunksize` does the same streaming trick — but the
parsing, type conversion, and memory layout all happen in C:

```python
# readers.py — pandas_chunked()
DTYPE_MAP = {
    "product_id": "category",   # str  → lookup table (saves ~90% RAM)
    "category":   "category",
    "amount":     "float32",    # 8 B → 4 B per value
    "quantity":   "int16",      # 8 B → 2 B per value
    "timestamp":  "int32",      # 8 B → 4 B per value
}

def pandas_chunked(path, chunk_size=100_000):
    yield from pd.read_csv(path, chunksize=chunk_size, dtype=DTYPE_MAP)
```

```bash
python run_all.py 1d
```

```
Dtype comparison (200,000 rows)
  Default dtypes   : 28.4 MB
  Optimised dtypes :  2.7 MB
  Saving           : 90 %

Elapsed : 0.51 s   ← vs 13 s for the naive reader
```

Two things are happening here.

**Speed:** `pd.read_csv` is a C function. There are no per-row Python dict
allocations — the entire file is parsed in one native pass. That is the 25×
speedup.

**Memory:** the `"category"` dtype is the big win. A normal string column
stores one Python object pointer per cell. A category column stores one small
integer index per cell, plus a single lookup table of unique values. With 1 000
products across 3 million rows, the 1 000 strings are stored once instead of
3 million times.

> **Now we can read the file efficiently. Next: what do we do with the data?**

---

## Chapter 5 — Transforming Data Without Buffering It

> *"I want to filter rows and add a computed column. Can I do that
> without collecting anything into memory?"*

Yes — by chaining generators into a pipeline. Each stage is a function that
takes an iterator and returns an iterator:

```python
# transforms.py — build_pipeline()
def parse_row(row):
    return {**row, "amount": float(row["amount"]), "quantity": int(row["quantity"])}

def filter_high_value(rows, threshold=500.0):
    return (r for r in rows if r["amount"] > threshold)

def add_revenue(rows):
    for r in rows:
        r["revenue"] = r["amount"] * r["quantity"]
        yield r

def build_pipeline(rows):
    return add_revenue(filter_high_value((parse_row(r) for r in rows)))
```

```bash
python run_all.py 2a
```

```
RSS delta   : +0.1 MB   ← 1.5 million rows processed
Traced peak :  0.1 MB
```

Nothing runs until your `for` loop pulls the first item. At that moment:

```
your for-loop asks for one item
  → add_revenue asks filter_high_value for one item
    → filter_high_value asks parse_row for items until one passes
      → parse_row asks csv.DictReader for one line
        → DictReader reads one line from disk
```

The data flows up the chain one item at a time — no intermediate lists,
no copies. Chaining generators is completely free.

> **The limitation:** if you need to *aggregate* across rows — sum revenue
> by category, find the max — you cannot do it in-flight. You need to accumulate
> something. That is the next problem.

---

## Chapter 6 — Aggregation Without Loading Everything

> *"I want total revenue per category. I need every row to compute that.
> But I definitely cannot load 3 million rows at once."*

The insight: you do not need to keep the rows — you only need to keep the
*running totals*. 5 categories means 5 numbers, regardless of file size:

```python
# transforms.py — RevenueAggregator
class RevenueAggregator:
    def __init__(self):
        self.totals = {}   # category → [total_revenue, row_count]

    def update(self, chunk):
        for row in chunk:
            cat     = row["category"]
            revenue = float(row["amount"]) * int(row["quantity"])
            if cat not in self.totals:
                self.totals[cat] = [0.0, 0]
            self.totals[cat][0] += revenue
            self.totals[cat][1] += 1

agg = RevenueAggregator()
for chunk in chunked_reader("data/sales.csv"):
    agg.update(chunk)

print(agg.result())   # 5-row DataFrame
```

```bash
python run_all.py 2b
```

```
Elapsed : 16 s
  category       total_revenue   row_count
  electronics    1.52e+10        600 638
  books          1.52e+10        599 481
  ...
```

It works. The accumulator holds exactly 5 entries the whole time.
But 16 seconds is slow. Why?

Every `float()`, `int()`, and `+=` is a Python bytecode instruction. With
3 million rows and multiple operations per row that is tens of millions of
interpreter steps. Python is doing this one step at a time.

> **The fix: stop looping in Python. Let C loop instead.**

---

## Chapter 7 — Replace Python Loops With C Operations

We have the same aggregator but now we try two faster update strategies.

### Attempt 1 — numpy (exercise `2c`)

```python
# transforms.py — update_numpy()
def update_numpy(self, chunk):
    amounts    = np.array([r["amount"]   for r in chunk], dtype=np.float32)
    quantities = np.array([r["quantity"] for r in chunk], dtype=np.int16)
    revenues   = amounts * quantities    # ← one C multiply across the whole array
    for cat in np.unique(cats):
        ...
```

```bash
python run_all.py 2c
```

```
Elapsed : 15.89 s   ← roughly the same as pure Python
```

It did not help. Why? The list comprehensions `[r["amount"] for r in chunk]`
are still Python loops. The numpy multiply is fast but the construction cost
dominates — we paid the per-row Python cost to *build* the arrays.

Numpy shines when data is *already* in arrays. If you have to build them
from Python dicts first, you lose most of the benefit.

### Attempt 2 — pandas groupby (exercise `2d`)

```python
# transforms.py — update_pandas()
def update_pandas(self, df: pd.DataFrame):
    df["revenue"] = df["amount"].astype("float32") * df["quantity"].astype("int16")
    grouped = df.groupby("category", observed=True)["revenue"].agg(["sum", "count"])
```

```bash
python run_all.py 2d
```

```
Elapsed : 0.56 s   ← 28× faster than pure Python
```

`groupby().agg()` compiles the entire operation — the loop, the arithmetic,
and the accumulation — into a single C pass. Because the DataFrame already
holds data in C-layout memory from `pandas_chunked`, nothing ever enters the
Python layer until the final 5-row result comes out.

**Side-by-side:**

| Approach | Time | Why |
|---|---|---|
| Pure Python loop | 16 s | Every `+=` is a Python bytecode op |
| Numpy (built from dicts) | 16 s | Construction cost is still a Python loop |
| **Pandas groupby** | **0.56 s** | Entire operation is one C call |

> **The pattern:** Python should orchestrate — decide what to do, in what order.
> C should execute — do the actual per-element work. The boundary between them
> is a single function call like `groupby().agg()`.

---

## Chapter 8 — Why Not Use Less Memory in the First Place?

> *"I'm storing a million floats. Do they have to cost 32 MB?"*

A quick detour to look at storage before we tackle concurrency.

```bash
python run_all.py 3
```

```python
# transforms.py — compare_storage()
py_list   = [float(i) * 0.1 for i in range(1_000_000)]
arr_array = array.array("d", data)    # C-level, 8 B/elem
np_f32    = np.array(data, dtype=np.float32)
```

```
Python list (float objects) :  32.4 MB  ← 32× overhead
array.array 'd' (float64)   :   8.0 MB  ← raw C doubles
numpy float32               :   4.0 MB  ← best for numeric work
```

Why does the Python list cost 32 MB?

```
Each Python float object on the heap:
  reference count + type pointer   = 16 bytes
  the actual double value          =  8 bytes
  ───────────────────────────────────────────
  total                            = 24 bytes
  + the list slot pointing to it   =  8 bytes
                                   = 32 bytes per float
```

`array.array` and numpy store just the raw bytes — identical to a C array.
No object headers, no reference counts, no indirection.

**When to reach for each:**

| Structure | Use when |
|---|---|
| `list` | Mixed types, small data, need `.append()` and Python iteration |
| `array.array` | Homogeneous numbers, no numpy dependency (e.g. binary serialisation with `frombytes()`) |
| `numpy float32` | Any numeric computation — vectorised ops, broadcasting, ML |
| `pandas category` | String column where < 10 % of values are unique |

---

## Chapter 9 — The Reading and the Processing Are Both Slow. Do Them at the Same Time

> *"The disk is reading and the CPU is idle. The CPU is working and the
> disk is idle. Can they run at the same time?"*

Right now processing is sequential:

```
[read chunk 1] → [process chunk 1] → [read chunk 2] → [process chunk 2] → ...
      disk idle while CPU works, CPU idle while disk reads
```

The fix is a **producer–consumer** pattern with a queue between them:

```
Producer thread                     Worker threads (×4)
──────────────────                  ──────────────────────────────
reads chunk from disk  ──► Queue ──► each worker pulls a chunk,
puts it on queue                     runs groupby, puts result on
                                     result queue
```

The producer and workers run concurrently. While workers process chunk 1,
the producer is already reading chunk 2.

```python
# pipeline.py — producer_consumer()
work_q = queue.Queue(maxsize=8)   # ← at most 8 chunks in flight at once

# producer thread: reads file, feeds queue
def _producer(path, q, chunk_size):
    for chunk in pandas_chunked(path, chunk_size=chunk_size):
        q.put(chunk)       # blocks if queue is full
    q.put(None)            # sentinel: signals end-of-stream

# worker threads: pull chunks, aggregate, push results
def _worker(in_q, out_q):
    while True:
        chunk = in_q.get()
        if chunk is None:
            in_q.put(None)   # re-queue sentinel for sibling workers
            break
        agg = RevenueAggregator()
        agg.update_pandas(chunk)
        out_q.put(agg.totals)
```

```bash
python run_all.py 4
```

```
Elapsed   : 0.50 s
RSS delta : +37 MB   ← bounded, not proportional to file size
```

### Two things worth noticing

**`queue.Queue(maxsize=8)` is memory control.**

If workers fall behind, `q.put()` blocks until a slot opens. The producer
cannot race ahead and pile up chunks in RAM. Peak memory is bounded by:

```
peak RAM ≈ maxsize × chunk_size × avg_row_bytes
         = 8 × 100 000 × ~200 B
         ≈ 160 MB ceiling
```

No matter how large the file grows, RAM stays bounded.

**Threads work here even though Python has the GIL.**

`pandas.groupby` releases the GIL when it enters C code. So while one thread
is in a C groupby call, another thread can run Python. For pandas/numpy work,
threads give real parallelism. You would only need `ProcessPoolExecutor` for
heavy *pure-Python* transforms.

### Thread vs Process — when to use each

| Workload | Use |
|---|---|
| Reading files, DB, network | `ThreadPoolExecutor` — I/O releases the GIL |
| Heavy pure-Python math | `ProcessPoolExecutor` — bypasses GIL entirely |
| pandas / numpy transforms | `ThreadPoolExecutor` — C extensions release GIL |

---

## The Full Picture

Starting from the naive reader, here is every problem we hit and how we fixed it:

| Problem encountered | Fix applied | Exercise |
|---|---|---|
| 2 GB RAM for a 124 MB file | Generator — yield one row at a time | `1b` |
| Can't aggregate with generators | Chunked reader — yield N rows, free them after | `1c` |
| Still slow and uses too much RAM per chunk | pandas + optimised dtypes | `1d` |
| Need to filter/transform without buffering | Generator pipeline — lazy chaining | `2a` |
| Aggregation is slow (Python per-row loop) | pandas `groupby().agg()` — C all the way | `2d` |
| Homogeneous numbers waste RAM | `numpy float32` / `array.array` | `3` |
| Reading and processing are sequential | Producer–consumer with a bounded Queue | `4` |
| One producer is a sequential bottleneck | mmap + N parallel readers | `5a` |
| CSV parsing slow on repeated reads | Binary format + mmap + memoryview.cast() | `5b` |

---

## Chapter 10 — Remove the Sequential Bottleneck With mmap

> *"In the producer-consumer pipeline there is still one thread reading the
> file from start to finish. Can all 4 workers read simultaneously?"*

In Chapter 9 the architecture looks like this:

```
[producer reads chunk 1] → queue → [worker A processes chunk 1]
[producer reads chunk 2] → queue → [worker B processes chunk 2]
```

Only one thread ever touches the file. Workers run concurrently, but the
producer is a sequential bottleneck.

`mmap` breaks that bottleneck. It maps the entire file into the process's
virtual address space at once. Every worker can then access any byte offset
simultaneously — the OS manages loading the right disk pages for each:

```
               mmap of data/sales.csv
  ┌──────────────┬──────────────┬──────────────┬──────────────┐
  │  bytes 0–31M │ bytes 31–62M │ bytes 62–93M │ bytes 93–124M│
  └──────────────┴──────────────┴──────────────┴──────────────┘
       Worker A       Worker B       Worker C       Worker D
       reading        reading        reading        reading
       right now      right now      right now      right now
```

The implementation splits the file into N byte ranges. Each boundary is
snapped forward to the next complete line so no worker gets a partial row:

```python
# mmap_reader.py
def _next_line_start(mv: memoryview, pos: int) -> int:
    # mv[i] returns an int — the raw byte value.
    # ord('\n') == 10, so scan for the integer 10.
    while pos < len(mv) and mv[pos] != 10:
        pos += 1
    return min(pos + 1, len(mv))

def mmap_parallel_csv(path, num_workers=4):
    with open(path, "rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            mv     = memoryview(mm)                   # zero-copy view of whole file
            ranges = _split_ranges(mv, header_end, num_workers)

            # mv[s:e] is a zero-copy slice — a view, not a copy
            # bytes(mv[s:e]) makes one copy — unavoidable for csv.reader
            byte_ranges = [bytes(mv[s:e]) for s, e in ranges]
            mv.release()   # ← must release before mmap closes (see below)

    # workers each parse their own bytes independently
    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        ...
```

```bash
python run_all.py 5a
```

```
Elapsed   : 16.4 s
RSS delta : +449 MB
```

**Wait — it is not faster than the sequential reader.** Why?

The bottleneck here is not the reading — it is the per-row Python dict
allocations in `csv.DictReader`. Each worker is still doing the same slow
Python parsing work. Making the reading parallel does not help when parsing
is the bottleneck.

mmap parallel reading really pays off when:
- Workers do expensive CPU work per row (heavy transforms, encoding)
- You are reading a **binary** file — no parsing cost, just raw bytes
- You need **random access** (jump to row N by byte offset without reading rows 0–N-1)

### What mmap actually buys you vs `open()`

| Scenario | `open()` | `mmap` |
|---|---|---|
| Sequential read of whole file | ≈ equal (OS prefetches both) | ≈ equal |
| Random access to row N | must read rows 0–N-1 first | jump directly to byte offset |
| N workers reading different parts | need N separate file handles | one `mmap`, N byte range views |
| Very large file, only part accessed | always reads fully | OS loads only accessed pages (lazy) |

### A real `BufferError` you will hit

```
BufferError: cannot close exported pointers exist
```

This happens when you try to close `mm` while a `memoryview` of it is still
alive. A `memoryview` holds an *exported pointer* on the buffer, and Python
refuses to let the buffer disappear underneath it.

The fix: call `mv.release()` before exiting the `mmap` context:

```python
with mmap.mmap(...) as mm:
    mv   = memoryview(mm)
    data = bytes(mv[0:1000])   # use the view
    mv.release()               # ← release BEFORE the with block exits
# mm closes here cleanly
```

---

## Chapter 11 — Zero-Cost Type Reinterpretation With memoryview

> *"Parsing '312.50' from text on every read is slow.
> What if the numbers were already in binary?"*

This is where `mmap` and `memoryview` work together to completely eliminate
the parsing cost.

### Step 1 — Write binary once

```python
# mmap_reader.py — write_binary()
import array

amounts = df["amount"].astype("float32")
arr = array.array("f", amounts)
with open("data/amounts.bin", "wb") as f:
    arr.tofile(f)
```

This writes 4 raw bytes per value — no commas, no newlines, no text.

```
CSV:    "312.50\n"  →  7 bytes of text  (must parse on every read)
Binary: 0xC3 0x9C 0x00 0x00  →  4 bytes  (memcpy on read)
```

### Step 2 — Read back with mmap + memoryview.cast()

```python
# mmap_reader.py — read path inside compare_csv_vs_binary()
with open("data/amounts.bin", "rb") as f:
    with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        mv = memoryview(mm).cast("f")   # reinterpret bytes as float32
        amounts = np.array(mv)          # materialise to numpy
        mv.release()
```

`memoryview(mm).cast('f')` does not move a single byte. It changes only the
Python-level *interpretation* of the element size:

```
  memoryview(mm)            format='B'  itemsize=1  len=12_000_000
                                 │
                       .cast('f')    same 12 MB of physical memory
                                 │
  memoryview(mm).cast('f')  format='f'  itemsize=4  len=3_000_000
```

This is exactly the same mechanism as `frombytes()` in Fluent Python:
raw bytes reinterpreted as a typed sequence without copying.

```bash
python run_all.py 5b
```

```
  Source                     Size       Time   Notes
  CSV (text)                 131 MB   0.133 s  parse + strtod × 3M
  Binary mmap+memoryview      12 MB   0.013 s  reinterpret bytes, no parsing

  Speedup     : 10.5×
  Disk saving : 91% smaller
  Values match: True
```

**10× faster and 91% smaller on disk** — from one design decision: store
numbers as bytes, not text.

### Where this fits in the pipeline

```
[run once]   CSV → write_binary() → amounts.bin
                                        │
[every run]  amounts.bin → mmap → memoryview.cast('f') → numpy array
                                                              │
                                               transforms / aggregation
```

For a file you read many times (daily jobs, repeated training runs), the
one-time cost of writing binary pays back on every subsequent read.

---

## Chapter 12 — Finding the Problem: A Three-Tier Profiling Workflow

> *"Something is slow and uses too much memory.
> Where do I even start looking?"*

Profiling has three tiers. Each one answers a different question and each
one narrows the search further. Use them in order.

```
Tier 1 — track_memory    → Is memory the problem, or is it time?
Tier 2 — cProfile        → Which function is consuming the time?
Tier 3 — line_profiler   → Which line inside that function?
Bonus  — timeit_compare  → Is my fix actually faster?
```

---

### Tier 1 — What (Memory): `track_memory`

You already know this from every earlier exercise. It tells you *how much*
memory a block used and when it peaked. Run this first to decide whether
you have a memory problem or a time problem before going further.

```bash
python run_all.py 6a
```

```
  [update_python  50k chunk]
  Elapsed          :   16.37 s    ← slow
  RSS delta        : +108.8 MB   ← also uses RAM
  Traced peak      :   43.2 MB   ← Python objects are responsible
```

Sixteen seconds. We know it is slow. But we do not know *where* inside those
16 seconds the time goes. That is the next tier.

**Two complementary metrics — why both?**

```
RSS (psutil)
  What the OS charges your process: Python objects + numpy/pandas
  C buffers + loaded libraries. The real cost to the machine.
  → "What does this process cost right now?"

Traced (tracemalloc)
  Python-level allocations only. Misses C-extension memory.
  But it can tell you WHICH FILE AND LINE caused the allocation.
  → "Which Python code is responsible?"
```

---

### Tier 2 — Where (CPU): `cProfile`

cProfile instruments every function call. It counts how many times each
function ran and how long it spent — both inside itself (`tottime`) and
including everything it called (`cumtime`).

```bash
python run_all.py 6b
```

```
  ncalls   tottime   cumtime  filename:lineno(function)
  ───────────────────────────────────────────────────────────────
  3000001    1.938     3.782  csv.py:112(__next__)         ← csv reader
  3000003    1.214     1.227  {built-in method next}
       60    0.670     0.670  transforms.py:98(update_python)
  9000000    0.373     0.373  {built-in method len}
  6000001    0.362     0.362  csv.py:98(fieldnames)
```

**Reading the output:**
- `csv.__next__` is called 3 million times and owns 3.78s cumulative — the CSV
  parsing loop is the dominant cost, not `update_python` itself (0.67s).
- `len` is called 9 million times. That is 3 calls per row — look at
  `chunked_reader` which calls `len(chunk)` on every iteration.
- `fieldnames` is called 6 million times — a known `csv.DictReader` quirk
  (it re-checks the header on every row).

**Use `tottime` vs `cumtime`:**

| Column | Meaning | Use for |
|---|---|---|
| `tottime` | time *only* inside this function | finding hot inner functions |
| `cumtime` | time including all callees | finding the expensive call chain |

Start with `cumtime` to find the entry point. Switch to `tottime` to find
which leaf function actually owns the work.

---

### Tier 3 — Which Line (CPU): `line_profiler`

cProfile narrowed it to `update_python`. Now we go inside.

```bash
python run_all.py 6c
```

```
Line #     Hits      Time   Per Hit   % Time  Line Contents
──────────────────────────────────────────────────────────────────
    99  3000060     334ms      0.0     13.0   for row in chunk:
   100  3000000     350ms      0.0     13.5     cat = row["category"]
   101  3000000     622ms      0.0     24.1     revenue = float(row["amount"]) * int(row["quantity"])
   102  3000000     387ms      0.0     15.0     if cat not in self.totals:
   104  3000000     444ms      0.0     17.2     self.totals[cat][0] += revenue
   105  3000000     444ms      0.0     17.2     self.totals[cat][1] += 1
```

**Line 101 owns 24% of the total time** — `float()` and `int()` called
3 million times each. These are type conversions from strings because
`csv.DictReader` gives us everything as `str`. Two fixes:

1. Parse types once in `parse_row()` before the aggregator sees the data
   (the in-flight pipeline in Chapter 5 already does this).
2. Use `pandas_chunked()` — values arrive as `float32`/`int16`, no
   conversion needed.

Lines 104–105 (dict write-back) own 34% combined — 3 million dict lookups
and increments. That is the irreducible cost of the pure-Python approach.
`groupby().agg()` replaces all of this with one C call.

**How to use `line_profile` on your own functions:**

```python
from memory_utils import line_profile

# pass the function OBJECT (not a call), use it inside the with block
with line_profile(my_function, "my_function"):
    for chunk in chunked_reader(path):
        my_function(chunk)   # must call the SAME object as above
```

Or as a decorator (profiles every call automatically):

```python
from memory_utils import profile_lines

@profile_lines("my_function")
def my_function(chunk):
    ...
```

---

### Bonus — Is My Fix Actually Faster?: `timeit_compare`

After you have a fix, do not guess — measure.

```bash
python run_all.py 6d
```

```
  Label                             Mean      Best   vs fastest
  ────────────────────────────  ────────  ────────  ───────────
  update_pandas  (groupby)         0.97ms    0.85ms      fastest
  update_python  (pure Python)     9.66ms    8.90ms        10.0×
  update_numpy   (vectorised)     14.12ms   13.50ms        14.6×
```

`timeit` runs each callable many times over five repeats. This matters because:
- The **first run** is always slower (cold CPU cache, OS page faults).
- A **single measurement** is noisy — garbage collection, OS scheduling,
  other processes.
- Mean ± best over many runs gives a stable, honest number.

**Why is numpy *slower* than pure Python here?** The list comprehension
that builds the numpy array from Python dicts (`[r["amount"] for r in chunk]`)
is itself a Python loop — you pay the per-row Python cost to *construct* the
arrays. The numpy multiply is fast, but construction dominates for a 50k chunk.
The numpy path would win if the data arrived already in array form.

```python
from memory_utils import timeit_compare

timeit_compare({
    "my approach":  lambda: do_work_v1(data),
    "new approach": lambda: do_work_v2(data),
}, number=20, unit="ms")
```

---

### The Three-Tier Workflow in Practice

```
Something is wrong
       │
       ▼
  track_memory ──► "RSS delta +1.9 GB" ──► memory problem  → Chapters 2-4
       │
       └──────── "elapsed 16s, RSS OK" ──► time problem
                        │
                        ▼
                   cProfile ──► "csv.__next__ owns 3.78s cumtime"
                        │
                        └──► which function?  update_python (0.67s tottime)
                                    │
                                    ▼
                             line_profiler ──► "line 101: float()/int() = 24%"
                                    │
                                    └──► fix: use pandas_chunked (types already parsed)
                                                    │
                                                    ▼
                                             timeit_compare ──► "10× faster ✓"
```

---

## Profiling Tools — Quick Reference

| Tool | Import | Use |
|---|---|---|
| `track_memory(label)` | `from memory_utils import track_memory` | RAM delta + peak for a block |
| `@profile_memory(label)` | `from memory_utils import profile_memory` | same, as decorator |
| `profile_cpu(label)` | `from memory_utils import profile_cpu` | call graph, cumulative time |
| `@profile_cpu_dec(label)` | `from memory_utils import profile_cpu_dec` | same, as decorator |
| `line_profile(fn, label)` | `from memory_utils import line_profile` | per-line timing for one function |
| `@profile_lines(label)` | `from memory_utils import profile_lines` | same, as decorator |
| `timeit_compare(cases)` | `from memory_utils import timeit_compare` | head-to-head micro-benchmark |

---

## Exercises to Try

Each one extends something we built. Try them before looking at the solution.

1. **`chunk_size` experiment** — in exercise `1c`, change `chunk_size` to
   `100`, `1_000`, `500_000`. Plot elapsed time vs chunk size. Where is the
   crossover where it stops being worth making chunks smaller?

2. **New in-flight transform** — add a `normalise_amount` step to
   `build_pipeline` in `transforms.py` that scales `amount` to `[0, 1]`
   based on a fixed min/max. Can you do it without breaking the constant-memory
   property? What breaks if you try to compute min/max in-flight?

3. **Extend the aggregator** — add a `max_amount` per category to
   `RevenueAggregator`. Update all three `update_*` methods. Which one is
   hardest to extend and why?

4. **GIL experiment** — in `pipeline.py`, change `ThreadPoolExecutor` to
   `ProcessPoolExecutor`. Compare elapsed time. For this workload (pandas
   groupby) which is faster? Why does spawning processes not help here?

5. **Binary vs CSV** — write the `amount` column to a binary file using
   `array.array('f', amounts).tofile("data/amounts.bin")`. Read it back with
   `memoryview` and `.cast('f')`. How does read time compare to parsing the
   same values from CSV?
