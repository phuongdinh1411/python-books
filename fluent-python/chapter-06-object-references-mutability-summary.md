# Chapter 6 – Object References, Mutability, and Recycling

## Core Idea
Python variables are **labels attached to objects**, not boxes that contain values. This mental model is essential for understanding assignment, copying, equality vs. identity, and how mutable arguments behave inside functions.

## Variables Are Labels, Not Boxes
```python
a = [1, 2, 3]
b = a         # b is another label on the SAME list
b.append(4)
a             # [1, 2, 3, 4]  — a and b see the same object
```
Assignment never copies an object. It binds a name to an existing object.

## Identity vs. Equality
- `==` calls `__eq__`: tests **value** equality
- `is` tests **identity**: whether two names refer to the exact same object
```python
a = [1, 2]
b = [1, 2]
a == b    # True  (same value)
a is b    # False (different objects)
```
`is` is appropriate for comparing against singletons: `x is None`, `x is True`.

## The Relative Immutability of Tuples
Tuple elements cannot be reassigned, but if an element is a mutable object, the object itself can change:
```python
t = (1, 2, [30, 40])
t[2].append(50)   # OK — list inside tuple mutated
t                 # (1, 2, [30, 40, 50])
```

## Copies Are Shallow by Default
```python
import copy
l1 = [[1, 2], [3, 4]]
l2 = list(l1)         # shallow copy
l2[0].append(99)
l1[0]                 # [1, 2, 99]  — inner list shared!

l3 = copy.deepcopy(l1)  # deep copy: new objects recursively
```
Shallow copies are made by: slices (`a[:]`), `list(a)`, `dict(d)`, `copy.copy()`.

## Function Parameters as References
Python uses **call by sharing**: functions receive copies of references to objects, not copies of objects themselves.
```python
def append_one(lst):
    lst.append(1)     # mutates the original

a = [0]
append_one(a)
a   # [0, 1]
```

### Mutable Defaults Are Dangerous
```python
def add_item(item, bag=[]):   # WRONG: shared mutable default
    bag.append(item)
    return bag

add_item('a')  # ['a']
add_item('b')  # ['a', 'b']  — same list reused!
```
Fix: use `None` as default and create a new list inside the function.

### Defensive Copies
If a function must not let callers mutate its internal state:
```python
class Bus:
    def __init__(self, passengers=None):
        if passengers is None:
            self.passengers = []
        else:
            self.passengers = list(passengers)  # copy the input
```

## `del` and Garbage Collection
`del` removes a **reference** (a name binding), not the object. The object is garbage-collected only when no more references remain.
- CPython uses **reference counting** with a supplementary cycle-detecting GC
- Finalization timing is implementation-dependent; `__del__` may run in awkward contexts and is not a reliable resource-management strategy
- Use `weakref.ref()` to hold a reference that does not prevent GC

## Python Tricks with Immutables (Interning)
CPython interns small integers (typically -5 to 256) and many short strings. `a is b` may unexpectedly return `True` for these values. Never rely on `is` for equality of immutable literals; always use `==`.

## Copying is an ownership decision

A shallow copy separates the outer container while sharing nested objects. A deep copy uses a memo to preserve repeated references and handle cycles; it does not promise that every reachable object becomes new. Functions and classes, for example, are normally reused. File handles and network connections are not ordinary cloneable values.

Choose the ownership contract explicitly: borrowed input, copied container, or independent nested state. Copying on input does not protect an internal list that is later returned directly from a property.

Weak references are useful for caches and registries that should not extend an object's lifetime. Not every object supports weak references; slotted classes need a `__weakref__` slot unless support is inherited. Use context managers for timely resource cleanup instead of depending on garbage collection.

## Copying object graphs and finalization

The `Bus` / `HauntedBus` / `TwilightBus` examples distinguish three ownership bugs: sharing nested state through a shallow copy, retaining a mutable default across calls, and unexpectedly mutating a caller's list because the constructor kept its reference. A deliberate constructor copy fixes the third issue, but only at the copied nesting depth.

`deepcopy` uses a memo to handle cycles and preserve repeated-reference relationships within the copied graph. It does not simply duplicate every occurrence independently. User classes can customize copying, and resources such as sockets are not ordinary copyable data.

`del` removes a binding or container entry, not an object by command. The book uses `weakref.finalize` to observe when the last strong reference disappears, and points to the companion website for extensive weak-reference coverage. Weak references do not keep their referents alive; deterministic resource release still belongs in explicit cleanup or context managers.

### Focused example: deep copies preserve relationships inside a new graph

Deep copying separates the new graph from the original, but preserves repeated references inside the new graph.

```python
from copy import copy, deepcopy

passengers = ['Alice']
buses = [passengers, passengers]
shallow = copy(buses)
deep = deepcopy(buses)
assert shallow is not buses
assert shallow[0] is passengers
assert deep[0] is deep[1]
assert deep[0] is not passengers
passengers.append('Bob')
assert shallow[1] == ['Alice', 'Bob']
assert deep[1] == ['Alice']

cycle = []
cycle.append(cycle)
cloned_cycle = deepcopy(cycle)
assert cloned_cycle is not cycle
assert cloned_cycle[0] is cloned_cycle
```

The memo is essential: without it, cycles would recurse indefinitely and aliases could turn into independent copies, changing the model. Copying a value is therefore not just about its contents; it is about which relationships should stay shared. Weak references and finalizers address lifetime observation, not copying or deterministic resource ownership.

Source: pp. 208–224, especially copy examples, pp. 211–218, and deletion/recycling, pp. 219–221.

## Worked example (standalone)

```python
from copy import deepcopy

shared = ['Ada']
original = [shared, shared]
shallow = original.copy()
deep = deepcopy(original)

assert shallow is not original
assert shallow[0] is shared
assert deep[0] is deep[1]       # sharing preserved inside the copy
assert deep[0] is not shared

shared.append('Grace')
assert shallow == [['Ada', 'Grace'], ['Ada', 'Grace']]
assert deep == [['Ada'], ['Ada']]

def rebind(items):
    items = ['local']

def mutate(items):
    items.append('visible')

values = []
rebind(values)
assert values == []
mutate(values)
assert values == ['visible']
```

## Practice and self-check

1. Predict: if two outer-list entries point at one inner list, does `deepcopy` create one or two copied inner lists?
2. Implement: a `Roster` that copies incoming names and returns a tuple snapshot to callers.
3. Decide: why should a database connection not be deep-copied to create an independent transaction?

<details>
<summary>Answer cues</summary>

1. One, shared by both copied entries, because of the memo.
2. Store `list(names)` and expose `tuple(self._names)`; immutable strings make a shallow boundary sufficient.
3. Connection state includes external resources and protocol state. Open a connection through its supported API and manage its lifetime explicitly.

</details>

Related: [sequence aliasing](chapter-02-array-of-sequences-summary.md), [resource scopes](chapter-18-with-match-else-summary.md). Reference: [copy module](https://docs.python.org/3/library/copy.html).

## Closing Thoughts
The reference model means: every assignment is cheap (just a pointer copy), mutation through aliases is always possible with mutable objects, and accidental sharing is the most common source of subtle bugs. Defensive copies and `None`-as-default patterns are the primary antidotes.
