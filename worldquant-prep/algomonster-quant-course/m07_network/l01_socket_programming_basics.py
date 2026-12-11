"""Socket Programming Basics.

Source: https://algo.monster/courses/quant/quant_socket_programming_basics
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Write the receive loop for an order-entry TCP connection. What happens when
`recv` returns fewer bytes than a message, or two and a half messages?"

Model
-----
* The lifecycle: server `socket -> bind -> listen -> accept`, client
  `socket -> connect`, then `send`/`recv` and `close`. UDP is
  `socket(SOCK_DGRAM) -> bind -> recvfrom` (add `IP_ADD_MEMBERSHIP` to join
  a multicast feed).
* **TCP is a byte stream, not messages.** One `recv` can return part of a
  message, one message, or several plus a fragment. You must **frame**:
  length-prefixed (the usual binary protocol) or delimiter-based (FIX's
  `10=xxx\\x01` trailer). Keep a per-connection buffer, append what arrives,
  and extract complete frames in a loop. `p01_tcp_stream_framing.py` in this
  module is the full problem.
* `send` can also be partial on non-blocking sockets (the kernel buffer is
  full). Track the unsent tail and wait for writability (`EPOLLOUT`).
* Blocking vs non-blocking:
    - blocking + one thread per connection: simple, but context switches;
    - **non-blocking + readiness multiplexing**: `epoll` (Linux), `kqueue`
      (BSD/macOS). One thread serves many sockets. Edge-triggered `epoll`
      requires draining until `EAGAIN`;
    - **busy-polling** non-blocking `recv` on a pinned core: the low-latency
      choice (or kernel bypass, lesson 6.6).
* Options that matter:
    - `TCP_NODELAY`: disable Nagle. **Always on for order entry**, or small
      writes wait for ACKs;
    - `SO_RCVBUF`/`SO_SNDBUF` sizes (feeds burst, and drops follow);
    - `SO_REUSEADDR`, `SO_BUSY_POLL`, `SO_TIMESTAMPING` (lesson 7.5), and
      `TCP_QUICKACK`;
    - handle `EINTR`, `ECONNRESET`, and `recv == 0` (peer closed).
* Wire format: fixed-width little/big-endian integers, explicit endianness
  conversion (`ntohl` / `be64toh`), no struct padding (lesson 2.8).

C++ -> Python
-------------
* `socket` mirrors the BSD API, and `selectors.DefaultSelector` wraps
  epoll/kqueue. `asyncio` streams give you `readexactly(n)`, which is framing
  done for you. `socket.socketpair()` makes a connected pair for tests.
* `FrameReader` below is the per-connection buffer:
  a `bytearray` plus `struct.unpack_from`, with consumed bytes dropped in one
  `del buf[:n]` per batch (not per frame, to avoid O(n^2) copying).
* `socketpair_partial_reads` sends three frames and reads them through 1-7
  byte `recv`s, proving the reader handles any split.

Say it out loud
---------------
"TCP delivers a byte stream, so I keep a per-connection buffer and extract
length-prefixed frames in a loop, handling partial and coalesced reads. Sends
can be partial too. Order entry uses TCP_NODELAY, non-blocking sockets, and
either epoll or busy-polling on a pinned core."

Checkpoint
----------
Q: Your parser assumes each `recv` returns exactly one message. When does it
   break?
A: Under load or with Nagle/GRO coalescing (several messages in one recv), on
   large messages or small windows (one message split across recvs), and
   always eventually. Frame from a buffer.
"""

from __future__ import annotations

import random
import socket
import struct

HEADER = struct.Struct("<HH")  # length (of the payload), msg type


def encode(msg_type: int, payload: bytes) -> bytes:
    return HEADER.pack(len(payload), msg_type) + payload


class FrameReader:
    def __init__(self, max_len: int = 4096) -> None:
        self.buf = bytearray()
        self.max_len = max_len

    def feed(self, data: bytes) -> list[tuple[int, bytes]]:
        self.buf += data
        frames, off = [], 0
        while len(self.buf) - off >= HEADER.size:
            length, mtype = HEADER.unpack_from(self.buf, off)
            if length > self.max_len:
                raise ValueError("frame too large: protocol error, drop the connection")
            end = off + HEADER.size + length
            if end > len(self.buf):
                break  # partial frame: wait for more bytes
            frames.append((mtype, bytes(self.buf[off + HEADER.size:end])))
            off = end
        del self.buf[:off]  # one compaction per batch
        return frames


def socketpair_partial_reads(seed: int = 0) -> list[tuple[int, bytes]]:
    a, b = socket.socketpair()
    try:
        stream = encode(1, b"NEW AAPL 100@190.10") + encode(2, b"CXL 42") + encode(3, b"")
        a.sendall(stream)
        a.shutdown(socket.SHUT_WR)
        rng = random.Random(seed)
        reader, frames = FrameReader(), []
        while True:
            chunk = b.recv(rng.randint(1, 7))  # arbitrary splits
            if not chunk:  # peer closed
                break
            frames.extend(reader.feed(chunk))
        assert not reader.buf, "trailing partial frame at close"
        return frames
    finally:
        a.close()
        b.close()


def main() -> None:
    print("frames via 1-7 byte recvs:", socketpair_partial_reads())
    r = FrameReader()
    two_and_half = encode(1, b"A") + encode(2, b"BB") + encode(3, b"CCC")[:4]
    print("2.5 frames in one recv ->", r.feed(two_and_half), "| buffered:", len(r.buf), "bytes")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        print("TCP_NODELAY set:", bool(s.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)))


def check() -> None:
    expected = [(1, b"NEW AAPL 100@190.10"), (2, b"CXL 42"), (3, b"")]
    for seed in range(5):
        assert socketpair_partial_reads(seed) == expected
    r = FrameReader()
    data = encode(1, b"A") + encode(2, b"BB") + encode(3, b"CCC")
    assert r.feed(data[:-3]) == [(1, b"A"), (2, b"BB")]
    assert r.feed(data[-3:]) == [(3, b"CCC")] and not r.buf
    try:
        FrameReader(max_len=2).feed(encode(1, b"too long"))
        raise AssertionError
    except ValueError:
        pass


if __name__ == "__main__":
    main()
