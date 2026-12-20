"""End-to-end graceful-shutdown tests: run each script in a subprocess,
send it a real SIGINT / SIGTERM mid-download, and check what it leaves behind.
"""

import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from helpers import slow

ROOT = Path(__file__).resolve().parent.parent

DRIVER = textwrap.dedent(
  """
  import asyncio, os, sys
  sys.path.insert(0, {root!r})
  os.chdir({cwd!r})
  import {module} as m
  m.CHUNK_SIZE = 64          # check for shutdown often
  m.download_uris[:] = {uris!r}
  r = m.main()
  sys.exit(asyncio.run(r) if asyncio.iscoroutine(r) else r)
  """
)


def wait_for(predicate, timeout=10.0):
  deadline = time.monotonic() + timeout
  while time.monotonic() < deadline:
    if predicate():
      return True
    time.sleep(0.05)
  return False


@pytest.mark.parametrize("module", ["main", "main_async"])
@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM], ids=["SIGINT", "SIGTERM"])
def test_signal_shuts_down_cleanly(module, sig, server, tmp_path, zip_bytes):
  # 7 slow files > 5 workers: some are in flight, some still queued
  uris = [server.add(f"/f{i}.zip", slow(zip_bytes, chunks=100, delay=0.1)) for i in range(7)]
  code = DRIVER.format(root=str(ROOT), cwd=str(tmp_path), module=module, uris=uris)
  proc = subprocess.Popen(
    [sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
  )
  downloads = tmp_path / "downloads"

  try:
    assert wait_for(lambda: downloads.exists() and any(downloads.glob("*.part"))), "never started"
    proc.send_signal(sig)
    out, _ = proc.communicate(timeout=10)
  finally:
    proc.kill()

  assert proc.returncode == 128 + sig, out  # 130 / 143, like a well-behaved CLI
  assert sorted(p.name for p in downloads.iterdir()) == [], out  # no .part / .zip left
  assert out.count("CANCELLED:") == 7, out
  assert "done: 0 ok, 0 skipped, 0 failed, 7 cancelled" in out, out
  assert server.hits.total() <= 5  # queued jobs were never started
