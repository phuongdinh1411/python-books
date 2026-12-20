"""Code shared by main.py (ThreadPool) and main_async.py (asyncio)."""

import asyncio
import functools
import inspect
import os
import random
import threading
import time
import zipfile
from dataclasses import dataclass
from typing import Any, Callable


class ShutdownRequested(Exception):
  """Raised once SIGINT/SIGTERM has been received (threaded version)."""


class UnsafeArchive(Exception):
  """Zip rejected before/while extracting: duplicate names, zip bomb, ..."""


@dataclass
class RetryState:
  """Passed to `on_retry` so callers can log with their own context."""

  func: Callable
  args: tuple
  kwargs: dict
  attempt: int  # the attempt that just failed (1-based)
  attempts: int  # max attempts
  delay: float  # seconds until the next attempt
  error: Exception


def _value(x):
  """Read settings at call time, so tests can monkeypatch module globals."""
  return x() if callable(x) else x


def _print_retry(s: RetryState) -> None:
  print(
    f"RETRY {s.attempt}/{s.attempts - 1}: {s.func.__name__} in {s.delay:.1f}s "
    f"({type(s.error).__name__}: {s.error})"
  )


def retry(
  *,
  attempts: int | Callable[[], int] = 3,
  base_delay: float | Callable[[], float] = 1.0,
  jitter: float = 0.5,
  retry_if: Callable[[Exception], bool] = lambda e: True,
  stop_event: threading.Event | None = None,
  on_retry: Callable[[RetryState], None] = _print_retry,
):
  """Retry a function with exponential backoff + jitter. Works on `def` and `async def`.

  Delay before attempt n+1 is ``base_delay * 2**(n-1) + uniform(0, jitter)``.

  Only `Exception`s are considered: KeyboardInterrupt, SystemExit and
  asyncio.CancelledError (all BaseException) always propagate immediately,
  so cancellation/shutdown is never retried.

  stop_event (threads): once set, no further attempts are made and the
  backoff wait is interrupted with ShutdownRequested. Async code doesn't need
  it, because task.cancel() already interrupts `await asyncio.sleep`.

  The wrapped function must be safe to call again: each attempt has to
  start from a clean state and clean up after itself on failure.
  """

  def max_attempts_now() -> int:
    n = _value(attempts)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
      # attempts=0 would otherwise skip the loop and silently return None
      raise ValueError(f"retry: attempts must be an int >= 1, got {n!r}")
    return n

  if not callable(attempts):
    max_attempts_now()  # fail at decoration time for constant settings
  if jitter < 0:
    raise ValueError(f"retry: jitter must be >= 0, got {jitter!r}")

  def next_delay(attempt: int) -> float:
    return _value(base_delay) * 2 ** (attempt - 1) + random.uniform(0, jitter)

  def should_retry(attempt: int, max_attempts: int, e: Exception) -> bool:
    if attempt >= max_attempts:
      return False
    if stop_event is not None and stop_event.is_set():
      return False
    return retry_if(e)

  def decorate(func):
    if inspect.iscoroutinefunction(func):

      @functools.wraps(func)
      async def async_wrapper(*args, **kwargs):
        max_attempts = max_attempts_now()
        for attempt in range(1, max_attempts + 1):
          try:
            return await func(*args, **kwargs)
          except Exception as e:
            if not should_retry(attempt, max_attempts, e):
              raise
            delay = next_delay(attempt)
            on_retry(RetryState(func, args, kwargs, attempt, max_attempts, delay, e))
            await asyncio.sleep(delay)  # cancellable; other tasks keep running

      return async_wrapper

    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
      max_attempts = max_attempts_now()
      for attempt in range(1, max_attempts + 1):
        try:
          return func(*args, **kwargs)
        except Exception as e:
          if not should_retry(attempt, max_attempts, e):
            raise
          delay = next_delay(attempt)
          on_retry(RetryState(func, args, kwargs, attempt, max_attempts, delay, e))
          if stop_event is None:
            time.sleep(delay)
          elif stop_event.wait(delay):  # returns True as soon as STOP is set
            raise ShutdownRequested("shutdown requested") from e

    return sync_wrapper

  return decorate


# ---- extraction --------------------------------------------------------------

MAX_UNCOMPRESSED_BYTES = 5 * 1024**3  # per archive; Divvy CSVs are ~100 MB
MAX_COMPRESSION_RATIO = 200  # CSVs compress ~5-10x; bombs are 1000x+


def _csv_members(zf: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
  return [
    i
    for i in zf.infolist()
    if not i.is_dir() and i.filename.endswith(".csv") and not i.filename.startswith("__MACOSX")
  ]


def _check_archive(members: list[zipfile.ZipInfo], max_bytes: int, max_ratio: float) -> None:
  names = [os.path.basename(i.filename) for i in members]
  dupes = sorted({n for n in names if names.count(n) > 1})
  if dupes:
    # we flatten paths (zip-slip safe), so a/x.csv and b/x.csv would collide
    raise UnsafeArchive(f"duplicate CSV names in archive: {dupes}")

  total = sum(i.file_size for i in members)
  if total > max_bytes:
    raise UnsafeArchive(f"uncompressed size {total} exceeds limit {max_bytes}")

  for i in members:
    if i.file_size and (i.compress_size == 0 or i.file_size / i.compress_size > max_ratio):
      raise UnsafeArchive(f"{i.filename}: compression ratio exceeds {max_ratio}")


def extract_csvs(
  zip_path: str,
  dest_dir: str,
  *,
  chunk_size: int = 1 << 20,
  stop_event: threading.Event | None = None,
  max_bytes: int | None = None,
  max_ratio: float | None = None,
) -> list[str]:
  """Extract the CSVs from `zip_path` into `dest_dir` (flat), then delete the zip.

  - each CSV is written to `<name>.part` and renamed when complete
  - archives are checked before writing anything (duplicate names, size, ratio)
    and the byte budget is enforced again while streaming
  - `stop_event` is checked between chunks -> ShutdownRequested
  """
  max_bytes = MAX_UNCOMPRESSED_BYTES if max_bytes is None else max_bytes
  max_ratio = MAX_COMPRESSION_RATIO if max_ratio is None else max_ratio
  written: list[str] = []
  try:
    with zipfile.ZipFile(zip_path) as zf:
      members = _csv_members(zf)
      _check_archive(members, max_bytes, max_ratio)
      budget = max_bytes
      for info in members:
        dest = os.path.join(dest_dir, os.path.basename(info.filename))
        tmp = dest + ".part"
        try:
          with zf.open(info) as src, open(tmp, "wb") as out:
            while chunk := src.read(chunk_size):
              if stop_event is not None and stop_event.is_set():
                raise ShutdownRequested("shutdown requested")
              budget -= len(chunk)
              if budget < 0:  # don't trust the header sizes alone
                raise UnsafeArchive(f"uncompressed size exceeds limit {max_bytes}")
              out.write(chunk)
          os.replace(tmp, dest)
          written.append(dest)
        except BaseException:
          if os.path.exists(tmp):
            os.remove(tmp)
          raise
    return written
  finally:
    os.remove(zip_path)
