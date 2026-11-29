"""Execute the explicitly standalone examples in the Fluent Python notes.

Run from the repository root:
    python3 -m unittest discover -s tests -p 'test_fluent_python_examples.py' -v

Execute designated standalone examples and the self-contained focused examples.
Other fences may be incomplete sketches or require third-party dependencies.
The focused TCP example uses loopback networking, not an external service.
"""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = sorted((ROOT / "fluent-python").glob("chapter-*-summary.md"))
SECTION = re.compile(
    r"^## Worked example \(standalone\)\n(.*?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.MULTILINE | re.DOTALL)
FOCUSED_BLOCK = re.compile(
    r"^### Focused example:[^\n]*\n.*?^```python\n(.*?)^```",
    re.MULTILINE | re.DOTALL,
)


class FluentPythonExamples(unittest.TestCase):
    def test_chapter_count(self):
        self.assertEqual(len(CHAPTERS), 24)


def example_test(path, *, focused=False):
    def test(self):
        text = path.read_text(encoding="utf-8")
        if focused:
            blocks = FOCUSED_BLOCK.findall(text)
        else:
            sections = SECTION.findall(text)
            self.assertEqual(len(sections), 1, f"{path.name}: expected one example section")
            blocks = PYTHON_BLOCK.findall(sections[0])
        self.assertEqual(len(blocks), 1, f"{path.name}: expected one Python block")
        code = blocks[0]
        compile(code, str(path), "exec")
        # A real script isolates global state and permits portable worker imports
        # if future examples use multiprocessing. No project packages are needed.
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "example.py"
            script.write_text(code, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-I", str(script)],
                cwd=directory,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        self.assertEqual(
            result.returncode,
            0,
            f"{path.name}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )

    return test


for chapter in CHAPTERS:
    name = "test_" + chapter.stem.replace("-", "_")
    setattr(FluentPythonExamples, name, example_test(chapter))
    setattr(FluentPythonExamples, name + "_focused", example_test(chapter, focused=True))


if __name__ == "__main__":
    unittest.main()
