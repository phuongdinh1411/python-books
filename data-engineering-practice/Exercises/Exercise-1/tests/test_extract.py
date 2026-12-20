"""Unit tests for common.extract_csvs: filtering, atomicity, zip-bomb and
name-collision guards, and stop_event handling."""

import threading
import zipfile

import pytest

from common import ShutdownRequested, UnsafeArchive, extract_csvs
from helpers import files_in, make_zip


def write_zip(tmp_path, members: dict[str, str], name="a.zip", **kw):
  path = tmp_path / name
  path.write_bytes(make_zip(members, **kw))
  return str(path)


def test_extracts_only_csvs_flat_and_removes_zip(tmp_path):
  out = tmp_path / "out"
  out.mkdir()
  zp = write_zip(
    tmp_path,
    {
      "nested/dir/trips.csv": "a,b\n1,2\n",
      "__MACOSX/nested/._trips.csv": "junk",
      "notes.txt": "x",
      "dir/": "",
    },
  )

  written = extract_csvs(zp, str(out))

  assert written == [str(out / "trips.csv")]
  assert files_in(out) == ["trips.csv"]
  assert (out / "trips.csv").read_text() == "a,b\n1,2\n"
  assert not (tmp_path / "a.zip").exists()


def test_multiple_csvs(tmp_path):
  zp = write_zip(tmp_path, {"x.csv": "1", "y.csv": "2"})
  extract_csvs(zp, str(tmp_path))
  assert files_in(tmp_path) == ["x.csv", "y.csv"]


def test_zip_slip_paths_are_flattened(tmp_path):
  out = tmp_path / "out"
  out.mkdir()
  zp = write_zip(tmp_path, {"../../evil.csv": "pwned"})

  extract_csvs(zp, str(out))

  assert files_in(out) == ["evil.csv"]
  assert not (tmp_path.parent / "evil.csv").exists()


def test_duplicate_basenames_are_rejected_before_writing(tmp_path):
  zp = write_zip(tmp_path, {"2019/trips.csv": "a", "2020/trips.csv": "b"})

  with pytest.raises(UnsafeArchive, match="duplicate"):
    extract_csvs(zp, str(tmp_path))

  assert files_in(tmp_path) == []  # nothing written, zip removed


def test_zip_bomb_ratio_is_rejected(tmp_path):
  zp = write_zip(tmp_path, {"bomb.csv": "0" * 5_000_000})  # compresses ~1000x

  with pytest.raises(UnsafeArchive, match="ratio"):
    extract_csvs(zp, str(tmp_path))

  assert files_in(tmp_path) == []


def test_total_size_limit(tmp_path):
  zp = write_zip(tmp_path, {"big.csv": "x" * 2000}, compression=zipfile.ZIP_STORED)

  with pytest.raises(UnsafeArchive, match="exceeds limit"):
    extract_csvs(zp, str(tmp_path), max_bytes=1000)

  assert files_in(tmp_path) == []


def test_lying_header_is_caught_while_streaming(tmp_path, monkeypatch):
  """If the header under-reports size, the streaming budget still stops it."""
  zp = write_zip(tmp_path, {"big.csv": "x" * 5000}, compression=zipfile.ZIP_STORED)
  monkeypatch.setattr("common._check_archive", lambda *a: None)  # pretend the header lied

  with pytest.raises(UnsafeArchive):
    extract_csvs(zp, str(tmp_path), max_bytes=1000, chunk_size=256)

  assert files_in(tmp_path) == []  # no .part left behind


def test_bad_zip_raises_and_removes_file(tmp_path):
  bad = tmp_path / "bad.zip"
  bad.write_bytes(b"<Error>NoSuchKey</Error>")
  with pytest.raises(zipfile.BadZipFile):
    extract_csvs(str(bad), str(tmp_path))
  assert files_in(tmp_path) == []


def test_stop_event_aborts_and_cleans_part(tmp_path):
  zp = write_zip(tmp_path, {"trips.csv": "x" * 10_000}, compression=zipfile.ZIP_STORED)
  stop = threading.Event()
  stop.set()

  with pytest.raises(ShutdownRequested):
    extract_csvs(zp, str(tmp_path), chunk_size=100, stop_event=stop)

  assert files_in(tmp_path) == []
