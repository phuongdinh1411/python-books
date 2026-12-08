"""Single-slot Condition handshake with cooperative, drain-on-stop shutdown."""
from math import isqrt
from threading import Condition, Thread
import time


def find_prime(start: int, cancelled=lambda: False) -> int | None:
    """First prime >= start, or None if cancellation is observed."""
    n = max(2, start)
    while not cancelled():
        is_prime = True
        for divisor in range(2, isqrt(n) + 1):
            if cancelled():
                return None
            if n % divisor == 0:
                is_prime = False
                break
        if is_prime:
            return n
        n += 1
    return None


class PrimePipeline:
    """One producer/consumer per instance; all protocol state uses one lock.

    Stop discards in-flight search but drains a published slot. sink may run
    outside the lock; a producer waits for its acknowledgement before searching
    again. A blocking sink can delay join indefinitely. Instances are single-use.
    """
    def __init__(self, sink=print, search=find_prime):
        self.condition = Condition()
        self.prime = None
        self.stopped = False
        self.sink = sink
        self.search = search
        self.errors = []
        self._started = False
        self._threads = [Thread(target=self._finder), Thread(target=self._printer)]

    def _cancelled(self):
        with self.condition:
            return self.stopped

    def stop(self):
        with self.condition:
            self.stopped = True
            self.condition.notify_all()

    def _finder(self):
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
            self.stop()
        finally:
            self.stop()

    def _printer(self):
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

    def start(self):
        if self._started:
            raise RuntimeError("pipeline is single-use")
        self._started = True
        # Consumer starts first; producer failures still wake and stop it.
        self._threads[1].start()
        self._threads[0].start()

    def join(self):
        for thread in self._threads:
            thread.join()
        if self.errors:
            raise RuntimeError("prime worker failed") from self.errors[0]


def main(duration=3., sink=lambda value: print(f"Prime found: {value}")):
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
