"""Unit tests for the asyncio/aiohttp version (main_async.py).

No pytest-asyncio needed: each test drives its coroutine with asyncio.run().
"""

import asyncio
import threading
import time
import zipfile

import aiohttp
import pytest
from aiohttp import ClientSession

import main_async as m
from common import ShutdownRequested
from helpers import files_in, flaky, ok, slow, status, truncated


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
  monkeypatch.setattr(m, "BACKOFF_BASE", 0)
  monkeypatch.setattr("random.uniform", lambda a, b: 0)


def download(url, dest):
  async def go():
    async with ClientSession() as session:
      return await m.download(session, url, str(dest))

  return asyncio.run(go())


def process(url, dest):
  async def go():
    async with ClientSession() as session:
      return await m.process(session, asyncio.Semaphore(1), url, str(dest))

  return asyncio.run(go())


# ---- pure functions ---------------------------------------------------------


def response_error(code: int) -> aiohttp.ClientResponseError:
  return aiohttp.ClientResponseError(request_info=None, history=(), status=code)


@pytest.mark.parametrize(
  "exc, retry",
  [
    (response_error(500), True),
    (response_error(503), True),
    (response_error(429), True),
    (response_error(404), False),
    (aiohttp.ServerDisconnectedError(), True),
    (aiohttp.ClientPayloadError(), True),
    (asyncio.TimeoutError(), True),
    (ValueError(), False),
  ],
)
def test_is_retryable(exc, retry):
  assert m.is_retryable(exc) is retry


def test_extract_keeps_only_csv_and_removes_zip(tmp_path, zip_bytes):
  zip_path = tmp_path / "trips.zip"
  zip_path.write_bytes(zip_bytes)

  m.extract(str(zip_path), str(tmp_path))

  assert files_in(tmp_path) == ["trips.csv"]


def test_extract_bad_zip(tmp_path):
  bad = tmp_path / "bad.zip"
  bad.write_bytes(b"nope")
  with pytest.raises(zipfile.BadZipFile):
    m.extract(str(bad), str(tmp_path))
  assert files_in(tmp_path) == []


# ---- download ---------------------------------------------------------------


def test_download_ok(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))

  assert download(url, tmp_path) == str(tmp_path / "trips.zip")
  assert (tmp_path / "trips.zip").read_bytes() == zip_bytes
  assert files_in(tmp_path) == ["trips.zip"]


def test_download_retries_5xx_then_succeeds(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", flaky(2, zip_bytes))
  download(url, tmp_path)
  assert server.hits["/trips.zip"] == 3


def test_download_404_is_not_retried(server, tmp_path):
  url = server.add("/missing.zip", status(404))
  with pytest.raises(aiohttp.ClientResponseError) as e:
    download(url, tmp_path)
  assert e.value.status == 404
  assert server.hits["/missing.zip"] == 1


def test_download_truncated_body_retried_then_fails_clean(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", truncated(zip_bytes))
  with pytest.raises(aiohttp.ClientPayloadError):
    download(url, tmp_path)
  assert server.hits["/trips.zip"] == m.MAX_ATTEMPTS
  assert files_in(tmp_path) == []


# ---- process (download + extract + skip) ------------------------------------


def test_process_end_to_end(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))
  process(url, tmp_path)
  assert files_in(tmp_path) == ["trips.csv"]


def test_process_skips_when_csv_exists(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))
  (tmp_path / "trips.csv").write_text("already here")
  process(url, tmp_path)
  assert server.hits["/trips.zip"] == 0


# ---- main / exit codes -------------------------------------------------------


def test_main_exit_codes_and_idempotent_rerun(server, tmp_path, monkeypatch, zip_bytes):
  monkeypatch.chdir(tmp_path)
  good = server.add("/trips.zip", ok(zip_bytes))
  bad = server.add("/missing.zip", status(404))

  monkeypatch.setattr(m, "download_uris", [good, bad])
  assert asyncio.run(m.main()) == 1

  monkeypatch.setattr(m, "download_uris", [good])
  assert asyncio.run(m.main()) == 0
  assert server.hits["/trips.zip"] == 1
  assert files_in(tmp_path / "downloads") == ["trips.csv"]


# ---- cancellation ------------------------------------------------------------


def test_cancel_mid_download_removes_part(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", slow(zip_bytes, chunks=50, delay=0.1))  # ~5s

  async def go():
    async with ClientSession() as session:
      task = asyncio.create_task(m.download(session, url, str(tmp_path)))
      await asyncio.sleep(0.3)
      assert files_in(tmp_path) == ["trips.zip.part"]  # really in flight
      task.cancel()
      with pytest.raises(asyncio.CancelledError):
        await task

  start = time.perf_counter()
  asyncio.run(go())
  assert time.perf_counter() - start < 2
  assert server.hits["/trips.zip"] == 1  # cancellation is never retried
  assert files_in(tmp_path) == []


def test_cancel_during_extract_tells_the_thread_to_stop(server, tmp_path, monkeypatch, zip_bytes):
  """task.cancel() can't stop a thread; process() must signal it explicitly."""
  url = server.add("/trips.zip", ok(zip_bytes))
  started, saw_stop = threading.Event(), threading.Event()

  def fake_extract(file_name, base_dir, stop_event=None):
    started.set()
    if stop_event.wait(5):
      saw_stop.set()
      raise ShutdownRequested()

  monkeypatch.setattr(m, "extract", fake_extract)

  async def go():
    async with ClientSession() as session:
      task = asyncio.create_task(m.process(session, asyncio.Semaphore(1), url, str(tmp_path)))
      assert await asyncio.to_thread(started.wait, 5)
      task.cancel()
      with pytest.raises(asyncio.CancelledError):
        await task

  start = time.perf_counter()
  asyncio.run(go())  # also waits for the worker thread to exit
  assert saw_stop.is_set()
  assert time.perf_counter() - start < 2


def test_main_counts_skipped_separately(server, tmp_path, monkeypatch, zip_bytes, capsys):
  monkeypatch.chdir(tmp_path)
  (tmp_path / "downloads").mkdir()
  (tmp_path / "downloads" / "trips.csv").write_text("x")
  monkeypatch.setattr(m, "download_uris", [server.add("/trips.zip", ok(zip_bytes))])

  assert asyncio.run(m.main()) == 0
  assert "done: 0 ok, 1 skipped, 0 failed, 0 cancelled" in capsys.readouterr().out
