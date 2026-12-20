"""Unit tests for common.retry, without any HTTP."""

import asyncio
import functools
import threading
import time

import pytest

from common import RetryState, ShutdownRequested, retry


class Flaky:
  """Callable that raises `errors` in order, then returns 'ok'."""

  def __init__(self, *errors):
    self.errors = list(errors)
    self.calls = 0

  def __call__(self, *args, **kwargs):
    self.calls += 1
    if self.errors:
      raise self.errors.pop(0)
    return "ok"


def make(fn, **kw):
  kw.setdefault("base_delay", 0)
  kw.setdefault("jitter", 0)
  kw.setdefault("on_retry", lambda s: None)
  return retry(**kw)(fn)


def make_async(fn, **kw):
  @functools.wraps(fn)
  async def coro(*a, **k):
    return fn(*a, **k)

  return make(coro, **kw)


# ---- sync --------------------------------------------------------------------


def test_success_first_try_calls_once():
  fn = Flaky()
  assert make(fn)() == "ok"
  assert fn.calls == 1


def test_retries_until_success():
  fn = Flaky(ValueError(), ValueError())
  assert make(fn, attempts=3)() == "ok"
  assert fn.calls == 3


def test_gives_up_and_reraises_last_error():
  fn = Flaky(ValueError("1"), ValueError("2"), ValueError("3"))
  with pytest.raises(ValueError, match="3"):
    make(fn, attempts=3)()
  assert fn.calls == 3


def test_retry_if_false_raises_immediately():
  fn = Flaky(KeyError())
  with pytest.raises(KeyError):
    make(fn, retry_if=lambda e: not isinstance(e, KeyError))()
  assert fn.calls == 1


@pytest.mark.parametrize("exc", [KeyboardInterrupt, SystemExit])
def test_base_exceptions_are_never_retried(exc):
  fn = Flaky(exc())
  with pytest.raises(exc):
    make(fn)()
  assert fn.calls == 1


def test_passes_args_and_preserves_metadata():
  @retry(base_delay=0, jitter=0)
  def add(a, b=0):
    """doc"""
    return a + b

  assert add(1, b=2) == 3
  assert add.__name__ == "add" and add.__doc__ == "doc"


def test_exponential_backoff_delays(monkeypatch):
  slept = []
  monkeypatch.setattr(time, "sleep", slept.append)
  fn = Flaky(ValueError(), ValueError(), ValueError())

  make(fn, attempts=4, base_delay=1.0)()

  assert slept == [1.0, 2.0, 4.0]


def test_jitter_is_added(monkeypatch):
  slept = []
  monkeypatch.setattr(time, "sleep", slept.append)
  monkeypatch.setattr("random.uniform", lambda a, b: b)  # max jitter

  make(Flaky(ValueError()), base_delay=1.0, jitter=0.5)()

  assert slept == [1.5]


def test_settings_are_read_at_call_time():
  settings = {"attempts": 1}
  fn = Flaky(ValueError(), ValueError())
  wrapped = make(fn, attempts=lambda: settings["attempts"])

  with pytest.raises(ValueError):
    wrapped()
  assert fn.calls == 1

  settings["attempts"] = 5  # changed after decoration -> picked up
  assert wrapped() == "ok"


def test_on_retry_receives_state():
  seen: list[RetryState] = []
  fn = Flaky(ValueError("boom"))

  make(fn, on_retry=seen.append, base_delay=0.0)("x", k=1)

  [s] = seen
  assert (s.attempt, s.attempts, s.args, s.kwargs) == (1, 3, ("x",), {"k": 1})
  assert str(s.error) == "boom" and s.func is fn


# ---- stop_event (threaded shutdown) ------------------------------------------


def test_stop_event_already_set_means_no_retry():
  stop = threading.Event()
  stop.set()
  fn = Flaky(ValueError())
  with pytest.raises(ValueError):
    make(fn, stop_event=stop)()
  assert fn.calls == 1


def test_stop_event_interrupts_backoff_wait():
  stop = threading.Event()
  fn = Flaky(ValueError())
  threading.Timer(0.1, stop.set).start()

  start = time.perf_counter()
  with pytest.raises(ShutdownRequested) as e:
    make(fn, stop_event=stop, base_delay=10)()  # would wait 10s

  assert time.perf_counter() - start < 1
  assert isinstance(e.value.__cause__, ValueError)  # original error kept
  assert fn.calls == 1


# ---- async -------------------------------------------------------------------


def test_async_retries_until_success():
  fn = Flaky(ValueError(), ValueError())
  assert asyncio.run(make_async(fn, attempts=3)()) == "ok"
  assert fn.calls == 3


def test_async_gives_up():
  fn = Flaky(ValueError(), ValueError())
  with pytest.raises(ValueError):
    asyncio.run(make_async(fn, attempts=2)())
  assert fn.calls == 2


def test_async_wrapper_is_a_coroutine_function():
  import inspect

  assert inspect.iscoroutinefunction(make_async(Flaky()))


def test_async_cancel_during_backoff_is_not_retried():
  fn = Flaky(ValueError())
  wrapped = make_async(fn, base_delay=10)  # would wait 10s

  async def go():
    task = asyncio.create_task(wrapped())
    await asyncio.sleep(0.1)  # now sleeping in backoff
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
      await task

  start = time.perf_counter()
  asyncio.run(go())
  assert time.perf_counter() - start < 1
  assert fn.calls == 1


# ---- argument validation ------------------------------------------------------


@pytest.mark.parametrize("bad", [0, -1, 1.5, True, None])
def test_invalid_constant_attempts_fail_at_decoration(bad):
  with pytest.raises(ValueError, match="attempts"):
    retry(attempts=bad)


def test_invalid_dynamic_attempts_fail_at_call_not_return_none():
  fn = Flaky()
  wrapped = make(fn, attempts=lambda: 0)
  with pytest.raises(ValueError, match="attempts"):
    wrapped()
  assert fn.calls == 0


def test_invalid_dynamic_attempts_async():
  with pytest.raises(ValueError, match="attempts"):
    asyncio.run(make_async(Flaky(), attempts=lambda: 0)())


def test_negative_jitter_rejected():
  with pytest.raises(ValueError, match="jitter"):
    retry(jitter=-1)
