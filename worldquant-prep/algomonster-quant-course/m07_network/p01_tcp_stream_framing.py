"""TCP Stream Framing.

Source: https://algo.monster/problems/quant_ps_tcp_stream_framing (C++ original)

Problem
-------
Reassemble length-prefixed messages (a u16 little-endian length, then the
payload) from arbitrary recv() chunks given as hex. Input: max_length, event
count, events (hex bytes or STATUS).

    MSG length payload_hex    for each complete message ("MSG 0" for a heartbeat)
    BAD_LENGTH n              length > max_length: close and ignore everything after
    STATUS retained moved     bytes kept, and the total bytes copied by compaction

Per read: append, consume from a cursor, then compact once. If the cursor
moved, copy the unconsumed tail to the front and add its length to `moved`.

C++ -> Python
-------------
`sock.recv(n)` has exactly the same "a read is not a message" semantics. In
Python, use a `bytearray` buffer with a cursor plus `int.from_bytes(...,
"little")` or `struct.unpack_from("<H", buf, i)`, and compact with
`del buf[:cursor]` (that's the memmove). asyncio's `StreamReader.readexactly`
does this framing for you. `memoryview` avoids copies when slicing payloads.

Approach
--------
A bytearray plus a cursor, as described above. Each byte is copied at most
once per compaction.
"""

from __future__ import annotations

import struct
import sys


def process_stream(max_length: int, events: list[str]) -> list[str]:
    buf = bytearray()
    moved = 0
    closed = False
    out: list[str] = []
    for ev in events:
        ev = ev.strip()
        if closed:
            continue
        if ev == "STATUS":
            out.append(f"STATUS {len(buf)} {moved}")
            continue
        buf += bytes.fromhex(ev)
        cur = 0
        while len(buf) - cur >= 2:
            (length,) = struct.unpack_from("<H", buf, cur)
            if length > max_length:
                out.append(f"BAD_LENGTH {length}")
                closed = True
                break
            if len(buf) - cur - 2 < length:
                break
            payload = buf[cur + 2 : cur + 2 + length].hex()
            out.append(f"MSG {length} {payload}" if length else "MSG 0")
            cur += 2 + length
        if closed:
            continue
        if cur:
            moved += len(buf) - cur
            del buf[:cur]
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    mx, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_stream(mx, lines[2 : 2 + n]))


SAMPLE_IN = """65535
5
050041434b2031
050041434b20320a0046494c4c203120313030
080052454a45
4354203309
0046494c4c2032203530
"""
SAMPLE_OUT = """MSG 5 41434b2031
MSG 5 41434b2032
MSG 10 46494c4c203120313030
MSG 8 52454a4543542033
MSG 9 46494c4c2032203530
"""

# Own case: a heartbeat, a compaction that moves 3 bytes, a completed message,
# then a bad length closes the connection (the last STATUS prints nothing).
EXTRA_CASES = [
    (
        "4\n6\nSTATUS\n00000300aa\nSTATUS\n0000\n0500\nSTATUS\n",
        "STATUS 0 0\nMSG 0\nSTATUS 3 3\nMSG 3 aa0000\nBAD_LENGTH 5\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
