# Chapter 4: Dictionaries and sets

*High Performance Python, 3rd edition. Code: [04_dict_set](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/04_dict_set)*

Dictionaries and sets find an item by its value instead of its position, in O(1) time on average. The chapter explains how hash tables make that possible, what it costs in memory, and how a bad hash function can make a dictionary slower than a list.

## What they are for

A dictionary maps unique keys to values, and a set holds unique keys with no values. Both need keys that are hashable: they implement `__hash__` and `__eq__`, and the hash does not change while the object is in the table.

| Structure | Find by value | Insert | Notes |
|---|---|---|---|
| Unsorted list | O(n) | O(1) amortized append | keeps order and duplicates |
| Sorted list with `bisect` | O(log n) | O(n), because items shift | keeps sorted order |
| `dict` or `set` | O(1) on average | O(1) amortized on average | needs hashable keys; uses more memory |

"On average" assumes the hash function spreads keys evenly. If many keys share a hash, lookups degrade toward O(n).

### Example: unique first names in a phone book

The book counts the distinct first names in a phone book two ways. The list version checks each name against every name found so far:

```python
def list_unique_names(phonebook):
    unique_names = []
    for name, phonenumber in phonebook:
        first_name, last_name = name.split(" ", 1)
        for unique in unique_names:
            if unique == first_name:
                break
        else:
            unique_names.append(first_name)
    return len(unique_names)

def set_unique_names(phonebook):
    unique_names = set()
    for name, phonenumber in phonebook:
        first_name, last_name = name.split(" ", 1)
        unique_names.add(first_name)
    return len(unique_names)
```

The list version compares each entry with every unique name found so far, so with mostly unique names it is O(n²). The set version is O(n). Measured here with the book's script, a 1,000-entry phone book took 3.8 ms with the list and 0.077 ms with the set, about 50 times faster. The book reports larger ratios for bigger phone books, as expected from O(n²) against O(n).

## How a hash table works

### Inserting

1. Compute `hash(key)`.
2. Mask it down to the table size. With 8 slots the mask is `0b111`, so the slot is `hash(key) & 0b111`.
3. If the slot is empty, store the entry there.
4. If it is taken by an equal key, replace the value. If it is taken by a different key, that is a collision, and the table probes for another slot.

CPython's probe sequence mixes in the higher bits of the hash, so keys whose low bits collide still end up in different places:

```python
perturb >>= 5               # PERTURB_SHIFT
i = (i * 5 + perturb + 1) & mask
```

Since Python 3.6, a dict stores its entries in a dense array in insertion order, and the hash table itself holds only small indexes into that array. This layout uses much less memory than the old one (the CPython developers reported savings of 30% to 95%, depending on how full the table is). It also explains why dicts keep insertion order, which the language has guaranteed since Python 3.7. Sets do not use this layout and have no defined order.

### Looking up

A lookup follows the same probe sequence. At each slot it compares the stored hash with the key's hash first, and calls `__eq__` only when the hashes match. If it reaches an empty slot, the key is not there.

### Deleting

A deleted slot cannot simply be emptied, because a lookup that passes through it would stop early and miss keys stored further along the probe sequence. The slot is marked with a "dummy" value instead, which lookups skip over. The dummies are cleared the next time the table is resized.

### Resizing

When a table gets too full, collisions multiply, so CPython allocates a bigger table and reinserts every entry. Measured here with `sys.getsizeof` on CPython 3.12:

| Structure | Resizes when it reaches this many items | Size in bytes after each resize |
|---|---|---|
| `dict` | 1, 6, 11, 22, 43, 86, 171 | 224, 352, 632, 1168, 2264, 4688, 9304 |
| `set` | 5, 19, 77 | 728, 2264, 8408 |

A dict grows once it is two-thirds full. A set waits until it is about 60% full and then grows fourfold. A single resize is expensive, but because the table grows in proportion to its size, inserts stay O(1) on average. Deleting items does not shrink the table. These thresholds are implementation details that have changed between versions, so measure rather than rely on them.

## Hash functions

### Built-in types

- Small integers hash to themselves. Large integers are reduced modulo 2⁶¹ − 1 on 64-bit builds, so `hash(2**61 - 1) == 0`. `hash(-1)` is `-2`, because CPython uses `-1` internally to signal an error.
- `str` and `bytes` hashes are randomized per process (SipHash, controlled by `PYTHONHASHSEED`), which protects web servers from inputs crafted to collide. The same string hashes differently in two runs, so never store hashes.
- Tuples combine the hashes of their items, so a tuple is hashable only if everything in it is.
- Lists, dicts and sets are not hashable, because their contents can change.
- By default, instances of your own classes compare equal only to themselves and hash by identity.

### Your own keys

If two objects should count as the same key, define `__eq__` and `__hash__` together, from the same fields. A frozen dataclass does that for you:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: int
    y: int

assert Point(1, 1) == Point(1, 1)
assert len({Point(1, 1), Point(1, 1)}) == 1
```

The rule is that equal objects must have equal hashes. The reverse need not hold: different objects can share a hash, and that only costs speed. Fields that feed the hash must not change while the object is a key, which is what `frozen=True` enforces.

### Entropy

The book measures how well a hash spreads keys with Shannon entropy, `S = -∑ p(i) · log p(i)`, where `p(i)` is the probability that a key lands in slot `i`. Entropy is highest when every slot is equally likely. For a set of known keys, an ideal hash maps every key to a different slot.

### How much a bad hash costs

The book's experiment builds sets of all 676 two-letter lowercase strings, once with a hash that always returns 42 and once with a hash that gives each string its own value, then looks up `"zz"` one million times:

```python
class BadHash(str):
    def __hash__(self):
        return 42

class GoodHash(str):
    def __hash__(self):
        return ord(self[1]) + 26 * ord(self[0]) - 2619
```

| Lookup | Book's result | Measured here |
|---|---|---|
| Set with the bad hash | 10.16 s | 7.35 s |
| Set with the good hash | 0.187 s | 0.076 s |
| Plain list (control) | 8.96 s | 3.47 s |

With every key on the same probe chain, the set has to walk past and compare many entries, and it ends up slower than a linear scan of a list. The good hash is about 100 times faster here.

## Namespaces

The second edition showed that `math.sin(x)` in a hot loop is slower than `sin(x)` after `from math import sin`, which is slower again than binding `sin` to a local name. Each dotted name is a dictionary lookup. The 3rd edition code keeps the example but notes that the difference has mostly gone in Python 3.12, because the specializing interpreter caches these lookups. Measured here on 1,000 calls in a loop: `math.sin` took 33.7 µs, `from math import sin` 30.7 µs, and a default argument `sin=math.sin` 30.3 µs. Only a hot loop on an older Python would be worth changing for that.

## Memory

A hash table keeps spare slots so probing stays short, so it uses more memory than a list of the same items. In chapter 12, a set of 12 million words takes about 1.3 GB, while a list of the same words takes 884 MB. When memory matters more than O(1) lookups, a sorted list with `bisect` or a trie can be the better choice.

## Try it

Run the book's `timing_hash_function.py`. Then write a third hash, `return ord(self[0])`, which only uses the first letter, and predict its lookup time before running it. Use `collections.Counter` on the slot numbers `hash(key) & 1023` to see how evenly each hash spreads the 676 keys.

## Self-check

1. Why can't a deleted entry's slot just be set back to empty?
2. Two different objects have the same hash. Is that a bug?
3. Why can't a list be a dictionary key?
4. Why might a 5-item dictionary use more memory than a 5-item list?

Answers: (1) lookups would stop at the empty slot and miss keys stored further along the probe sequence; (2) no, collisions are allowed and only slow things down, but equal objects must have equal hashes; (3) its contents can change, which would change its hash while it is in the table; (4) the table keeps spare slots and stores a hash with each entry.
