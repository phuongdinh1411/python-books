"""Chapter 10 reference: Senior/Lead SWE platform patterns at quant firms.

Original teaching code (see chapters/10-lead-swe-quant-platform/README.md):

* ReactiveDAG: glitch-free incremental calculation graph (pricing / risk fan-in).
  Diamond dependencies evaluate once per batch with consistent inputs.
* BitemporalStore: append-only (valid_time, known_time) store for security masters
  and restated vendor data — answers point-in-time queries without lookahead.
* ConflatingMailbox: bounded per-key conflating queue for slow consumers (UIs,
  risk dashboards) that never blocks fast publishers.
"""
from __future__ import annotations

from collections import OrderedDict, deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any, Literal

# ------------------------------------------------------------------ reactive pricing / risk DAG


class CycleError(ValueError):
    pass


def _same(a: Any, b: Any) -> bool:
    """Conservative change detection: True only when `a == b` is a plain truthy bool.
    NumPy arrays / DataFrames (elementwise ==) and anything whose == raises count as
    changed, so they always propagate instead of crashing the update."""
    if a is b:
        return True
    try:
        return bool(a == b)
    except (TypeError, ValueError):
        return False


class ReactiveDAG:
    """Glitch-free incremental computation graph.

    Nodes are either inputs (leaf values) or computed nodes `fn(*dep_values)`.
    When one or more inputs change via `set_inputs`, only the affected downstream
    subgraph is recomputed, in topological order, so every affected node runs
    at most once (no intermediate "glitches" in diamond graphs).

    Updates are atomic: if any node function raises during `add_node`, `rewire` or
    `set_inputs`, every value (and, for `rewire`, the wiring) is rolled back before
    the exception propagates. `eval_counts` still counts the calls that ran.

    `equals(old, new)` decides whether an input really changed; the default treats
    values with elementwise `==` (NumPy arrays) as changed. Pass e.g. a wrapper
    around `np.array_equal` to skip no-op array updates.
    """

    def __init__(self, equals: Callable[[Any, Any], bool] = _same) -> None:
        self._equals = equals
        self._deps: dict[str, tuple[str, ...]] = {}
        self._downstream: dict[str, set[str]] = {}
        self._fn: dict[str, Callable[..., Any] | None] = {}
        self._values: dict[str, Any] = {}
        self.eval_counts: dict[str, int] = {}

    def add_input(self, name: str, value: Any) -> None:
        if name in self._deps:
            raise ValueError(f"node {name!r} already exists")
        self._deps[name] = ()
        self._downstream[name] = set()
        self._fn[name] = None
        self._values[name] = value
        self.eval_counts[name] = 0

    def _validated_deps(self, name: str, deps: Iterable[str], *, check_cycles: bool) -> tuple[str, ...]:
        dep_tuple = tuple(deps)
        if not dep_tuple:
            raise ValueError("computed node must have at least one dependency")
        for d in dep_tuple:
            if d not in self._deps:
                raise KeyError(f"unknown dependency {d!r}")
            if check_cycles and (d == name or self._reaches(name, d)):
                raise CycleError(f"rewiring {name!r} -> {d!r} creates a cycle")
        return dep_tuple

    def add_node(self, name: str, deps: Iterable[str], fn: Callable[..., Any]) -> Any:
        if name in self._deps:
            raise ValueError(f"node {name!r} already exists")
        # A new node has no downstream yet, so it can't close a cycle (and `name`
        # itself is unknown, so a self-dependency fails the unknown-dep check).
        dep_tuple = self._validated_deps(name, deps, check_cycles=False)
        # Evaluate before registering anything, so a raising fn leaves no half-built node.
        value = fn(*(self._values[d] for d in dep_tuple))
        self._deps[name] = dep_tuple
        self._downstream[name] = set()
        self._fn[name] = fn
        self._values[name] = value
        self.eval_counts[name] = 1
        for d in dep_tuple:
            self._downstream[d].add(name)
        return value

    def rewire(self, name: str, deps: Iterable[str], fn: Callable[..., Any]) -> Any:
        """Replace a computed node's dependencies/fn, rejecting cycles atomically."""
        if name not in self._deps or self._fn[name] is None:
            raise KeyError(f"computed node {name!r} not found")
        dep_tuple = self._validated_deps(name, deps, check_cycles=True)
        old_deps, old_fn = self._deps[name], self._fn[name]
        self._wire(name, old_deps, dep_tuple, fn)
        try:
            self._propagate([name], include_roots=True)
        except BaseException:
            self._wire(name, dep_tuple, old_deps, old_fn)  # values already rolled back
            raise
        return self._values[name]

    def _wire(self, name: str, old: tuple[str, ...], new: tuple[str, ...],
              fn: Callable[..., Any] | None) -> None:
        for d in old:
            self._downstream[d].discard(name)
        self._deps[name] = new
        self._fn[name] = fn
        for d in new:
            self._downstream[d].add(name)

    def remove_node(self, name: str) -> None:
        if name not in self._deps:
            raise KeyError(name)
        if self._downstream[name]:
            raise ValueError(f"cannot remove {name!r}; still depended on by {sorted(self._downstream[name])}")
        for d in self._deps.pop(name):
            self._downstream[d].discard(name)
        del self._downstream[name], self._fn[name], self._values[name], self.eval_counts[name]

    def get(self, name: str) -> Any:
        return self._values[name]

    def set_input(self, name: str, value: Any) -> dict[str, Any]:
        return self.set_inputs({name: value})

    def set_inputs(self, updates: dict[str, Any]) -> dict[str, Any]:
        """Atomically update one or more inputs and recompute affected downstream nodes.
        Returns {node: new_value} for all recomputed nodes."""
        for name in updates:
            if name not in self._deps:
                raise KeyError(name)
            if self._fn[name] is not None:
                raise ValueError(f"{name!r} is a computed node, not an input")
        changed = []
        old_inputs = {}
        for name, val in updates.items():
            if not self._equals(self._values[name], val):
                old_inputs[name] = self._values[name]
                self._values[name] = val
                changed.append(name)
        if not changed:
            return {}
        try:
            return self._propagate(changed, include_roots=False)
        except BaseException:
            self._values.update(old_inputs)  # computed nodes were restored by _propagate
            raise

    def _reaches(self, src: str, target: str) -> bool:
        seen = {src}
        stack = [src]
        while stack:
            u = stack.pop()
            for v in self._downstream[u]:
                if v == target:
                    return True
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        return False

    def _eval_one(self, name: str) -> Any:
        fn = self._fn[name]
        assert fn is not None
        val = fn(*(self._values[d] for d in self._deps[name]))
        self._values[name] = val
        self.eval_counts[name] += 1
        return val

    def _propagate(self, roots: list[str], *, include_roots: bool) -> dict[str, Any]:
        # 1. Discover affected subgraph
        affected: set[str] = set()
        queue = deque(roots)
        if include_roots:
            affected.update(roots)
        while queue:
            u = queue.popleft()
            for v in self._downstream[u]:
                if v not in affected:
                    affected.add(v)
                    queue.append(v)
        if not affected:
            return {}

        # 2. Kahn topological order restricted to the affected subgraph.
        #    Remember the old values so a raising fn can't leave a half-updated graph.
        before = {n: self._values[n] for n in affected}
        indeg = {n: len(set(self._deps[n]) & affected) for n in affected}
        ready = deque(sorted(n for n, deg in indeg.items() if deg == 0))
        updated: dict[str, Any] = {}
        try:
            while ready:
                n = ready.popleft()
                updated[n] = self._eval_one(n)
                for v in sorted(self._downstream[n]):
                    if v in indeg:
                        indeg[v] -= 1
                        if indeg[v] == 0:
                            ready.append(v)
        except BaseException:
            self._values.update(before)
            raise
        return updated


# ------------------------------------------------------------------ bitemporal reference store


_RETRACTED = object()  # tombstone: "the assertion at this valid_from was wrong"


@dataclass(frozen=True, slots=True)
class _BitemporalRecord:
    valid_from: Any
    known_at: Any
    seq: int
    value: Any


class BitemporalStore:
    """Append-only bitemporal key-value store (valid_time x known_time).

    Models security masters, corporate actions, and restated vendor feeds:
    * `valid_from`: when the fact became true in the business world.
    * `known_at`: when our system learned (or received a restatement of) the fact.

    `get(key, valid_at, as_of)` returns the value effective at `valid_at` using
    only records with `known_at <= as_of` — never leaking future restatements.

    Two different "it's gone" events, which vendors send and pipelines often confuse:
    * a *new fact* (delisting, sector removed): `put(key, valid_from=d, ..., value=DELISTED)`.
      The key had a real value before `d` and a different one from `d` on.
    * a *retraction* (vendor cancels a record that should never have existed):
      `retract(key, valid_from, known_at)`. As of `known_at` and later, the fact at
      `valid_from` is treated as never asserted, so the previous fact stays in effect.
      Queries with `as_of < known_at` still see the original, so old backtests reproduce.
    """

    def __init__(self) -> None:
        self._records: dict[str, list[_BitemporalRecord]] = {}
        self._last_known: dict[str, Any] = {}
        self._seq = 0

    def _append(self, key: str, valid_from: Any, known_at: Any, value: Any) -> None:
        if key in self._last_known and known_at < self._last_known[key]:
            raise ValueError(f"known_at went backwards for {key!r}: {known_at} < {self._last_known[key]}")
        self._seq += 1
        self._last_known[key] = known_at
        self._records.setdefault(key, []).append(_BitemporalRecord(valid_from, known_at, self._seq, value))

    def put(self, key: str, valid_from: Any, known_at: Any, value: Any) -> None:
        """Append a fact or restatement. `known_at` must be non-decreasing per key."""
        self._append(key, valid_from, known_at, value)

    def retract(self, key: str, valid_from: Any, known_at: Any) -> None:
        """Append a tombstone cancelling the fact asserted at `valid_from`.

        Raises KeyError if no live fact exists at `valid_from` as of `known_at`:
        retracting nothing usually means the cancel references the wrong record."""
        live = self._latest_per_valid_from(key, as_of=known_at)
        if valid_from not in live:
            raise KeyError(f"no live fact for {key!r} at valid_from={valid_from!r}")
        self._append(key, valid_from, known_at, _RETRACTED)

    def _latest_per_valid_from(self, key: str, as_of: Any) -> dict[Any, Any]:
        """{valid_from: latest value known at `as_of`}, with retracted points removed."""
        latest: dict[Any, Any] = {}
        for r in self._records.get(key, ()):
            if r.known_at > as_of:
                break  # records are appended in non-decreasing known_at order
            latest[r.valid_from] = r.value  # later known_at (then later seq) wins
        return {vf: v for vf, v in latest.items() if v is not _RETRACTED}

    def get(self, key: str, valid_at: Any, as_of: Any, default: Any = None) -> Any:
        """Return value effective at `valid_at`, as known at `as_of`."""
        live = self._latest_per_valid_from(key, as_of)
        best = max((vf for vf in live if vf <= valid_at), default=None)
        return default if best is None else live[best]

    def history(self, key: str, as_of: Any) -> list[tuple[Any, Any]]:
        """Effective timeline [(valid_from, value), ...] as known at `as_of`."""
        live = self._latest_per_valid_from(key, as_of)
        return [(vf, live[vf]) for vf in sorted(live)]


# ------------------------------------------------------------------ conflating slow-consumer mailbox


class ConflatingMailbox:
    """Bounded per-key conflating buffer between a fast publisher and a slow consumer.

    Publishing an update for a key that is already queued overwrites the queued value
    in place (conflation) without losing its FIFO slot, so memory scales with the
    number of distinct dirty keys rather than total message volume.

    When a *new* distinct key arrives at `max_keys`:
    * `on_overflow="reject"`: returns False and leaves existing keys intact.
    * `on_overflow="drop_oldest"`: evicts the oldest dirty key and accepts the new one.
    """

    def __init__(self, max_keys: int | None = None,
                 on_overflow: Literal["reject", "drop_oldest"] = "reject") -> None:
        if max_keys is not None and max_keys <= 0:
            raise ValueError("max_keys must be positive or None")
        if on_overflow not in ("reject", "drop_oldest"):
            raise ValueError(f"unknown overflow policy {on_overflow!r}")
        self.max_keys = max_keys
        self.on_overflow = on_overflow
        self._pending: OrderedDict[Any, Any] = OrderedDict()
        self.conflated_count = 0
        self.dropped_count = 0

    def __len__(self) -> int:
        return len(self._pending)

    def publish(self, key: Any, value: Any) -> bool:
        if key in self._pending:
            self._pending[key] = value
            self.conflated_count += 1
            return True
        if self.max_keys is not None and len(self._pending) >= self.max_keys:
            self.dropped_count += 1
            if self.on_overflow == "reject":
                return False
            self._pending.popitem(last=False)  # drop_oldest
        self._pending[key] = value
        return True

    def drain(self, limit: int | None = None) -> list[tuple[Any, Any]]:
        """Pop up to `limit` (or all) dirty (key, latest_value) pairs in FIFO order."""
        if limit is not None and limit < 0:
            raise ValueError("limit must be non-negative")
        out: list[tuple[Any, Any]] = []
        while self._pending and (limit is None or len(out) < limit):
            out.append(self._pending.popitem(last=False))
        return out
