"""The Cost Model: What Big-O Hides.

Source: https://algo.monster/courses/quant/quant_cost_model_beyond_big_o (C++)

Interview prompt
----------------
"Both loops are O(n). Why is one twice as slow per update?"

Model
-----
Big-O counts iterations. It says nothing about what a single iteration makes
the machine do. A cost model walks one iteration of the hot path (the code
that runs once per market update) and asks seven questions, in this order:

    1. Where does the data live, and how does the loop step through it?
    2. Does the body allocate?
    3. Does it copy more bytes than it looks like it does?
    4. Can the CPU predict the branches?
    5. Can the compiler see and inline the calls?
    6. Is the benchmark measuring the real hot path?
    7. Can the body wait on the OS, a lock, the network, or a log?

The rest of Module 1 answers 1-6 (locality, allocation, copies, branching,
dispatch, benchmarking). Modules 4, 6 and 7 cover question 7.

C++ shape
---------
    for (const MarketUpdate& update : updates)
        if (update.symbol[0] == 'A') apply_update(update);

C++ -> Python
-------------
The same seven questions apply in Python, but the expensive items change:

* Q1: a Python `list` holds pointers to boxed objects, so every element read
  is a pointer chase. `array`/NumPy give you real contiguous storage.
* Q2: almost everything allocates: a new int above 256, a tuple, a dict, a
  bound method, an f-string. Allocation-free Python barely exists, so the goal
  is to allocate less per iteration.
* Q3: plain assignment never copies. Slices, `list(x)`, `dict(x)`,
  `.copy()` and `deepcopy` do.
* Q4: the interpreter's own dispatch branch dwarfs your `if`. Branch
  prediction shows up in NumPy and C extensions, not in bytecode.
* Q5: CPython has no inliner (3.12). Every `obj.method()` is a dictionary
  lookup plus a call. Hoist lookups into locals, or move the loop into C
  (NumPy, `sum`, `map`, comprehensions).
* Q6: `timeit` / `perf_counter_ns`, warmup, and keep the result alive.
* Q7: `print`, `logging`, `open`, `time.sleep`, `Lock.acquire`, socket calls.

`audit_hot_loop` below turns the checklist into a static pass over Python
source. It doesn't replace profiling. It gives you a written list of what to
check before you measure.

Say it out loud
---------------
* "Why might your O(n) loop be slower than theirs?" -> "I'd compare one
  iteration from each: what memory it reads, what it copies or allocates,
  which calls and branches it hits."
* "Walk me through this hot path." -> follow one input through the loop and
  expand every read, branch and call into the work it causes.
* "How would you make it faster?" -> name the suspected cost, the mechanism,
  and the measurement that would confirm it.

Checkpoint: after confirming both are O(n), inspect how much real work one
iteration does (not line count, not Big-O).
"""

from __future__ import annotations

import ast
import timeit
from dataclasses import dataclass

QUESTIONS = {
    1: "data location / traversal",
    2: "allocation",
    3: "hidden copy",
    4: "branch",
    5: "dynamic dispatch / no inlining",
    6: "measurement",
    7: "OS / lock / network / log wait",
}

_COPY_CALLS = {"list", "dict", "set", "tuple", "bytes", "deepcopy", "copy"}
_WAIT_CALLS = {"print", "open", "input", "sleep", "acquire", "wait", "recv",
               "send", "sendall", "debug", "info", "warning",
               "error", "exception", "write", "flush"}  # fmt: skip
_GROW_METHODS = {"append", "extend", "insert", "add", "update", "setdefault"}


@dataclass(frozen=True)
class Finding:
    line: int
    question: int
    note: str

    def __str__(self) -> str:
        return f"line {self.line}: Q{self.question} {QUESTIONS[self.question]}: {self.note}"


def _call_name(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


class _LoopAuditor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.depth = 0
        self.findings: list[Finding] = []

    def _add(self, node: ast.AST, q: int, note: str) -> None:
        if self.depth:
            self.findings.append(Finding(node.lineno, q, note))

    def _loop(self, node: ast.For | ast.While) -> None:
        # The loop header itself runs once; only the body is "per iteration".
        if isinstance(node, ast.For):
            self.visit(node.iter)
        else:
            self.depth += 1
            self.visit(node.test)
            self.depth -= 1
        self.depth += 1
        for stmt in node.body + node.orelse:
            self.visit(stmt)
        self.depth -= 1

    visit_For = visit_While = _loop  # noqa: N815

    def visit_If(self, node: ast.If) -> None:
        self._add(node, 4, "data-dependent `if`; predictable? could it be a mask?")
        self.generic_visit(node)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self._add(node, 4, "conditional expression")
        self.generic_visit(node)

    def _alloc(self, node: ast.AST, what: str) -> None:
        self._add(node, 2, f"{what} allocates a new object each iteration")
        self.generic_visit(node)

    def visit_List(self, node):  # noqa: N802
        self._alloc(node, "list literal")

    def visit_Dict(self, node):  # noqa: N802
        self._alloc(node, "dict literal")

    def visit_Set(self, node):  # noqa: N802
        self._alloc(node, "set literal")

    def visit_ListComp(self, node):  # noqa: N802
        self._alloc(node, "list comprehension")

    def visit_DictComp(self, node):  # noqa: N802
        self._alloc(node, "dict comprehension")

    def visit_JoinedStr(self, node):  # noqa: N802
        self._alloc(node, "f-string")

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if isinstance(node.slice, ast.Slice) and isinstance(node.ctx, ast.Load):
            self._add(node, 3, "slice copies the selected elements")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = _call_name(node)
        if name in _COPY_CALLS:
            self._add(node, 3, f"`{name}(...)` builds a copy")
        elif name in _GROW_METHODS:
            self._add(node, 2, f"`.{name}()` may grow (reallocate) the container")
        elif name in _WAIT_CALLS:
            self._add(node, 7, f"`{name}` can block on the OS, a lock, or I/O")
        elif name[:1].isupper():
            self._add(node, 2, f"`{name}(...)` constructs an object")
        if isinstance(node.func, ast.Attribute):
            self._add(node, 5, f"`.{name}` is looked up dynamically every call; hoist it?")
        self.generic_visit(node)


def audit_hot_loop(source: str) -> list[Finding]:
    """Flag per-iteration costs inside every `for`/`while` body in `source`."""
    auditor = _LoopAuditor()
    auditor.visit(ast.parse(source))
    return sorted(auditor.findings, key=lambda f: (f.line, f.question))


EXAMPLE = '''
for update in updates:
    if update.symbol[0] == "A":
        key = f"{update.symbol}:{update.sequence}"
        recent.append({"px": update.price, "qty": update.qty})
        logger.debug("applied %s", key)
        book.apply_update(update)
'''


# Two O(n) loops over the same data: same growth rate, different work per
# iteration. Q1/Q2/Q5 explain the gap, not Big-O.
def _lean(prices: list[int]) -> int:
    return sum(prices)


def _heavy(prices: list[int]) -> int:
    total = 0
    for p in prices:
        row = {"px": p}  # allocation (Q2)
        total += row["px"]  # hash lookup + another dispatch (Q5)
    return total


def main() -> None:
    print("Audit of the example loop:")
    for finding in audit_hot_loop(EXAMPLE):
        print("  ", finding)

    prices = list(range(19_000, 19_000 + 100_000))
    assert _lean(prices) == _heavy(prices)
    for fn in (_lean, _heavy):
        t = min(timeit.repeat(lambda: fn(prices), number=5, repeat=5)) / 5
        print(f"{fn.__name__:>6}: {t / len(prices) * 1e9:6.1f} ns per update (both O(n))")


if __name__ == "__main__":
    main()
