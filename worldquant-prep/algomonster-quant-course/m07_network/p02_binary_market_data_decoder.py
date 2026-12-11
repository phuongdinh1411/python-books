"""Binary Market Data Decoder.

Source: https://algo.monster/problems/quant_ps_binary_market_data_decoder (C++ original)

Problem
-------
Decode packed little-endian packets given as hex. Packet header: count u16,
seq u32. Then `count` messages, each type u8, length u16, body[length]:

    type 1 Add:     id u64, side u8 (0=B 1=S), price i32, qty u32, symbol 8s
    type 2 Execute: id u64, qty u32
    type 3 Delete:  id u64
    other types:    SKIP type (step over 3 + length bytes)

Prints `PACKET seq count` and one line per message. A message that doesn't
fit in the remaining bytes prints TRUNCATED and stops the packet (the
statement guarantees a known type's length is never below its body size; the
code still treats that as TRUNCATED defensively, instead of decoding the next
message's bytes); a packet
under 6 bytes prints only TRUNCATED. Sequence tracking: `GAP expected seq-1`
when seq jumps ahead, STALE (and nothing decoded) when it goes backwards;
otherwise expected = seq + count.

C++ -> Python
-------------
The C++ lesson is "don't reinterpret_cast packed wire data onto a padded
struct". In Python the right tool is `struct` with an explicit `<` (little
endian, no padding): `struct.Struct("<QBiI8s")` is the Add body, exactly 25
bytes. For bulk decoding, `np.frombuffer(buf, dtype=np.dtype([...],
align=False))` does the same over a whole array of fixed-size records.
`"@"` (native) would insert C padding, which is the same bug as the cast.

Approach
--------
Precompiled `struct.Struct` objects and `unpack_from` at an offset, so the
body is never copied.
"""

from __future__ import annotations

import struct
import sys

HEADER = struct.Struct("<HI")
MSG_HDR = struct.Struct("<BH")
ADD = struct.Struct("<QBiI8s")  # 25 bytes, no padding
EXEC = struct.Struct("<QI")  # 12
DEL = struct.Struct("<Q")  # 8
BODY = {1: ADD, 2: EXEC, 3: DEL}


def decode_packets(packets: list[str]) -> list[str]:
    out: list[str] = []
    expected: int | None = None
    for hexline in packets:
        buf = bytes.fromhex(hexline.strip())
        if len(buf) < HEADER.size:
            out.append("TRUNCATED")
            continue
        count, seq = HEADER.unpack_from(buf, 0)
        out.append(f"PACKET {seq} {count}")
        if expected is not None and seq < expected:
            out.append("STALE")
            continue
        if expected is not None and seq > expected:
            out.append(f"GAP {expected} {seq - 1}")
        expected = seq + count
        off = HEADER.size
        for _ in range(count):
            if len(buf) - off < MSG_HDR.size:
                out.append("TRUNCATED")
                break
            typ, length = MSG_HDR.unpack_from(buf, off)
            body = off + MSG_HDR.size
            if len(buf) - body < length or (typ in BODY and length < BODY[typ].size):
                # a known type whose declared length can't hold its fixed body
                # would read the next message's bytes (or past the packet)
                out.append("TRUNCATED")
                break
            if typ == 1:
                oid, side, price, qty, sym = ADD.unpack_from(buf, body)
                out.append(f"ADD {oid} {'BS'[side]} {price} {qty} {sym.decode().rstrip(' ')}")
            elif typ == 2:
                oid, qty = EXEC.unpack_from(buf, body)
                out.append(f"EXEC {oid} {qty}")
            elif typ == 3:
                (oid,) = DEL.unpack_from(buf, body)
                out.append(f"DEL {oid}")
            else:
                out.append(f"SKIP {typ}")
            off = body + length
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in decode_packets(lines[1 : 1 + n]))


SAMPLE_IN = """2
0200e9030000011900591b00000000000000434a00002c0100004141504c202020200119005a1b00000000000001474a0000c80000004141504c20202020
0200eb030000020c00591b000000000000640000000308005a1b000000000000
"""
SAMPLE_OUT = """PACKET 1001 2
ADD 7001 B 19011 300 AAPL
ADD 7002 S 19015 200 AAPL
PACKET 1003 2
EXEC 7001 100
DEL 7002
"""

# Own case: unknown type 9 (skipped), then a truncated message; a gap; a
# stale resend; a packet too short for its header.
EXTRA_CASES = [
    (
        "4\n020001000000090100ff0308\n000005000000\n000003000000\n0102\n",
        "PACKET 1 2\nSKIP 9\nTRUNCATED\nPACKET 5 0\nGAP 3 4\nPACKET 3 0\nSTALE\nTRUNCATED\n",
    ),
    # Review regression: a known type with a too-short length is TRUNCATED (it used to crash or misread).
    ('2\n010001000000010000\n02000a000000030000020c00070000000000000005000000\n', 'PACKET 1 1\nTRUNCATED\nPACKET 10 2\nGAP 2 9\nTRUNCATED\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
