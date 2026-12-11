"""Verify the debugging labs: each broken lab fails its checks, each reference fix passes.

Run: python -m unittest discover -s tests -p 'test_debugging_labs.py' -v
Standard library only. Each run copies the lab into a temporary directory, so
the learner's working copy of lab.py is never read or modified.
"""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "quant-prep" / "core" / "debugging-labs"
LAB_DIRS = sorted(p for p in LABS.iterdir() if p.is_dir() and p.name[:2].isdigit())


def solution_for(lab_dir):
    matches = sorted((LABS / "solutions").glob(f"{lab_dir.name[:2]}_*.py"))
    assert len(matches) == 1, f"expected one solution for {lab_dir.name}, found {matches}"
    return matches[0]


def run_check(lab_dir, implementation):
    with tempfile.TemporaryDirectory() as directory:
        shutil.copy(lab_dir / "lab_check.py", directory)
        shutil.copy(implementation, Path(directory) / "lab.py")
        return subprocess.run(
            [sys.executable, "-E", "-s", "lab_check.py"],
            cwd=directory, capture_output=True, text=True, timeout=120, check=False,
        )


class DebuggingLabs(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual([p.name[:2] for p in LAB_DIRS], ["01", "02", "03", "04"])
        for lab_dir in LAB_DIRS:
            with self.subTest(lab=lab_dir.name):
                self.assertTrue((lab_dir / "lab.py").is_file())
                self.assertTrue((lab_dir / "lab_check.py").is_file())
                solution_for(lab_dir)


def broken_fails(lab_dir):
    def test(self):
        result = run_check(lab_dir, lab_dir / "lab.py")
        self.assertNotEqual(result.returncode, 0, f"{lab_dir.name}: broken lab passes its checks")
        self.assertIn("FAIL", result.stderr, f"{lab_dir.name}: expected assertion failures\n{result.stderr}")
    return test


def solution_passes(lab_dir):
    def test(self):
        result = run_check(lab_dir, solution_for(lab_dir))
        self.assertEqual(result.returncode, 0, f"{lab_dir.name}\n{result.stdout}\n{result.stderr}")
    return test


for lab_dir in LAB_DIRS:
    slug = lab_dir.name.replace("-", "_")
    setattr(DebuggingLabs, f"test_lab_{slug}_broken_fails", broken_fails(lab_dir))
    setattr(DebuggingLabs, f"test_lab_{slug}_solution_passes", solution_passes(lab_dir))


if __name__ == "__main__":
    unittest.main()
