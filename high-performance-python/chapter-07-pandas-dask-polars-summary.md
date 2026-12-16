# Chapter 7: Pandas, Dask and Polars

*High Performance Python, 3rd edition. Code: [07_pandas](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/07_pandas)*

This chapter is new in the 3rd edition. It covers how pandas stores data, the fast and slow ways to apply a function to each row, and two ways past pandas' limits: Dask, which spreads pandas work across cores and machines, and Polars, a newer DataFrame library with a query optimizer.

## How pandas stores data

A DataFrame is a set of columns, and each column is an array of one type.

- Numeric columns (`int64`, `float64`, `bool`) are NumPy arrays: contiguous and fast.
- In pandas 1.x and 2.x, string columns default to `object` dtype, an array of pointers to Python `str` objects. That brings back the fragmentation problem from chapter 6 and uses a lot of RAM.
- pandas 2.0 added optional Apache Arrow-backed dtypes (`string[pyarrow]`, `int64[pyarrow]` and others). Arrow stores strings in one contiguous buffer, which uses much less memory than `object` columns. pandas 3.0 makes a dedicated string dtype the default (measured here, `pd.Series(["a", "b", None]).dtype` is `object` on pandas 2.3 and `str` on pandas 3.1).

The book's advice is to keep numeric data on NumPy dtypes and use Arrow for strings.

### Missing values change your types

NumPy floats have `NaN`, but NumPy integers and booleans have no missing value. If a missing value appears in an `int64` column, pandas converts the whole column to `float64`. Integers above 2⁵³ then lose precision, and code that expects integers can break. To keep integers, use the nullable dtypes, written with a capital letter: `Int64`, `boolean`, or the Arrow types.

```python
import pandas as pd
pd.Series([1, 2, None]).dtype                 # float64
pd.Series([1, 2, None], dtype="Int64").dtype  # Int64
```

## Applying a function to every row: the OLS case study

The book's data is 100,000 people by 14 days of phone use in hours. For each person (each row), it fits a straight line with ordinary least squares (OLS) and keeps the slope, which shows whether their use is growing.

### Which OLS implementation

```python
import numpy as np
from sklearn.linear_model import LinearRegression

def ols_sklearn(row):
    est = LinearRegression()
    X = np.arange(row.shape[0]).reshape(-1, 1)
    est.fit(X, row.values)
    return est.coef_[0]

def ols_lstsq(row):
    X = np.arange(row.shape[0])
    A = np.vstack((X, np.ones(row.shape[0]))).T
    m, c = np.linalg.lstsq(A, row.values, rcond=-1)[0]
    return m
```

The book finds `numpy.linalg.lstsq` much faster per call than scikit-learn. Profiling `LinearRegression.fit` with `line_profiler` shows most of its time goes to input checks (`_validate_data`: shapes, NaN and infinity) and preprocessing (`_preprocess_data`: centering the data). The checks are there to protect you, and you only skip them when you already know your data is clean and you have tests that compare both versions.

### Ways to iterate

The book's timings, and the same code measured here (pandas 2.3, Apple M3 Pro):

| Method | Book | Measured here |
|---|---|---|
| `for i in range(len(df)): df.iloc[i]` | 7.3 s | 1.72 s |
| `for _, row in df.iterrows()` | 7.9 s | 1.78 s |
| `df.apply(ols_lstsq, axis=1)` | 3.9 s | 1.11 s |
| `df.apply(ols_lstsq_raw, axis=1, raw=True)` | 3.1 s | 0.95 s |
| `df.apply(..., raw=True, engine="numba")` (after compiling) | 0.40 s | 0.24 s |
| the same with `engine_kwargs={"parallel": True}` | 0.13 s | not measured |

What each step changes:

- `iloc` and `iterrows` build a new `Series` object for every row. `iterrows` also has to find a common dtype for each row.
- `apply` with the default `raw=False` still builds a `Series` per row, but the loop runs inside pandas.
- `raw=True` passes each row as a plain NumPy array, so `ols_lstsq_raw` uses `row` instead of `row.values`.
- `engine="numba"` compiles the function with Numba and runs the loop in machine code. It needs `raw=True`, NumPy (not Arrow) dtypes, and a function Numba can compile. For `np.linalg.lstsq`, Numba also needs SciPy installed. The first call includes the compile time.

Every method has to give the same answers. The book's script checks each one with `numpy.testing.assert_array_almost_equal`.

One step further, not in the book: when the function is simple algebra, you can drop the per-row call altogether. An OLS slope is `sum((x - x̄)(y - ȳ)) / sum((x - x̄)²)`, and that can be computed for all rows at once:

```python
def slopes(df):
    y = df.to_numpy()
    x = np.arange(y.shape[1])
    xc = x - x.mean()
    return pd.Series((y - y.mean(axis=1, keepdims=True)) @ xc / (xc @ xc))
```

Measured here it took 1.2 ms for all 100,000 rows, about 200 times faster than the Numba version, and gave the same slopes. Look for a whole-column expression before you optimize a row-by-row loop.

### Do not grow a DataFrame in a loop

```python
# Slow: every concat copies everything accumulated so far
results = pd.Series(dtype="float64")
for m in calculated_slopes:
    results = pd.concat((results, pd.Series([m])))

# Fast: collect in a list, build once
results = pd.Series(list(calculated_slopes))
```

Each `concat` allocates a new object and copies all the earlier rows into it, so the loop is O(n²). Appending to a list is O(1) amortized.

### String operations

The book compares two ways to find the position of the first `9` after the decimal point in a string column:

```python
def find_9(s):
    return s.split(".")[1].find("9")

df["0_as_str"].str.split(".", expand=True)[1].str.find("9")   # 146 ms in the book
df["0_as_str"].apply(find_9)                                    # 52 ms in the book
```

The `.str` chain builds an intermediate DataFrame of split parts before searching. The `apply` version does one pass with plain Python string methods. `.str` methods are convenient, but they are not always vectorized in the NumPy sense, so time both.

## Habits that keep pandas fast

- Install `numexpr` and `bottleneck`. pandas uses them automatically for some operations when they are present.
- Filter rows and drop columns as early as possible, so later steps touch less data.
- Convert repeated strings to `category` dtype. It stores each distinct value once plus small integer codes, which saves memory and speeds up `groupby` and `value_counts`.
- Downcast numbers when the range allows: `float32` instead of `float64`, `int8` instead of `int64`. Check the value range and the precision you need first. `float16` has only about three significant digits.
- Do not assume `inplace=True` is faster. It often copies internally anyway, and many methods are deprecating it.
- Write tests that compare a fast version with a simple, obviously correct one.

## Dask

Dask splits a DataFrame into partitions (chunks of rows, each an ordinary pandas DataFrame) and builds a lazy task graph. Nothing runs until you call `.compute()`. A scheduler then runs the tasks on threads, processes, or a cluster.

| Dask collection | Use |
|---|---|
| `dask.dataframe` | pandas-like operations over many partitions |
| `dask.array` | NumPy-like operations over chunks |
| `dask.bag` | unstructured records such as JSON lines or text |
| `dask.delayed` | lazy graphs of arbitrary Python function calls |
| futures | start work immediately on a distributed cluster |

The book's parallel OLS:

```python
import dask.dataframe as dd

ddf = dd.from_pandas(df, npartitions=8, sort=False)
results = ddf.apply(ols_lstsq_raw, axis=1, raw=True, meta=(None, "float64")).compute(scheduler="processes")
```

- `meta` tells Dask the name and dtype of the result, because it cannot run the function on all the data to find out.
- Use at least as many partitions as cores, so every core has work.
- `scheduler="processes"` avoids the GIL for pure Python functions. It costs pickling each partition to the worker processes. `"threads"` is cheaper but only helps when the function releases the GIL.

Recent Dask versions include `dask-expr`, a query optimizer that rewrites DataFrame expressions before running them. It can, for example, read only the columns that are used later (projection pushdown) and apply filters before other work (predicate pushdown).

The `dask.distributed` dashboard shows memory per worker, a live stream of tasks, and progress. The book uses it to see whether workers are busy or waiting.

### Swifter

```python
import swifter
results = df.swifter.progress_bar(False).apply(ols_lstsq_raw, axis=1, raw=True)
```

Swifter runs the function on a sample first. If a vectorized call works, it uses that. Otherwise it estimates the run time and chooses between plain `apply` and Dask. It is a one-line change, useful when you do not want to tune partitions yourself.

## Polars

Polars is a DataFrame library written in Rust, built on Arrow memory. The book's comparison with pandas:

| | pandas | Polars |
|---|---|---|
| API | many ways to do the same thing | one expression API, more consistent |
| Memory format | NumPy, Arrow optional | Arrow throughout |
| Execution | eager | eager or lazy |
| Query optimizer | none | yes, in lazy mode |
| Multiple cores | mostly single-threaded | multi-threaded by default |

In lazy mode you describe the whole query, and Polars optimizes it before running it. A query checked here:

```python
import polars as pl

q = (
    pl.from_pandas(pdf).lazy()   # pdf: a pandas DataFrame with store, units and price columns
    .filter(pl.col("units") > 0)
    .with_columns(revenue=pl.col("units") * pl.col("price"))
    .group_by("store")
    .agg(pl.col("revenue").sum())
)
print(q.explain())   # shows the optimized plan, with the filter pushed down
result = q.collect()
```

On 5 million rows, this took 13 ms against 79 ms for the equivalent pandas code (Polars 2.2 and pandas 3.1 here). The results matched. `pl.scan_parquet` or `pl.scan_csv` start a lazy query straight from files, so Polars can skip columns and rows it does not need. The streaming engine can process data larger than RAM in batches.

The book's cautions about Polars:

- It is younger than pandas, and fewer libraries accept Polars DataFrames directly. There are also fewer examples online and in the training data of AI coding assistants.
- Its API has changed between versions, so pin the version.
- Benchmarks published by someone else measure their data and their queries. Run your own.

## Takeaways

1. Try a whole-column expression first. Use row-by-row functions only when the logic cannot be written that way, and then use `raw=True` and Numba.
2. Build lists and convert once; never `concat` in a loop.
3. Use Arrow or category dtypes for strings, and nullable dtypes for integers with missing values.
4. Dask parallelizes pandas code with small changes. Partitions and the scheduler choice decide whether it helps.
5. Polars' lazy optimizer and multi-threading often make it several times faster. Weigh that against the cost of migrating and the libraries you depend on.
6. Validation in libraries like scikit-learn costs time. Skip it only with tests in place.

## Try it

Generate the book's data (`np.random.poisson(lam=60, size=(14, 100_000)).T / 60`) and time `iterrows`, `apply(raw=True)` and the closed-form `slopes` function above. Check that all three agree with `numpy.allclose`. Then write the same slope calculation in Polars.

## Self-check

1. Why does a missing value turn an `int64` column into `float64`?
2. What does `raw=True` change in `df.apply(f, axis=1)`?
3. Why does `pd.concat` inside a loop scale badly?
4. What does Polars' lazy mode let it do that eager pandas cannot?

Answers: (1) NumPy integers cannot represent missing values, so pandas switches to a float type that has NaN; (2) each row arrives as a NumPy array instead of a newly built Series; (3) each call copies everything so far, which makes the loop O(n²); (4) optimize the whole query before running it, for example by pushing filters down and reading only the columns it needs.
