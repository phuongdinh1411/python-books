import pytest

from helpers import LocalServer, sample_zip


@pytest.fixture
def zip_bytes() -> bytes:
  return sample_zip()


@pytest.fixture
def server():
  """A fresh local HTTP server per test; register routes with server.add()."""
  s = LocalServer()
  s.thread.start()
  yield s
  s.httpd.shutdown()
  s.httpd.server_close()
