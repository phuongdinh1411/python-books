"""Test helpers: a real local HTTP server that both versions talk to.

A real server (rather than mocking `requests` / `aiohttp`) means one fixture
works for both clients and can simulate things mocks can't: dropped
connections mid-body, slow streams, etc.
"""

import io
import threading
import time
import zipfile
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer



def make_zip(members: dict[str, str], compression: int = zipfile.ZIP_DEFLATED) -> bytes:
  buf = io.BytesIO()
  with zipfile.ZipFile(buf, "w", compression) as zf:
    for name, content in members.items():
      zf.writestr(name, content)
  return buf.getvalue()


def sample_zip() -> bytes:
  """A realistic archive: the CSV plus macOS junk that must be skipped."""
  return make_zip(
    {
      # varied rows -> realistic ~3-6x compression (identical rows look like a zip bomb)
      "trips.csv": "id,duration\n" + "".join(f"{i},{i * 7919 % 3600}\n" for i in range(20_000)),
      "__MACOSX/._trips.csv": "junk",
      "readme.txt": "not a csv",
    }
  )


# ---- route behaviours -------------------------------------------------------
# Each route is a function (handler, hit_number) -> None that writes a response.


def ok(body: bytes):
  def route(h, _n):
    h.send_response(200)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body)

  return route


def status(code: int):
  def route(h, _n):
    h.send_response(code)
    h.send_header("Content-Length", "0")
    h.end_headers()

  return route


def flaky(fail_times: int, body: bytes, code: int = 503):
  """Fail `fail_times` times with `code`, then succeed."""
  good, bad = ok(body), status(code)
  return lambda h, n: bad(h, n) if n <= fail_times else good(h, n)


def truncated(body: bytes):
  """Promise the full Content-Length, send half, hang up."""

  def route(h, _n):
    h.send_response(200)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body[: len(body) // 2])
    h.wfile.flush()
    h.close_connection = True

  return route


def slow(body: bytes, chunks: int = 50, delay: float = 0.1):
  """Stream the body in pieces with pauses (≈ chunks*delay seconds total)."""

  def route(h, _n):
    h.send_response(200)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    step = max(1, len(body) // chunks)
    try:
      for i in range(0, len(body), step):
        h.wfile.write(body[i : i + step])
        h.wfile.flush()
        time.sleep(delay)
    except (BrokenPipeError, ConnectionResetError):
      pass  # client gave up (that's what the shutdown tests want)

  return route


def drip(body: bytes, hold: float = 10):
  """Send 1 byte, then go silent for `hold` seconds (a "slowloris" server).

  Each recv() on the client blocks for `hold` < READ_TIMEOUT, so only a
  total deadline (or an external abort) can stop it.
  """

  def route(h, _n):
    h.send_response(200)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    try:
      h.wfile.write(body[:1])
      h.wfile.flush()
      time.sleep(hold)
      h.wfile.write(body[1:])
    except (BrokenPipeError, ConnectionResetError):
      pass

  return route


class LocalServer:
  def __init__(self):
    self.routes = {}
    self.hits: Counter[str] = Counter()
    server = self

    class Handler(BaseHTTPRequestHandler):
      def log_message(self, *args):
        pass

      def do_GET(self):
        server.hits[self.path] += 1
        route = server.routes.get(self.path, status(404))
        route(self, server.hits[self.path])

    self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.httpd.daemon_threads = True
    self.port = self.httpd.server_address[1]
    self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

  def add(self, path: str, route) -> str:
    """Register a route and return its full URL."""
    self.routes[path] = route
    return f"http://127.0.0.1:{self.port}{path}"


def files_in(path) -> list[str]:
  return sorted(p.name for p in path.iterdir())
