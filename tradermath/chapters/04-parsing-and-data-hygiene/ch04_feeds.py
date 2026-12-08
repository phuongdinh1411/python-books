"""Chapter 4 reference: parsing and data hygiene (original teaching code).

LengthPrefixFramer, FIX tag=value parsing, SequenceTracker (dups/gaps/reordering),
flag_bad_ticks, merge_sorted_streams, replay_positions.
"""
from __future__ import annotations

import heapq
import math
import statistics
import struct
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from operator import itemgetter
from typing import Any, Literal

# --------------------------------------------------------------------------- framing

class FramingError(ValueError):
    pass


class LengthPrefixFramer:
    """Frames are [uint32 big-endian length][payload]. Feed arbitrary chunks;
    complete payloads come out in order. Partial data at finish() is an error."""

    HEADER = struct.Struct(">I")

    def __init__(self, max_payload: int = 1 << 20):
        self.max_payload = max_payload
        self._buf = bytearray()
        self._closed = False

    def feed(self, chunk: bytes) -> list[bytes]:
        if self._closed:
            raise FramingError("feed after finish")
        self._buf += chunk
        out, pos, h = [], 0, self.HEADER.size
        while len(self._buf) - pos >= h:
            (n,) = self.HEADER.unpack_from(self._buf, pos)
            if n > self.max_payload:
                self._closed = True  # fail closed: we can't resynchronise a length stream
                raise FramingError(f"frame of {n} bytes exceeds limit {self.max_payload}")
            if len(self._buf) - pos - h < n:
                break
            out.append(bytes(self._buf[pos + h:pos + h + n]))
            pos += h + n
        del self._buf[:pos]  # one compaction per feed, not one per frame
        return out

    def finish(self) -> None:
        self._closed = True
        if self._buf:
            raise FramingError(f"{len(self._buf)} trailing bytes: truncated frame")


def encode_frame(payload: bytes) -> bytes:
    return LengthPrefixFramer.HEADER.pack(len(payload)) + payload


# --------------------------------------------------------------------------- FIX

SOH = b"\x01"


def fix_checksum(data: bytes) -> str:
    """FIX CheckSum(10): sum of all bytes before the '10=' field, mod 256, 3 digits."""
    return f"{sum(data) % 256:03d}"


def build_fix(fields: list[tuple[int, str]], begin: str = "FIX.4.4") -> bytes:
    """Build a message: adds BeginString(8), BodyLength(9) and CheckSum(10)."""
    body = b"".join(f"{t}={v}".encode() + SOH for t, v in fields)
    head = f"8={begin}".encode() + SOH + f"9={len(body)}".encode() + SOH
    return head + body + f"10={fix_checksum(head + body)}".encode() + SOH


def parse_fix(msg: bytes) -> list[tuple[int, str]]:
    """Parse and validate one complete FIX message. Returns fields in order
    (repeating groups mean a tag can occur more than once, so not a dict)."""
    if not msg.endswith(SOH):
        raise ValueError("message must end with SOH")
    fields: list[tuple[int, str]] = []
    for raw in msg[:-1].split(SOH):
        tag, sep, val = raw.partition(b"=")
        if not sep or not tag.isdigit() or not val:
            raise ValueError(f"malformed field {raw!r}")
        fields.append((int(tag), val.decode()))
    if [t for t, _ in fields[:2]] != [8, 9] or fields[-1][0] != 10:
        raise ValueError("must start with 8, 9 and end with 10")
    start = msg.index(SOH, msg.index(SOH) + 1) + 1  # first byte after the 9= field
    end = msg.rindex(SOH + b"10=") + 1              # SOH-delimited start of the trailer 10= field
    if int(fields[1][1]) != end - start:
        raise ValueError("BodyLength mismatch")
    if fields[-1][1] != fix_checksum(msg[:end]):
        raise ValueError("CheckSum mismatch")
    return fields


# --------------------------------------------------------------------------- sequencing

@dataclass(frozen=True)
class Event:
    kind: Literal["msg", "dup", "gap"]
    seq: int                 # for gap: first missing seq
    payload: Any = None
    end: int | None = None   # for gap: last missing seq (inclusive)


class SequenceTracker:
    """Restore order on one sequenced stream (one session/channel).

    * seq == expected      -> delivered, then any buffered successors are drained
    * seq <  expected      -> duplicate (already delivered or declared lost)
    * seq >  expected      -> held in a reorder buffer, hoping the gap fills
    * buffer over capacity -> give up on the hole: emit a gap event, skip ahead
    A real feed handler would request a retransmission (or snapshot) on a gap.
    """

    def __init__(self, first_seq: int = 1, reorder_capacity: int = 16):
        self.expected = first_seq
        self.capacity = reorder_capacity
        self._held: dict[int, Any] = {}

    def on_message(self, seq: int, payload: Any) -> list[Event]:
        if seq < self.expected or seq in self._held:
            return [Event("dup", seq, payload)]
        if seq > self.expected:
            self._held[seq] = payload
            return self._give_up() if len(self._held) > self.capacity else []
        self.expected += 1
        return [Event("msg", seq, payload), *self._drain()]

    def flush(self) -> list[Event]:
        """End of stream: declare every remaining hole and release buffered messages."""
        out: list[Event] = []
        while self._held:
            out += self._give_up()
        return out

    def _give_up(self) -> list[Event]:
        nxt = min(self._held)
        gap = Event("gap", self.expected, end=nxt - 1)
        self.expected = nxt
        return [gap, *self._drain()]

    def _drain(self) -> list[Event]:
        out: list[Event] = []
        while self.expected in self._held:
            out.append(Event("msg", self.expected, self._held.pop(self.expected)))
            self.expected += 1
        return out


# --------------------------------------------------------------------------- bad ticks

def flag_bad_ticks(prices: Iterable[float], window: int = 5, max_rel_dev: float = 0.05) -> list[bool]:
    """True = suspicious. A price is bad if non-positive / non-finite, or deviates by
    more than max_rel_dev from the median of the previous `window` *good* prices.
    Using only past good prices means one spike can't poison its own reference
    and the check is causal (usable live)."""
    good: deque[float] = deque(maxlen=window)
    flags: list[bool] = []
    for p in prices:
        bad = not (p > 0 and math.isfinite(p))  # NaN > 0 is False, so NaN is caught too
        if not bad and good:
            ref = statistics.median(good)
            bad = abs(p - ref) > max_rel_dev * ref
        flags.append(bad)
        if not bad:
            good.append(p)
    return flags


# --------------------------------------------------------------------------- replay

def merge_sorted_streams(streams: list[Iterable[Any]], key: Callable[[Any], Any]) -> Iterator[tuple[int, Any]]:
    """Deterministically merge already-sorted streams. Yields (source_index, item).
    Ties on key go to the lower source index, then that source's own order.
    Raises if any source is out of order (instead of silently mis-merging)."""
    def checked(i: int, it: Iterable[Any]) -> Iterator[tuple[tuple[Any, int, int], Any]]:
        prev = None
        for n, item in enumerate(it):
            k = key(item)
            if prev is not None and k < prev:
                raise ValueError(f"source {i} not sorted at item {n}")
            prev = k
            yield (k, i, n), item

    merged = heapq.merge(*(checked(i, s) for i, s in enumerate(streams)), key=itemgetter(0))
    for (_, i, _), item in merged:
        yield i, item


_SIDE_SIGN = {"B": 1, "S": -1}


def replay_positions(fills: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Replay fill events {exec_id, symbol, side, qty} into positions.
    Duplicate exec_ids (resends) are ignored, so replay is idempotent; a duplicate id
    with different content is corruption and raises."""
    seen: dict[str, Mapping[str, Any]] = {}
    pos: dict[str, int] = {}
    for f in fills:
        exec_id = f["exec_id"]
        if (prev := seen.get(exec_id)) is not None:
            if prev != f:
                raise ValueError(f"conflicting duplicate {exec_id}")
            continue
        seen[exec_id] = f
        pos[f["symbol"]] = pos.get(f["symbol"], 0) + _SIDE_SIGN[f["side"]] * f["qty"]
    return pos
