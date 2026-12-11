"""Checks the deterministic claims in each lesson port, and smoke-runs every main().

uv run pytest worldquant-prep/algomonster-quant-course -q
"""

from __future__ import annotations

import contextlib
import ctypes
import importlib.util
import io
import platform
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent
LESSONS = sorted(ROOT.glob("m*/l*.py"))


def load(rel: str):
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(f"{path.parent.name}_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses need the module registered
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_main_runs(path: Path) -> None:
    mod = load(str(path.relative_to(ROOT)))
    with contextlib.redirect_stdout(io.StringIO()):
        mod.main()
        if hasattr(mod, "check"):  # reconstructed lessons assert their own claims
            mod.check()


def test_cost_model_audit_flags_each_question() -> None:
    m = load("m01_read_hot_code/l01_cost_model.py")
    qs = {f.question for f in m.audit_hot_loop(m.EXAMPLE)}
    assert {2, 4, 5, 7} <= qs
    src = "for x in xs:\n    y = xs[1:3]\n"
    assert [(f.line, f.question) for f in m.audit_hot_loop(src)] == [(2, 3)]
    assert m.audit_hot_loop("y = [1, 2]\nprint(y)\n") == []  # outside any loop


def test_linked_and_vector_scans_agree() -> None:
    m = load("m01_read_hot_code/l02_vector_vs_linked_list.py")
    from array import array

    ups = m.make_updates(1000)
    head = m.build_linked(ups)
    assert m.scan_pointer_vector(ups) == m.scan_linked(head) == sum(array("q", (u.price for u in ups)))
    assert m.build_linked([]) is None
    assert len(m.address_gaps(ups)) == 999


def test_cache_traversal_widget_numbers() -> None:
    m = load("m01_read_hot_code/l03_cache_lines_and_locality.py")
    assert m.trace_2d(4, 16, order="row_major") == (4, 60)
    assert m.trace_2d(4, 16, order="column_major") == (64, 0)
    assert m.trace_2d(4, 16, cache_slots=4, order="column_major") == (4, 60)
    assert m.same_line(0x1000, 0x1008) and not m.same_line(0x103F, 0x1040)
    assert m.lines_spanned(60, 8) == 2
    assert m.updates_straddling(1000) == 0
    assert m.updates_straddling(1000, base=16) == 500


def test_vector_growth_model() -> None:
    m = load("m01_read_hot_code/l04_allocation_hot_path.py")
    v = m.simulate(5)
    assert (v.allocations, v.frees, v.element_moves, v.capacity) == (4, 3, 7, 8)
    m15 = m.simulate(5, growth=1.5)  # MSVC factor: 1, 2, 3, 4, 6
    assert (m15.size <= m15.capacity, m15.growth_at, m15.capacity) == (True, [0, 1, 2, 3, 4], 6)
    r = m.simulate(5, reserve=5)
    assert (r.allocations, r.element_moves) == (1, 0)
    r.clear()
    assert r.size == 0 and r.capacity == 5
    grew = m.cpython_list_growth(1000)
    assert grew[0] == 1 and len(grew) < 60  # over-allocates, far fewer than 1000 reallocs
    lst = list(range(100))
    lst.clear()
    assert sys.getsizeof(lst) == sys.getsizeof([])  # list.clear frees the buffer
    tape = m.PreallocatedTape(2)
    tape.push(1, 1)
    tape.push(2, 2)
    with pytest.raises(OverflowError):
        tape.push(3, 3)
    tape.clear()
    assert tape.size == 0 and len(tape.prices) == 2


@pytest.mark.skipif(platform.machine().lower() not in {"x86_64", "amd64", "arm64", "aarch64"},
                    reason="layout numbers are for 64-bit ABIs")
def test_layout_and_copy_semantics() -> None:
    m = load("m01_read_hot_code/l05_copy_move_and_object_layout.py")
    assert ctypes.sizeof(m.MarketUpdate) == 32 and m.MarketUpdate.qty.offset == 24
    assert ctypes.sizeof(m.MarketUpdatePlusOne) == 32
    assert ctypes.sizeof(m.MarketUpdatePlusTwo) == 40
    assert m.layout(m.MarketUpdate)[-1] == ("<pad>", 28, 4)
    assert struct.calcsize(m.STRUCT_FMT_NO_TAIL) == 28
    assert struct.calcsize(m.STRUCT_FMT_WITH_TAIL) == 32

    a = m.make_order(3)
    b = m.copy_order(a)
    assert b == a and b.fills is not a.fills and b.fills[0] is not a.fills[0]
    buf = a.fills
    c = m.move_order(a)
    assert c.fills is buf and a.fills == []
    u = {"price": 1}
    m.on_update_mutates(u)
    assert u["price"] == 0


def test_branch_predictor_and_branchless() -> None:
    m = load("m01_read_hot_code/l06_branches_indirect_calls_inlining.py")
    assert m.mispredictions([True] * 100) <= 1
    assert m.mispredictions([False] * 50 + [True] * 50) <= 3
    assert m.mispredictions([True, False] * 50) >= 50
    sides, qtys = [0, 1, 0, 1, 1], [5, 7, 11, 13, 17]
    assert m.total_buy_branch(sides, qtys) == m.total_buy_branchless(sides, qtys) == 16
    p = list(range(10))
    assert m.collect_attr_lookup(p) == m.collect_hoisted(p) == m.collect_in_c(p)


def test_three_dispatch_styles_agree() -> None:
    m = load("m01_read_hot_code/l07_virtual_functions_vtables.py")
    prices = [19_000 + (i * 37) % 100 for i in range(500)]
    expected = m.run_virtual(m.fresh(), prices)
    assert m.run_tagged(m.fresh(), prices) == expected
    assert m.run_batched(m.fresh(), prices) == expected
    assert [m.describe(s) for s in m.fresh()[:2]] == ["momentum", "mean reversion"]
    assert not hasattr(m.SlottedPoint(), "__dict__")


def test_lifetime_rules() -> None:
    m = load("m02_write_safe_cpp/l01_object_lifetime.py")
    assert m.scoped_lifo_order()[3:] == ["release guard", "release view", "release buffer"]
    if sys.implementation.name == "cpython":
        order = m.local_teardown_order()[2:]
        # unspecified: declaration order through 3.13, reverse on 3.14
        expected = ["destruct 2", "destruct 1"] if sys.version_info >= (3, 14) else ["destruct 1", "destruct 2"]
        assert order == expected
        assert m.temporary_lifetime()[:3] == ["construct 10", "destruct 10", "after temp statement"]
    assert m.view_pins_buffer().startswith("BufferError")
    assert m.returned_view_is_safe() == b"AAPL.NASDAQ"
    assert m.weakref_after_death() == (True, True)
    assert m.cycle_delays_destruction() == (True, True)
    assert m.stale_index() == "o103"


def test_container_choice() -> None:
    m = load("m03_data_structures/l01_stl_container_choice.py")
    assert m.pick_container(access="key", dense_int_keys=True) == "std::vector (index by key)"
    assert m.pick_container(access="key") == "std::unordered_map"
    assert m.pick_container(access="key", sorted_walk=True) == "std::map"
    assert m.pick_container(access="key", build_once=True) == "sorted std::vector + binary search"
    assert m.pick_container(access="scan") == "std::vector"
    assert m.pick_container(access="scan", both_ends=True) == "std::deque"
    assert m.pick_container(access="index", stable_handles=True) == "std::list"
    book = m.AaplBook()
    for i, px in enumerate((10, 12, 8, 12)):
        book.add(m.Order(i, px, 100))
    book.cancel(1)
    assert book.quote() == [(12, 100), (10, 100), (8, 100)]
    book.cancel(3)
    assert book.quote(1) == [(10, 100)]
    book.print_trade(10, 3)
    book.print_trade(12, 2)
    assert book.tape_notional() == 54


def test_data_races_and_race_conditions() -> None:
    m = load("m04_threads/l01_threads_data_races.py")
    assert m.enumerate_interleavings() == {42: 18, 43: 2}
    assert m.enumerate_interleavings(start=0, threads=3)[3] == 6  # 3! fully serial schedules
    ops = m.increment_bytecode()
    assert ops[0].startswith("LOAD") and ops[-1].startswith("STORE") and len(ops) >= 3
    assert m.forced_lost_update() == 42
    assert m.locked_counter(200, 4) == 800
    assert m.racy_counter(200, 4) <= 800
    assert m.check_then_act(fixed=False) == ([True, True], 120)  # breach with clean accesses
    assert m.check_then_act(fixed=True) == ([False, True], 60)


def test_cache_hierarchy_model() -> None:
    m = load("m05_machine/l01_cpu_cache_hierarchy.py")
    assert m.split_address(0x1048) == (1, 1, 8)
    assert [m.split_address(a)[1] for a in (0x0000, 0x1000, 0x2000)] == [0, 0, 0]
    thrash = m.strided_loop(4096)
    assert (thrash.misses, thrash.hits) == (90, 0)
    spread = m.strided_loop(4096 + 64)
    assert (spread.misses, spread.hits) == (9, 81)
    fits = m.strided_loop(4096, n_lines=8)
    assert (fits.misses, fits.hits) == (8, 72)
    assert m.working_set(1_000) == (32_000, "L1")
    assert m.working_set(10_000) == (320_000, "L2")
    assert m.working_set(10_000_000)[1] == "DRAM"
