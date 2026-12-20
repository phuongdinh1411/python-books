import asyncio
import functools
import inspect
import os
import signal
import sys
import threading
import time
from collections import Counter

import aiohttp
from aiohttp import ClientSession, ClientTimeout
from common import RetryState, extract_csvs, retry

download_uris = [
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2018_Q4.zip",
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q1.zip",
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q2.zip",
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q3.zip",
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q4.zip",
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2020_Q1.zip",
  "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2220_Q1.zip",
]

MAX_ATTEMPTS = 3
BACKOFF_BASE = 1.0  # seconds: 1, 2, 4, ... (+ jitter)
CHUNK_SIZE = 1 << 20  # 1 MB


def _signature(args, kwargs) -> str:
  args_repr = [repr(a) for a in args]
  kwargs_repr = [f"{k}={v!r}" for k, v in kwargs.items()]
  return ", ".join(args_repr + kwargs_repr)


def _report(func, args, kwargs, start) -> None:
  elapsed = time.perf_counter() - start
  print(
    f"Thread {threading.current_thread().name}, {func.__name__}({_signature(args, kwargs)}) elapsed in {elapsed:.4f}s"
  )


def timer(func):
  if inspect.iscoroutinefunction(func):

    @functools.wraps(func)
    async def async_wrapper(*args, **kwargs):
      start = time.perf_counter()
      try:
        return await func(*args, **kwargs)
      finally:
        _report(func, args, kwargs, start)

    return async_wrapper

  @functools.wraps(func)
  def wrapper(*args, **kwargs):
    start = time.perf_counter()
    try:
      return func(*args, **kwargs)
    finally:
      _report(func, args, kwargs, start)

  return wrapper


def is_retryable(exc: BaseException) -> bool:
  """Transient network errors and 429/5xx are worth retrying; 4xx (e.g. 404) are not."""
  if isinstance(exc, aiohttp.ClientResponseError):
    return exc.status == 429 or exc.status >= 500
  return isinstance(
    exc,
    (
      aiohttp.ClientConnectionError,
      aiohttp.ClientPayloadError,  # connection dropped mid-body
      asyncio.TimeoutError,
    ),
  )


def expected_csv(uri: str, base_dir: str) -> str:
  """Assumes each zip contains a CSV with the same stem (true for this dataset)."""
  stem = os.path.splitext(uri.split("/")[-1])[0]
  return os.path.join(base_dir, f"{stem}.csv")


def _log_retry(s: RetryState) -> None:
  uri = s.args[1]  # (session, uri, file_name)
  print(
    f"RETRY {s.attempt}/{s.attempts - 1}: {uri} in {s.delay:.1f}s ({type(s.error).__name__}: {s.error})"
  )


@retry(
  attempts=lambda: MAX_ATTEMPTS,  # lambdas: read at call time (monkeypatch-able)
  base_delay=lambda: BACKOFF_BASE,
  retry_if=is_retryable,
  on_retry=_log_retry,
)  # no stop_event: task.cancel() interrupts the backoff sleep
async def _download_once(session: ClientSession, uri: str, file_name: str) -> None:
  tmp = file_name + ".part"
  try:
    async with session.get(uri) as resp:
      resp.raise_for_status()
      with open(tmp, "wb") as f:
        async for chunk in resp.content.iter_chunked(CHUNK_SIZE):
          f.write(chunk)
    os.replace(tmp, file_name)  # atomic: file_name is either absent or complete
  except BaseException:  # includes CancelledError
    if os.path.exists(tmp):
      os.remove(tmp)
    raise


@timer
async def download(session: ClientSession, uri, base_dir: str):
  file_name = os.path.join(base_dir, uri.split("/")[-1])
  await _download_once(session, uri, file_name)
  return file_name


@timer
def extract(
  file_name: str, base_dir: str, stop_event: threading.Event | None = None
) -> list[str]:
  """Blocking (CPU + disk) — run it in a thread, not on the event loop."""
  return extract_csvs(file_name, base_dir, chunk_size=CHUNK_SIZE, stop_event=stop_event)


@timer
async def process(session, sem, uri, base_dir) -> str:
  if os.path.exists(expected_csv(uri, base_dir)):
    print(f"SKIPPED: {uri}")  # idempotent re-runs: only fetch what's missing
    return "SKIPPED"
  async with sem:
    file_name = await download(session, uri, base_dir)
  # A thread can't be cancelled, so cancelling this await alone would leave
  # the extraction running (and delay exit). Tell the thread to stop too.
  stop = threading.Event()
  try:
    await asyncio.to_thread(extract, file_name, base_dir, stop)
  except asyncio.CancelledError:
    stop.set()
    raise
  print(f"OK: {uri}")
  return "OK"


@timer
async def main() -> int:
  """Returns the process exit code: 0 ok, 1 failures, 128+signum if interrupted."""
  os.makedirs("downloads", exist_ok=True)
  sem = asyncio.Semaphore(5)
  loop = asyncio.get_running_loop()
  received: list[int] = []

  async with ClientSession(timeout=ClientTimeout(total=300, sock_read=60)) as session:
    tasks = [
      asyncio.create_task(process(session, sem, uri, "downloads"), name=uri)
      for uri in download_uris
    ]

    def on_signal(signum: int) -> None:
      if received:  # second Ctrl+C / SIGTERM: stop waiting
        print("forced exit")
        os._exit(128 + signum)
      received.append(signum)
      print(f"received {signal.Signals(signum).name}: cancelling all tasks")
      for t in tasks:
        t.cancel()  # CancelledError is raised at each task's current `await`

    for s in (signal.SIGINT, signal.SIGTERM):
      loop.add_signal_handler(s, on_signal, s)
    try:
      # return_exceptions: one failure doesn't cancel the others, and
      # cancelled tasks come back as CancelledError instead of raising here
      results = await asyncio.gather(*tasks, return_exceptions=True)
    finally:
      for s in (signal.SIGINT, signal.SIGTERM):
        loop.remove_signal_handler(s)
  # leaving `async with` closes the session and its connections cleanly

  counts: Counter[str] = Counter()
  for uri, result in zip(download_uris, results):
    if isinstance(result, asyncio.CancelledError):
      counts["cancelled"] += 1
      print(f"CANCELLED: {uri}")
    elif isinstance(result, BaseException):
      counts["failed"] += 1
      print(f"FAILED: {uri} -> {type(result).__name__}: {result}")
    else:
      counts[result.lower()] += 1  # "ok" | "skipped"

  print(
    f"done: {counts['ok']} ok, {counts['skipped']} skipped, "
    f"{counts['failed']} failed, {counts['cancelled']} cancelled"
  )
  if received:
    return 128 + received[0]
  return 1 if counts["failed"] else 0


if __name__ == "__main__":
  # asyncio.run waits for to_thread() workers before exiting; process() signals
  # them to stop, so an extraction in progress aborts within one chunk.
  sys.exit(asyncio.run(main()))
