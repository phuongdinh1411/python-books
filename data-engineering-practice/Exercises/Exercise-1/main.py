import functools
import os
import signal
import socket
import sys
import threading
import time
from collections import Counter
from concurrent.futures import CancelledError, ThreadPoolExecutor, as_completed

import requests

from common import RetryState, ShutdownRequested, extract_csvs, retry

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
CONNECT_TIMEOUT, READ_TIMEOUT = 10, 30  # per socket operation
TOTAL_TIMEOUT = 300.0  # per download attempt, enforced by a watchdog thread

# Set by the signal handler; workers check it between chunks / before retries.
STOP = threading.Event()


def timer(func):
  @functools.wraps(func)
  def wrapper(*args, **kwargs):
    args_repr = [repr(a) for a in args]
    kwargs_repr = [f"{k!r}={v!r}" for k, v in kwargs.items()]
    signature = ", ".join(args_repr + kwargs_repr)

    start = time.perf_counter()
    try:
      return func(*args, **kwargs)
    finally:
      end = time.perf_counter()
      elapsed = end - start
      print(
        f"Thread {threading.current_thread().name}, {func.__name__}, {signature} elapsed in {elapsed:.4f}s"
      )

  return wrapper


class DownloadTimeout(Exception):
  """A single download attempt exceeded TOTAL_TIMEOUT."""


def is_retryable(exc: Exception) -> bool:
  """Transient network errors and 429/5xx are worth retrying; 4xx (e.g. 404) are not."""
  if isinstance(exc, requests.HTTPError):
    status = exc.response.status_code if exc.response is not None else 0
    return status == 429 or status >= 500
  return isinstance(
    exc,
    (
      requests.ConnectionError,
      requests.Timeout,
      requests.exceptions.ChunkedEncodingError,  # dropped / truncated body (urllib3 2 checks Content-Length)
      DownloadTimeout,
    ),
  )


def expected_csv(uri: str, base_dir: str) -> str:
  """Assumes each zip contains a CSV with the same stem (true for this dataset)."""
  stem = os.path.splitext(uri.split("/")[-1])[0]
  return os.path.join(base_dir, f"{stem}.csv")


def _log_retry(s: RetryState) -> None:
  job = s.args[0]  # `self` of Job._download_once
  print(f"RETRY {s.attempt}/{s.attempts - 1}: {job.uri} in {s.delay:.1f}s ({s.error})")


def _abort_connection(r: requests.Response) -> None:
  """Unblock a recv() that another thread is stuck in.

  close() alone doesn't reliably wake a blocked reader; shutdown() does.
  We shutdown() a dup of the response's fd: shutdown acts on the connection,
  not the descriptor, and closing our dup leaves requests' own fd intact.
  (`r.raw.connection.sock` is None when the server sent `Connection: close`,
  because http.client hands the socket over to the response.)
  The fd can't be recycled meanwhile: the watchdog always finishes before
  the response is closed.
  """
  try:
    fd = os.dup(r.raw.fileno())
  except (AttributeError, OSError, ValueError):
    return  # already closed / finished
  s = socket.socket(fileno=fd)
  try:
    s.shutdown(socket.SHUT_RDWR)
  except OSError:
    pass
  finally:
    s.close()


def _watchdog(r: requests.Response, done: threading.Event, deadline: float, reason: list) -> None:
  """Abort the response on STOP or after `deadline`, even mid-recv().

  The read timeout only bounds each recv(); a server that sends one byte every
  29s would otherwise keep a worker (and shutdown) blocked forever.
  """
  while not done.wait(0.2):
    if STOP.is_set():
      reason.append("stop")
    elif time.monotonic() > deadline:
      reason.append("timeout")
    else:
      continue
    _abort_connection(r)
    return


def _abort_error(reason: str) -> Exception:
  if reason == "stop":
    return ShutdownRequested("shutdown requested")
  return DownloadTimeout(f"download exceeded {TOTAL_TIMEOUT}s")


class Job:
  def __init__(self, uri, base_dir):
    self.uri = uri
    self.base_dir = base_dir

  @retry(
    attempts=lambda: MAX_ATTEMPTS,  # lambdas: read at call time (monkeypatch-able)
    base_delay=lambda: BACKOFF_BASE,
    retry_if=is_retryable,
    stop_event=STOP,
    on_retry=_log_retry,
  )
  def _download_once(self, file_name: str) -> None:
    tmp = file_name + ".part"
    deadline = time.monotonic() + TOTAL_TIMEOUT
    try:
      with requests.get(self.uri, stream=True, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)) as r:
        r.raise_for_status()
        done, reason = threading.Event(), []
        dog = threading.Thread(target=_watchdog, args=(r, done, deadline, reason), daemon=True)
        dog.start()
        try:
          with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=CHUNK_SIZE):
              if STOP.is_set():
                raise ShutdownRequested("shutdown requested")
              f.write(chunk)
        except Exception as e:
          if reason:  # the watchdog killed the socket: report why
            raise _abort_error(reason[0]) from e
          raise
        finally:
          done.set()
          dog.join()
        if reason:  # aborted, even if the stream happened to end "cleanly"
          raise _abort_error(reason[0])
      os.replace(tmp, file_name)  # atomic: file_name is either absent or complete
    except BaseException:
      if os.path.exists(tmp):
        os.remove(tmp)
      raise

  @timer
  def download(self):
    file_name = os.path.join(self.base_dir, self.uri.split("/")[-1])
    self._download_once(file_name)
    return file_name

  @timer
  def extract(self, file_name):
    return extract_csvs(file_name, self.base_dir, chunk_size=CHUNK_SIZE, stop_event=STOP)

  def __repr__(self) -> str:
    return f"uri: {self.uri}"

  def __call__(self) -> str:
    if STOP.is_set():
      raise ShutdownRequested("shutdown requested")
    if os.path.exists(expected_csv(self.uri, self.base_dir)):
      return "SKIPPED"  # idempotent re-runs: only fetch what's missing
    file_name = self.download()
    self.extract(file_name)
    return "OK"


@timer
def main() -> int:
  """Returns the process exit code: 0 ok, 1 failures, 128+signum if interrupted."""
  os.makedirs("downloads", exist_ok=True)
  STOP.clear()
  received: list[int] = []
  counts: Counter[str] = Counter()

  with ThreadPoolExecutor(5) as pool:

    def on_signal(signum, _frame):
      # os.write, not print: the handler runs between bytecodes of the main
      # thread, which may be inside print() -> "RuntimeError: reentrant call".
      if received:  # second Ctrl+C / SIGTERM: stop waiting
        os.write(2, b"forced exit\n")
        os._exit(128 + signum)
      received.append(signum)
      STOP.set()
      name = signal.Signals(signum).name
      os.write(2, f"received {name}: aborting in-flight downloads, skipping queued jobs\n".encode())
      # Only set a flag here. Don't call pool.shutdown(cancel_futures=True):
      # futures cancelled that way never notify as_completed(), which then
      # waits forever, and taking the pool's locks inside a signal handler
      # can deadlock. Queued jobs check STOP first and exit without a request.

    previous = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
      futures = {pool.submit(Job(uri, "downloads")): uri for uri in download_uris}
      for fut in as_completed(futures):
        uri = futures[fut]
        try:
          status = fut.result()  # "OK" | "SKIPPED"
          counts[status.lower()] += 1
          print(f"{status}: {uri}")
        except (CancelledError, ShutdownRequested):
          counts["cancelled"] += 1
          print(f"CANCELLED: {uri}")
        except Exception as e:
          counts["failed"] += 1
          print(f"FAILED: {uri} -> {type(e).__name__}: {e}")
    finally:
      for s, h in previous.items():
        signal.signal(s, h)

  print(
    f"done: {counts['ok']} ok, {counts['skipped']} skipped, "
    f"{counts['failed']} failed, {counts['cancelled']} cancelled"
  )
  if received:
    return 128 + received[0]
  return 1 if counts["failed"] else 0


if __name__ == "__main__":
  sys.exit(main())
