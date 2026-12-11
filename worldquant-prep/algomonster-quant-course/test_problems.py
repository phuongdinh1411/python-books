"""Runs every problem file's sample: solve(SAMPLE_IN) must equal SAMPLE_OUT.

uv run pytest worldquant-prep/algomonster-quant-course -q
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).parent
PROBLEMS = sorted(ROOT.glob("m*/p*.py"))


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"{path.parent.name}_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("path", PROBLEMS, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_sample(path: Path) -> None:
    mod = _load(path)
    assert mod.solve(mod.SAMPLE_IN) == mod.SAMPLE_OUT
    for case_in, case_out in getattr(mod, "EXTRA_CASES", []):
        assert mod.solve(case_in) == case_out
