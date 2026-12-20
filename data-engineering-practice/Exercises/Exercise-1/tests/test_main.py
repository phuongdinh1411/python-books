"""Unit tests for the ThreadPool version (main.py)."""

import threading
import time
import zipfile

import pytest
import requests

import main
from helpers import drip, files_in, flaky, ok, slow, status, truncated


@pytest.fixture(autouse=True)
def fast_and_clean(monkeypatch):
  """No real backoff sleeps, and a clean STOP flag for every test."""
  monkeypatch.setattr(main, "BACKOFF_BASE", 0)
  monkeypatch.setattr("random.uniform", lambda a, b: 0)
  main.STOP.clear()
  yield
  main.STOP.clear()


def http_error(code: int) -> requests.HTTPError:
  resp = requests.Response()
  resp.status_code = code
  return requests.HTTPError(response=resp)


# ---- pure functions ---------------------------------------------------------


def test_expected_csv():
  uri = "https://host/path/Divvy_Trips_2019_Q1.zip"
  assert main.expected_csv(uri, "downloads") == "downloads/Divvy_Trips_2019_Q1.csv"


@pytest.mark.parametrize(
  "exc, retry",
  [
    (http_error(500), True),
    (http_error(503), True),
    (http_error(429), True),
    (http_error(404), False),
    (http_error(403), False),
    (requests.ConnectionError(), True),
    (requests.Timeout(), True),
    (requests.exceptions.ChunkedEncodingError(), True),
    (main.DownloadTimeout(), True),
    (main.ShutdownRequested(), False),
    (ValueError(), False),
  ],
)
def test_is_retryable(exc, retry):
  assert main.is_retryable(exc) is retry


# ---- extract ----------------------------------------------------------------


def test_extract_keeps_only_csv_and_removes_zip(tmp_path, zip_bytes):
  zip_path = tmp_path / "trips.zip"
  zip_path.write_bytes(zip_bytes)

  main.Job("unused", str(tmp_path)).extract(str(zip_path))

  assert files_in(tmp_path) == ["trips.csv"]  # no __MACOSX, no .txt, no zip, no .part
  assert (tmp_path / "trips.csv").read_text().startswith("id,duration\n")


def test_extract_bad_zip_raises_and_still_removes_file(tmp_path):
  bad = tmp_path / "bad.zip"
  bad.write_bytes(b"<Error>NoSuchKey</Error>")

  with pytest.raises(zipfile.BadZipFile):
    main.Job("unused", str(tmp_path)).extract(str(bad))

  assert files_in(tmp_path) == []


# ---- download ---------------------------------------------------------------


def test_download_ok(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))

  path = main.Job(url, str(tmp_path)).download()

  assert path == str(tmp_path / "trips.zip")
  assert (tmp_path / "trips.zip").read_bytes() == zip_bytes
  assert files_in(tmp_path) == ["trips.zip"]  # .part was renamed away


def test_download_retries_5xx_then_succeeds(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", flaky(2, zip_bytes))

  main.Job(url, str(tmp_path)).download()

  assert server.hits["/trips.zip"] == 3


def test_download_gives_up_after_max_attempts(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", flaky(99, zip_bytes))

  with pytest.raises(requests.HTTPError):
    main.Job(url, str(tmp_path)).download()

  assert server.hits["/trips.zip"] == main.MAX_ATTEMPTS
  assert files_in(tmp_path) == []


def test_download_404_is_not_retried(server, tmp_path):
  url = server.add("/missing.zip", status(404))

  with pytest.raises(requests.HTTPError):
    main.Job(url, str(tmp_path)).download()

  assert server.hits["/missing.zip"] == 1


def test_download_truncated_body_is_detected_retried_and_cleaned(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", truncated(zip_bytes))

  # urllib3 2.x enforces Content-Length -> requests raises ChunkedEncodingError
  with pytest.raises(requests.exceptions.ChunkedEncodingError):
    main.Job(url, str(tmp_path)).download()

  assert server.hits["/trips.zip"] == main.MAX_ATTEMPTS
  assert files_in(tmp_path) == []  # no half-written zip, no .part


# ---- Job (download + extract + skip) ----------------------------------------


def test_job_end_to_end(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))

  assert main.Job(url, str(tmp_path))() == "OK"
  assert files_in(tmp_path) == ["trips.csv"]


def test_job_skips_when_csv_exists(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))
  (tmp_path / "trips.csv").write_text("already here")

  assert main.Job(url, str(tmp_path))() == "SKIPPED"
  assert server.hits["/trips.zip"] == 0


# ---- main / exit codes -------------------------------------------------------


def test_main_exit_codes_and_idempotent_rerun(server, tmp_path, monkeypatch, zip_bytes):
  monkeypatch.chdir(tmp_path)
  good = server.add("/trips.zip", ok(zip_bytes))
  bad = server.add("/missing.zip", status(404))

  monkeypatch.setattr(main, "download_uris", [good, bad])
  assert main.main() == 1  # one failure -> non-zero

  monkeypatch.setattr(main, "download_uris", [good])
  assert main.main() == 0
  assert server.hits["/trips.zip"] == 1  # second run skipped it
  assert files_in(tmp_path / "downloads") == ["trips.csv"]


# ---- shutdown (STOP flag) ----------------------------------------------------


def test_stop_before_start_does_nothing(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", ok(zip_bytes))
  main.STOP.set()

  with pytest.raises(main.ShutdownRequested):
    main.Job(url, str(tmp_path))()

  assert server.hits["/trips.zip"] == 0


def test_stop_aborts_in_flight_download_and_removes_part(server, tmp_path, monkeypatch, zip_bytes):
  monkeypatch.setattr(main, "CHUNK_SIZE", 64)  # so STOP is checked often
  url = server.add("/trips.zip", slow(zip_bytes, chunks=50, delay=0.1))  # ~5s
  threading.Timer(0.3, main.STOP.set).start()

  start = time.perf_counter()
  with pytest.raises(main.ShutdownRequested):
    main.Job(url, str(tmp_path)).download()

  assert time.perf_counter() - start < 2  # aborted, didn't wait for the body
  assert server.hits["/trips.zip"] == 1  # shutdown is never retried
  assert files_in(tmp_path) == []


# ---- watchdog: total timeout + STOP while blocked inside recv() ---------------


def test_total_timeout_aborts_slow_drip_server(server, tmp_path, monkeypatch, zip_bytes):
  # 1 byte then silence: each recv() stays under READ_TIMEOUT (30s) forever
  url = server.add("/trips.zip", drip(zip_bytes, hold=10))
  monkeypatch.setattr(main, "TOTAL_TIMEOUT", 0.5)
  monkeypatch.setattr(main, "MAX_ATTEMPTS", 1)

  start = time.perf_counter()
  with pytest.raises(main.DownloadTimeout):
    main.Job(url, str(tmp_path)).download()

  assert time.perf_counter() - start < 2
  assert files_in(tmp_path) == []


def test_download_timeout_is_retried(server, tmp_path, monkeypatch, zip_bytes):
  url = server.add("/trips.zip", drip(zip_bytes, hold=10))
  monkeypatch.setattr(main, "TOTAL_TIMEOUT", 0.3)

  with pytest.raises(main.DownloadTimeout):
    main.Job(url, str(tmp_path)).download()

  assert server.hits["/trips.zip"] == main.MAX_ATTEMPTS


def test_stop_unblocks_worker_stuck_in_recv(server, tmp_path, zip_bytes):
  url = server.add("/trips.zip", drip(zip_bytes, hold=10))
  threading.Timer(0.3, main.STOP.set).start()

  start = time.perf_counter()
  with pytest.raises(main.ShutdownRequested):
    main.Job(url, str(tmp_path)).download()

  assert time.perf_counter() - start < 2  # not READ_TIMEOUT (30s), not `hold`
  assert server.hits["/trips.zip"] == 1
  assert files_in(tmp_path) == []


def test_main_counts_skipped_separately(server, tmp_path, monkeypatch, zip_bytes, capsys):
  monkeypatch.chdir(tmp_path)
  (tmp_path / "downloads").mkdir()
  (tmp_path / "downloads" / "trips.csv").write_text("x")
  monkeypatch.setattr(main, "download_uris", [server.add("/trips.zip", ok(zip_bytes))])

  assert main.main() == 0
  assert "done: 0 ok, 1 skipped, 0 failed, 0 cancelled" in capsys.readouterr().out
