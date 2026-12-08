"""Independent Python simulations; not actual MMU/cache/coherence operations."""
from __future__ import annotations

from collections import OrderedDict  # simulate_tlb needs move_to_end
from collections.abc import Callable, Iterable, Mapping
from typing import Any


def simulate_tlb(addresses: Iterable[int], page_table: Mapping[int, int], capacity: int,
                 page_size: int = 4096) -> tuple[list[int], int, int]:
    """LRU virtual-page TLB; missing PTE raises; (physical addresses, hits, misses)."""
    if capacity < 0 or page_size <= 0:
        raise ValueError("nonnegative capacity and positive page size required")
    cache: OrderedDict[int, int] = OrderedDict()
    physical: list[int] = []
    hits = misses = 0
    for address in addresses:
        if not isinstance(address, int) or address < 0:
            raise ValueError("nonnegative integer addresses required")
        page, offset = divmod(address, page_size)
        if page in cache:
            hits += 1
            frame = cache[page]
            cache.move_to_end(page)
        else:
            misses += 1
            frame = page_table[page]
            if not isinstance(frame, int) or frame < 0:
                raise ValueError("nonnegative integer frame required")
            if capacity:
                cache[page] = frame
                if len(cache) > capacity:
                    cache.popitem(last=False)
        physical.append(frame * page_size + offset)
    return physical, hits, misses


def count_false_sharing(writes: Iterable[tuple[Any, int]], line_size: int = 64,
                        word_size: int = 8) -> int:
    """Count last-writer handoffs on a line to another thread's different word.

    Each event is (thread_id, byte_address). Same-word handoffs are true sharing,
    not counted. This simple last-writer metric is NOT hardware invalidations.
    """
    if line_size <= 0 or word_size <= 0 or line_size % word_size:
        raise ValueError("positive aligned line/word sizes required")
    last: dict[int, tuple[Any, int]] = {}
    count = 0
    for thread, address in writes:
        if not isinstance(address, int) or address < 0:
            raise ValueError("nonnegative integer addresses required")
        line, word = address // line_size, address // word_size
        if line in last:
            prev_thread, prev_word = last[line]
            count += prev_thread != thread and prev_word != word
        last[line] = thread, word
    return count


def numa_placement_cost(accesses: Iterable[tuple[int, int]], placements: Mapping[int, int],
                        local_cost: float = 1, remote_cost: float = 3) -> float:
    """Sum costs for (requesting_node,page); no migration or bandwidth model."""
    if local_cost < 0 or remote_cost < 0:
        raise ValueError("nonnegative costs required")
    return sum(local_cost if node == placements[page] else remote_cost for node, page in accesses)


class MarketDataBus:
    """Synchronous ordered callbacks; subscription snapshot per publish.

    Changes during dispatch affect the next publish. Exceptions propagate and
    abort the current dispatch. Single-threaded; reentrant publish is rejected.
    """
    def __init__(self) -> None:
        self._subscribers: dict[str, Callable[[Any], object]] = {}  # dicts preserve insertion (subscription) order
        self._publishing = False

    def subscribe(self, name: str, callback: Callable[[Any], object]) -> None:
        if name in self._subscribers or not callable(callback):
            raise ValueError("unique name and callable required")
        self._subscribers[name] = callback

    def unsubscribe(self, name: str) -> None:
        del self._subscribers[name]

    def publish(self, event: Any) -> None:
        if self._publishing:
            raise RuntimeError("reentrant publish")
        self._publishing = True
        try:
            for callback in list(self._subscribers.values()):
                callback(event)
        finally:
            self._publishing = False
