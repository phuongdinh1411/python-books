"""Time, Timestamps, and Clocks.

Source: https://algo.monster/courses/quant/quant_time_timestamps_clocks
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Which clock do you use to timestamp a market-data packet, which to measure
latency, and how do you compare timestamps taken on two different machines?
What breaks at a DST change?"

Model
-----
* **Clocks are different instruments**:
    - **wall clock / realtime** (`CLOCK_REALTIME`, `system_clock`): UTC
      "time of day". It can **jump** (NTP step, admin change) and **slew**.
      Use it for event timestamps that need a calendar meaning
      (regulatory, logs, joins with exchange times);
    - **monotonic** (`CLOCK_MONOTONIC`, `steady_clock`): never goes
      backwards, arbitrary epoch. Use it for **intervals**, timeouts and
      latency;
    - **TSC** (`rdtsc`): a CPU cycle counter, ~10-20 ns to read (vs ~20 ns
      for vDSO `clock_gettime`). It needs an invariant TSC and per-host
      calibration to ns. It's what HFT uses for internal latency stamps;
    - **NIC hardware clocks** (PHC): packet timestamps at the wire,
      disciplined by **PTP**.
* **Synchronization**: NTP gives ~ms over the internet and ~10s of µs on a
  LAN. **PTP (IEEE 1588)** with hardware timestamping gives sub-µs (tens of
  ns with good switches), typically from a GPS-disciplined grandmaster.
  Regulation: **MiFID II RTS 25** requires HFT clocks within **100 µs of UTC**
  at 1 µs granularity, and US CAT requires 50 ms for most and finer for some.
  Cross-machine latency = t_recv(B) − t_send(A) is only as good as the clock
  offset between A and B. Report the sync error bound with the number.
* **Representation**: int64 **nanoseconds since the UNIX epoch, UTC**
  (overflows in 2262), or exchange-native formats (ITCH: ns since midnight,
  so it needs the session date and wraps daily). Never floats (lesson 10.1).
  Never local time inside the system: convert at the display edge.
* **Calendars**: DST transitions create **nonexistent** local times (spring
  forward) and **ambiguous** ones (fall back, the 01:30 that occurs twice).
  Exchange sessions are defined in local time (NYSE 09:30 America/New_York),
  so compute session boundaries per date with a tz database, not a fixed UTC
  offset. **Leap seconds**: UTC inserts them (none since 2016, abolition
  planned by 2035), POSIX time pretends they don't exist, and Google-style
  smearing spreads them. Know which one your feeds use.
* `p05_timestamp_normalizer.py` (this module) is the graded drill on
  normalizing mixed exchange formats.

C++ -> Python
-------------
* `time.time_ns()` (realtime), `time.monotonic_ns()`, `time.perf_counter_ns()`
  (highest-resolution monotonic, for benchmarks). `datetime` with
  `zoneinfo.ZoneInfo("America/New_York")` handles DST using the `fold` attribute
  for ambiguous times. pandas stores `datetime64[ns]` as int64 ns, and
  `tz_localize(..., ambiguous=..., nonexistent=...)` forces you to choose.
* `session_open_utc` computes the NYSE open in UTC across a DST change, and
  `itch_to_epoch_ns` converts ns-since-midnight (local) to epoch ns.

Say it out loud
---------------
"Monotonic or TSC for intervals, realtime UTC for event stamps, NIC hardware
timestamps for wire time, all disciplined by PTP to sub-µs, and I quote the
sync error with any cross-host latency. Storage is int64 ns UTC. Sessions are
computed per date in the exchange's time zone, because DST makes fixed offsets
wrong twice a year."

Checkpoint
----------
Q: You measure latency as `time.time()` at receive minus `time.time()` at
   send, on the same host, and get −3 ms once. How?
A: The wall clock stepped backwards (an NTP correction) between the two reads.
   Intervals must use a monotonic clock.
"""

from __future__ import annotations

import time
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo

    NY = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover - missing tz database
    NY = None


def session_open_utc(d: date, local_open=(9, 30)) -> datetime:
    local = datetime(d.year, d.month, d.day, *local_open, tzinfo=NY)
    return local.astimezone(timezone.utc)


def itch_to_epoch_ns(session_date: date, ns_since_midnight: int) -> int:
    """ITCH-style timestamps are ns since local midnight of the session date."""
    midnight = datetime(session_date.year, session_date.month, session_date.day, tzinfo=NY)
    epoch_ns = int(midnight.astimezone(timezone.utc).timestamp()) * 1_000_000_000
    return epoch_ns + ns_since_midnight


def ambiguous_fall_back() -> tuple[str, str]:
    first = datetime(2025, 11, 2, 1, 30, tzinfo=NY, fold=0)
    second = datetime(2025, 11, 2, 1, 30, tzinfo=NY, fold=1)
    return first.astimezone(timezone.utc).isoformat(), second.astimezone(timezone.utc).isoformat()


def nonexistent_spring_forward() -> str:
    t = datetime(2025, 3, 9, 2, 30, tzinfo=NY)  # doesn't exist on the wall clock
    return t.astimezone(timezone.utc).astimezone(NY).isoformat()  # normalizes to 03:30 EDT


def latency_with_sync_error(t_send_ns: int, t_recv_ns: int, sync_error_ns: int) -> tuple[int, int, int]:
    d = t_recv_ns - t_send_ns
    return d, d - sync_error_ns, d + sync_error_ns


def main() -> None:
    print("time_ns / monotonic_ns / perf_counter_ns:", time.time_ns(), time.monotonic_ns(), time.perf_counter_ns())
    if NY is None:
        print("no tz database available")
        return
    for d in (date(2025, 3, 7), date(2025, 3, 10)):
        print(f"NYSE open {d}: {session_open_utc(d).isoformat()}")
    print("ITCH 09:30:00.000000123 on 2025-07-01 ->", itch_to_epoch_ns(date(2025, 7, 1), (9 * 3600 + 30 * 60) * 10**9 + 123))
    print("01:30 on fall-back day, fold 0 vs 1:", ambiguous_fall_back())
    print("02:30 on spring-forward day normalizes to:", nonexistent_spring_forward())
    print("cross-host latency 4,200 ns ± PTP error 150 ns ->", latency_with_sync_error(1_000, 5_200, 150))
    print("int64 ns overflows at:", datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=(2**63 - 1) // 1000))


def check() -> None:
    a, b = time.monotonic_ns(), time.monotonic_ns()
    assert b >= a
    if NY is None:
        return
    assert session_open_utc(date(2025, 3, 7)).hour == 14  # EST: UTC-5
    assert session_open_utc(date(2025, 3, 10)).hour == 13  # EDT: UTC-4
    ns = itch_to_epoch_ns(date(2025, 7, 1), (9 * 3600 + 30 * 60) * 10**9)
    secs, sub = divmod(ns, 10**9)  # stay in integers: ns in a float loses precision (lesson 10.1)
    assert sub == 0 and datetime.fromtimestamp(secs, tz=timezone.utc) == datetime(2025, 7, 1, 13, 30, tzinfo=timezone.utc)
    first, second = ambiguous_fall_back()
    assert first.startswith("2025-11-02T05:30") and second.startswith("2025-11-02T06:30")
    assert nonexistent_spring_forward().startswith("2025-03-09T03:30")
    assert latency_with_sync_error(0, 4200, 150) == (4200, 4050, 4350)


if __name__ == "__main__":
    main()
