"""Single-slot Condition handshake with cooperative, drain-on-stop shutdown."""
from __future__ import annotations

import time
from collections.abc import Callable
from math import isqrt
from threading import Condition, Thread


def find_prime(start: int, cancelled: Callable[[], bool] = lambda: False) -> int | None:
    """First prime >= start, or None if cancellation is observed."""
    n = max(2, start)
    while not cancelled():
        for divisor in range(2, isqrt(n) + 1):
            if cancelled():
                return None
            if n % divisor == 0:
                break
        else:  # no divisor found: n is prime
            return n
        n += 1
    return None


class PrimePipeline:
    """One producer/consumer per instance; all protocol state uses one lock.

    Stop discards in-flight search but drains a published slot. sink may run
    outside the lock; a producer waits for its acknowledgement before searching
    again. A blocking sink can delay join indefinitely. Instances are single-use.
    """
    def __init__(self, sink: Callable[[int], object] = print,
                 search: Callable[[int, Callable[[], bool]], int | None] = find_prime) -> None:
        self.condition = Condition()
        self.prime: int | None = None
        self.stopped = False
        self.sink = sink
        self.search = search
        self.errors: list[BaseException] = []
        self._started = False
        self._finder_thread = Thread(target=self._finder)
        self._printer_thread = Thread(target=self._printer)

    def _cancelled(self) -> bool:
        with self.condition:
            return self.stopped

    def stop(self) -> None:
        with self.condition:
            self.stopped = True
            self.condition.notify_all()

    def _finder(self) -> None:
        try:
            candidate = 2
            while True:
                value = self.search(candidate, self._cancelled)
                with self.condition:
                    # Search may finish concurrently with stop; never publish
                    # after shutdown has begun, even if it found a valid prime.
                    if self.stopped or value is None:
                        return
                    self.prime = value
                    self.condition.notify_all()
                    self.condition.wait_for(lambda: self.prime is None or self.stopped)
                    if self.stopped:
                        return
                candidate = value + 1
        except BaseException as exc:
            with self.condition:
                self.errors.append(exc)
        finally:
            self.stop()

    def _printer(self) -> None:
        try:
            while True:
                with self.condition:
                    self.condition.wait_for(lambda: self.prime is not None or self.stopped)
                    if self.prime is None:
                        return
                    value = self.prime
                self.sink(value)
                with self.condition:
                    self.prime = None  # acknowledgement follows successful consumption
                    self.condition.notify_all()
        except BaseException as exc:
            with self.condition:
                self.prime = None
                self.errors.append(exc)
            self.stop()

    def start(self) -> None:
        if self._started:
            raise RuntimeError("pipeline is single-use")
        self._started = True
        # Consumer starts first; producer failures still wake and stop it.
        self._printer_thread.start()
        self._finder_thread.start()

    def join(self) -> None:
        for thread in (self._finder_thread, self._printer_thread):
            thread.join()
        if self.errors:
            raise RuntimeError("prime worker failed") from self.errors[0]


def main(duration: float = 3.0,
         sink: Callable[[int], object] = lambda value: print(f"Prime found: {value}")) -> None:
    if duration < 0:
        raise ValueError("duration must be nonnegative")
    pipeline = PrimePipeline(sink)
    pipeline.start()
    try:
        time.sleep(duration)  # stop-request timing, not a hard runtime bound
    finally:
        pipeline.stop()
        pipeline.join()


if __name__ == "__main__":
    main()
