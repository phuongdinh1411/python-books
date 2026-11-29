# Chapter 3 – Dictionaries and Sets

## Core Idea
`dict` and `set` are hash-table–based structures that offer O(1) average-case lookup. Understanding their internals — what hashability means, how keys are stored, and the full mapping API — prevents bugs and unlocks idiomatic Python.

## Modern `dict` Syntax
```python
# dict comprehension
prices = {code: price for code, price in data}

# unpacking with **
merged = {**defaults, **overrides}

# merge operator (Python 3.9+)
combined = d1 | d2      # new dict
d1 |= d2                # update d1 in place
```

## Pattern Matching with Mappings
```python
match record:
    case {'action': action, 'object': obj}:
        handle(action, obj)
```
Matching extracts named keys; extra keys in the subject are ignored.

## Hashability
An object is **hashable** if it has a `__hash__()` that never changes during its lifetime, and a `__eq__()` consistent with it.
- Many built-in immutables are hashable, but immutability alone is insufficient
- `tuple` is hashable only if all items are hashable
- User-defined instances are hashable by default (based on `id`)
- Lists, dicts, sets are **not** hashable

## Key Mapping Methods
| Method | Effect |
|---|---|
| `d.setdefault(key, default)` | Returns value if key exists; inserts default and returns it otherwise |
| `d.get(key, default)` | Returns value or default; does not insert |
| `d.update(other)` | Bulk insert/overwrite from mapping, iterable of pairs, or kwargs |
| `d.pop(key, default)` | Remove and return; raises `KeyError` without default |
| `d.popitem()` | Remove and return last-inserted pair (LIFO) |
| `d \| other` | Return new dict merged (Python 3.9+) |

## Handling Missing Keys
```python
# defaultdict: automatically creates missing values
index = collections.defaultdict(list)
for word, page in data:
    index[word].append(page)

# __missing__: customize d[key] when key absent
class StrKeyDict(dict):
    def __missing__(self, key):
        if isinstance(key, str):
            raise KeyError(key)
        return self[str(key)]  # try string version
```

## Mapping Variants
| Class | Purpose |
|---|---|
| `dict` | General-purpose hash map; insertion-ordered since 3.7 |
| `collections.OrderedDict` | Key order matters for equality comparison |
| `collections.ChainMap` | Layered lookup through multiple dicts |
| `collections.Counter` | Counts hashable objects; most_common(), arithmetic |
| `collections.UserDict` | Base class for custom mappings (subclass this, not `dict`) |
| `types.MappingProxyType` | Read-only view of a mapping |

## Dictionary Views
`d.keys()`, `d.values()`, `d.items()` return **live views** that reflect mutations:
```python
d = {'a': 1, 'b': 2}
keys = d.keys()
d['c'] = 3
list(keys)  # ['a', 'b', 'c']  — view updated automatically
```
`dict_keys` and `dict_items` support set operators (`&`, `|`, `-`, `^`):
```python
d1.keys() & d2.keys()   # keys in both dicts
d1.keys() | {'x', 'y'}  # union with a set
```

## Set Theory
Sets are unordered collections of unique hashable objects.
```python
s = {1, 2, 3}         # set literal (not empty — {} makes a dict)
empty = set()
s2 = {x**2 for x in range(5)}  # set comprehension
```

### Set Operations
| Operator | Method | Description |
|---|---|---|
| `a & b` | `a.intersection(b)` | Common elements |
| `a \| b` | `a.union(b)` | All elements |
| `a - b` | `a.difference(b)` | In a but not b |
| `a ^ b` | `a.symmetric_difference(b)` | In one but not both |

`frozenset` is the immutable, hashable variant of `set` (usable as dict key or set element).

## Practical Consequences of Hash Tables
- Keys must be hashable; equality and hash must be consistent
- Dict lookup is O(1) average but memory-intensive (sparse table)
- Key insertion order is preserved (Python 3.7+)
- Avoid mutating a dict while iterating over it

## Missing keys, views, and key identity

`defaultdict` calls its factory for `d[key]`, not `d.get(key)`. Likewise, `dict.__missing__` participates in subscription only; methods such as `get` and membership testing do not invoke it. `setdefault(key, expensive())` evaluates `expensive()` even when the key already exists because arguments are evaluated before the call.

Equal keys with equal hashes occupy one mapping entry: `1`, `1.0`, and `True` collapse to the same key. Hash collisions between unequal objects are allowed and are resolved by equality checks. Average O(1) lookup assumes reasonable hash distribution and bounded hash/equality costs.

`MappingProxyType` blocks writes through the proxy but reflects changes to its source. It is neither a snapshot nor deep immutability. Item views are set-like when their values are hashable; key views always have hashable elements. Value views have no set algebra.

## Ordering, layered configuration, and persistent mappings

`OrderedDict` remains useful for frequent reordering with `move_to_end` and for order-sensitive equality between two ordered dictionaries. Ordinary dict insertion order does not make ordinary dict equality order-sensitive. `ChainMap` searches mappings left to right but writes only to the first mapping: a configuration override does not modify the fallback mapping.

`shelve.Shelf` is a persistent mutable mapping with string keys and pickled values. Use a context manager to close it. In-place edits to a retrieved mutable value are not automatically persisted under the default settings; reassign the value, or deliberately choose `writeback=True` with its memory and synchronization costs. Never load an untrusted shelf: pickle deserialization can execute code.

`MappingProxyType` is a live read-only façade, not an immutable snapshot. Changes through the underlying mapping remain visible. Mapping patterns match existing keys, allow extra keys, and can capture them with `**rest`; they do not use missing-key hooks to create values.

### Focused example: read-only access is not a frozen snapshot

A configuration layer controls where writes land; a proxy controls which reference can write. Neither automatically freezes all underlying values.

```python
from collections import ChainMap, OrderedDict
from types import MappingProxyType

fallback = {'theme': 'light', 'timeout': 30}
overrides = {}
config = ChainMap(overrides, fallback)
config['theme'] = 'dark'
assert overrides == {'theme': 'dark'}
assert fallback['theme'] == 'light'
assert config['timeout'] == 30

readonly = MappingProxyType(overrides)
overrides['theme'] = 'blue'
assert readonly['theme'] == 'blue'
try:
    readonly['theme'] = 'red'
except TypeError:
    pass
else:
    raise AssertionError('proxy allowed assignment')

ordered = OrderedDict([('a', 1), ('b', 2)])
ordered.move_to_end('a')
assert list(ordered) == ['b', 'a']
assert ordered != OrderedDict([('a', 1), ('b', 2)])
assert dict(ordered) == {'a': 1, 'b': 2}
```

For a snapshot, copy the mapping first, then decide whether its nested values also need copying. For a shelf, explicitly write a changed record back: `record = db[key]; record.append(value); db[key] = record`. `writeback=True` changes caching and synchronization costs rather than solving ownership generally.

Source: “Variations of dict,” pp. 95–99; “Immutable Mappings,” pp. 99–100; mapping patterns, pp. 81–83. The shelf persistence/security cautions are practical API guidance; see [shelve documentation](https://docs.python.org/3/library/shelve.html).

## Worked example (standalone)

```python
from collections import defaultdict
from types import MappingProxyType

groups = defaultdict(list)
assert groups.get('missing') is None
assert 'missing' not in groups

groups['python'].append('Fluent Python')
assert groups['python'] == ['Fluent Python']

config = {'timeout': 5}
readonly = MappingProxyType(config)
config['timeout'] = 10
assert readonly['timeout'] == 10

keys = {1: 'integer', 1.0: 'float', True: 'boolean'}
assert len(keys) == 1
assert keys[1] == 'boolean'

assert {'a': 1, 'b': 2}.keys() & {'b', 'c'} == {'b'}
```

## Practice and self-check

1. Predict: does `groups.get('new', [])` insert a key?
2. Implement: group `(word, page)` pairs, keeping each page only once per word. Choose the factory accordingly.
3. Decide: use `ChainMap` or a merged dict for configuration that must reflect later changes to its layers?

<details>
<summary>Answer cues</summary>

1. No. Only missing-key subscription invokes the factory.
2. Use `defaultdict(set)` and `.add(page)`; sort at display time if order matters.
3. `ChainMap` keeps references to layers; a merge is a shallow snapshot. Writes through a ChainMap normally affect its first mapping only.

</details>

Related: [custom mapping inheritance](chapter-14-inheritance-summary.md). Reference: [mapping types](https://docs.python.org/3/library/stdtypes.html#mapping-types-dict).

## Closing Thoughts
Dicts and sets underpin much of Python. The `setdefault`/`__missing__` hooks, the `defaultdict` class, and set operators on dict views are all tools that reduce boilerplate. Choose the right mapping variant for the job: `Counter` for tallying, `ChainMap` for layered configuration, `UserDict` when subclassing.
