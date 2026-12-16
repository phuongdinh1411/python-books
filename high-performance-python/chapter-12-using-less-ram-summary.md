# Chapter 12: Using less RAM

*High Performance Python, 3rd edition. Code: [12_less_ram](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/12_less_ram)*

Fitting a problem in RAM is often the difference between one machine and a cluster. Smaller data also moves through the caches faster. This chapter measures what Python objects really cost, shows compact containers for numbers and text, and finishes with probabilistic data structures, which give approximate answers in a tiny fraction of the memory.

## Why RAM matters

When a program needs more memory than the machine has, the operating system swaps pages to disk, and the program slows down by orders of magnitude. Before you rent a bigger machine or a cluster, check whether a different representation would fit. It also pays when everything already fits, because less data means fewer cache misses (chapter 1).

## Python objects are large

Every Python object carries a header with a reference count and a type pointer, and integers and floats are full objects. Measured with `sys.getsizeof` on CPython 3.12 (64-bit):

| Value | Python size | C equivalent |
|---|---|---|
| `0` or `1` (`int`) | 28 bytes | 8 bytes (`int64`) |
| `2**30` | 32 bytes | 8 bytes |
| `1.0` (`float`) | 24 bytes | 8 bytes (`double`) |
| empty `list` | 56 bytes, plus 8 per slot | |
| empty `tuple` | 40 bytes, plus 8 per item | |

A list of one million distinct integers took about 40 MB here: 8 MB of pointers and 32 MB of `int` objects. CPython caches the integers from −5 to 256, so a list of small repeated values shares those objects and costs only the pointers.

### `array` and NumPy store raw values

```python
from array import array
import numpy as np

a = array("l", range(1_000_000))               # 8 MB: raw 64-bit integers
b = np.arange(1_000_000, dtype=np.int32)       # 4 MB: raw 32-bit integers
```

`array.array` stores values the way C does, but reading an item in Python creates a new `int` object, so loops over it are not faster (chapter 6). NumPy stores values the same way and also does the arithmetic in C. Pick the smallest dtype that holds your range: `int8` holds −128 to 127, `uint16` 0 to 65,535, and `float32` about seven significant digits.

For tables of mostly zeros, `scipy.sparse` stores only the non-zero values and their positions. Measured here with 2,048 by 2,048 matrices: a dense float64 matrix takes 33.6 MB. A CSR sparse matrix took 0.5 MB at 1% density and 10.1 MB at 20% density. Each stored value costs 12 bytes (8 for the value and 4 for its column index), so above about 60% density a sparse matrix uses more memory than a dense one. Speed has a much lower break-even point. Multiplying the matrix by itself took 4.4 ms sparse against 57 ms dense at 1% density, but 75 ms against 48 ms at 5%.

## NumExpr: no intermediate arrays

A NumPy expression such as `-(yt * log(yp) + (1 - yt) * log(1 - yp))` (the cross-entropy loss) creates a full temporary array for each step. NumExpr compiles the whole expression and evaluates it in cache-sized blocks on several threads:

```python
import numexpr as ne
answer = ne.evaluate("-(yt * log(yp) + ((1 - yt) * (log(1 - yp))))")
```

The book reports about 16 times less peak memory and about 17 times the speed on 200 million elements. Measured here on 20 million elements (12 cores):

| Version | Time | Peak memory |
|---|---|---|
| NumPy | 167 ms | 640 MB |
| NumExpr | 25 ms | 160 MB (just the result) |

pandas' `df.eval("...")` and `df.query("...")` use NumExpr when it is installed. The book found `df.eval` without NumExpr to be about five times slower and to use about four times more RAM, so install it.

## Measuring memory correctly

`sys.getsizeof` measures only the object you pass, not the objects it refers to:

```python
import sys
sys.getsizeof([b"abcdefghijklm"]) == sys.getsizeof([b""])   # True, both 64 bytes
```

Better options:

- `pympler.asizeof.asizeof(obj)` walks the references and adds them up. It is an estimate, and objects shared with other structures are counted too.
- `tracemalloc` (in the standard library) records the memory Python allocates, with the line that allocated it. NumPy reports its buffers to it as well.
- `%memit` in IPython, or `memory_profiler`, measures how much the whole process grows, which includes memory that C libraries allocate. The book treats this as the most reliable number.

## Text: bytes and str

Since PEP 393 (Python 3.3), CPython stores each `str` using 1, 2 or 4 bytes per character, depending on the largest character in that string. This is not UTF-8:

```python
import sys
sys.getsizeof("u" * 100_000)   # 100,041: one byte per character plus a header
sys.getsizeof("Σ" * 100_000)   # 200,058: one non-Latin-1 character makes it two bytes each
sys.getsizeof(b"u" * 100_000)  # 100,033: bytes objects have a smaller header
```

A single emoji in a long string makes every character in it cost four bytes. If you only store and compare text and do not need string methods, `bytes` can be smaller.

## Storing many strings: lists, sets and tries

The book stores 12 million unique tokens from English Wikipedia and measures memory and lookup time:

| Container | RAM | Lookup time (book) |
|---|---|---|
| `list`, unsorted | 884 MB | over 3 hours for the test lookups (linear scan) |
| `list`, sorted, with `bisect` | 884 MB | 0.06 s |
| `set` | 1,300 MB | 0.011 s |
| `dict` | 1,643 MB | 0.010 s |
| Marisa trie | 440 MB while building, 39 MB when loaded from disk | 0.06 s |

A trie shares common prefixes between strings: "tax," "taxi" and "taxing" store "tax" once. `marisa-trie` builds a static, compressed trie:

```python
import marisa_trie

words_trie = marisa_trie.Trie(words)    # build once
words_trie.save("words.marisa")

words_trie = marisa_trie.Trie()
words_trie.load("words.marisa")         # later, in the service; or .mmap() to share it between processes
"taxi" in words_trie
words_trie.keys("tax")                  # every word that starts with "tax"
```

It is read-only after building, so it suits lookup tables that are built offline and served by many processes. The book's example is a UK postcode geocoder, which holds about 1.7 million postcodes in about 30 MB. A DAWG (directed acyclic word graph) shares suffixes as well as prefixes, and is smaller still. Other libraries the book tried are `pygtrie` and `lexpy`.

### Text features without a vocabulary: the hashing trick

To turn text into numeric features, scikit-learn's `CountVectorizer` builds a dictionary from each word to a column number. With millions of distinct words and n-grams, that dictionary can be larger than the data itself. `FeatureHasher` (and `HashingVectorizer`) skip the dictionary. They hash each token straight to one of a fixed number of columns, and return a sparse matrix:

```python
from sklearn.feature_extraction import FeatureHasher

docs = ["the cat sat on the mat", "the dog ate my homework", "a cat and a dog"]
fh = FeatureHasher(n_features=2**10, input_type="string")
X = fh.transform(doc.split() for doc in docs)   # sparse, shape (3, 1024)
```

Memory is fixed by `n_features` however many distinct words appear, and new data needs no refit. The costs are occasional collisions, where two words share a column, and the loss of the mapping back from columns to words. Choose `n_features` large enough that collisions do not hurt your model's accuracy.

## Probabilistic data structures

When an approximate answer is good enough, these structures answer specific questions in a few kilobytes or megabytes, whatever the data size. Pick the structure by the question:

| Question | Structure |
|---|---|
| Roughly how many items have I seen, counting repeats? | Morris counter |
| Roughly how many distinct items have I seen? | K-minimum values, HyperLogLog |
| Have I probably seen this item before? | Bloom filter |

### Morris counter

A Morris counter stores only an exponent and increments it with probability 1 / 2^exponent. The count is about 2^exponent. This is the book's version:

```python
from random import random

class MorrisCounter:
    counter = 0

    def add(self, *args):
        if random() < 1.0 / (2 ** self.counter):
            self.counter += 1

    def __len__(self):
        return int(2 ** self.counter)
```

Counting to one million needs an exponent of about 20, which fits in 5 bits. One counter is very noisy. In one run here, after 1,000,000 additions it reported 524,288, an exponent of 19. Averaging several counters, or using a base smaller than 2, reduces the error at the cost of a few more bits.

### K-minimum values (KMV)

Hash every item to a number between 0 and 1. If you have seen n distinct items, the hashes are spread evenly, so the k-th smallest hash is about k / n. KMV keeps only the k smallest hashes and estimates n from the largest of them. Repeats have the same hash, so they do not change the estimate. Two KMV sketches can be combined to estimate the size of a union or an intersection. The relative error shrinks in proportion to 1 / √k.

### Bloom filter

A Bloom filter is a bit array plus several hash functions. To add an item, set the bit at each of its hash positions. To check an item, see whether all its bits are set:

- If any bit is 0, the item was definitely never added.
- If all are 1, it was probably added. Other items may have set those bits, which gives a false positive.

You choose the capacity and the false-positive rate, and those decide the size. There are no false negatives, and items cannot be removed. Two filters of the same size can be merged with a bitwise OR. A scalable Bloom filter chains filters as data grows, for when you do not know the final size, and a timing Bloom filter lets old entries expire, which suits streams. Cuckoo filters support deletion and are often smaller at low error rates.

### HyperLogLog

HyperLogLog splits the hashes into m buckets and, for each bucket, remembers the longest run of leading zero bits it has seen. Long runs are rare, so they show how many distinct hashes went in. A harmonic mean across buckets gives the estimate, with a standard error of about 1.04 / √m. A few kilobytes count hundreds of millions of distinct items to within a few percent, and sketches can be merged by taking the maximum per bucket. The book traces the algorithm from LogLog through SuperLogLog to HyperLogLog, and mentions HyperLogLog++, which corrects errors at small counts.

### How they compare

The book's benchmark code counts about 4.96 million distinct words from Wikipedia. Its saved results, read here from the repository's `_benchmark.clean.pkl`:

| Structure | Estimate of distinct words | Error | Size |
|---|---|---|---|
| Exact `set` (baseline) | 4,956,262 | none | about 1.15 GB |
| HyperLogLog | 4,983,171 | +0.5% | about 578 KB |
| K-minimum values | 4,912,818 | −0.9% | about 19 KB |

The Morris counter and the single LogLog register in the same file count every word, including repeats, so they answer a different question. Error figures are not comparable across structure types. Cardinality sketches report a relative error in the count, while a Bloom filter reports a false-positive probability for each membership check.

## Tips for using less RAM

- Measure first, with `%memit`, `tracemalloc` or Scalene, and find out which structure is large.
- Use NumPy arrays with the smallest dtype that fits, and sparse matrices for mostly-zero data.
- In pandas, use `category` for repeated strings, Arrow strings instead of `object`, and smaller numeric dtypes (chapter 7).
- Load only the columns and rows you need. Process data in chunks or with generators (chapter 5).
- Store large read-only lookup tables in compact structures (tries, sorted arrays) that can be memory-mapped and shared between processes.
- Accept an approximate answer when the question allows it.

## Try it

Insert 10 million random strings into a `set` and into a Bloom filter (for example from the `rbloom` or `pybloom-live` packages) sized for a 1% false-positive rate. Compare memory with `tracemalloc`, then check one million strings that were never inserted and count the false positives.

## Self-check

1. Why does `sys.getsizeof` say a list of long strings and a list of empty strings are the same size?
2. One character in a 1 MB ASCII string is changed to an emoji. Roughly how big is the string now?
3. A Bloom filter says an item is present. What do you know?
4. When does a CSR sparse matrix use more memory than a dense one?

Answers: (1) it counts only the list's own memory (header and pointers), not the strings; (2) about 4 MB, because every character now takes four bytes; (3) it is probably present, and the chance it is not is the filter's false-positive rate; (4) above about 60% density with float64 data, because each stored value also needs a 4-byte column index.
