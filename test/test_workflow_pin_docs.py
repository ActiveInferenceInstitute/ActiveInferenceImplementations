"""The action SHAs quoted in ``.github/GNN.md`` must be pins ``ci.yml`` uses.

Dependabot bumps the SHA-pinned actions in the workflow; the prose that
restates a pin must move with it instead of silently describing the previous
revision. Also check that notebook execution refuses an unverified runtime.
Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[1]
ACTION_PIN = re.compile(r"([\w.-]+/[\w./-]+)@([0-9a-f]{40})")
DOCS = (
    ROOT / ".github" / "GNN.md",
    ROOT / "docs" / "verification" / "gnn-conformance.md",
)


def action_pins(text: str) -> set[tuple[str, str]]:
    return set(ACTION_PIN.findall(text))


class WorkflowPinDocsTest(unittest.TestCase):
    def test_documented_pins_quote_only_the_workflow_uses(self) -> None:
        workflow = action_pins((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
        for path in DOCS:
            with self.subTest(path=path.name):
                documented = action_pins(path.read_text(encoding="utf-8"))
                self.assertTrue(documented, f"{path} quotes no SHA-pinned action")
                self.assertLessEqual(documented, workflow)

    def test_documented_parser_count_and_uv_range_match_the_pin(self) -> None:
        pin = json.loads((ROOT / "specs" / "gnn-pin.json").read_text(encoding="utf-8"))
        uv = (ROOT / "uv.toml").read_text(encoding="utf-8")
        prose = (ROOT / "docs" / "verification" / "gnn-conformance.md").read_text(encoding="utf-8")
        self.assertIn("digests of six parser", prose)
        self.assertEqual(len(pin["parser_files"]), 6)
        required = re.search(r'required-version = "([^"]+)"', uv)
        self.assertIsNotNone(required)
        self.assertIn(f'`required-version = "{required.group(1)}"`', prose)

    def test_vmp_notebook_points_to_the_parser_pin(self) -> None:
        path = ROOT / "RxInfer.jl" / "01_message_passing.ipynb"
        notebook = json.loads(path.read_text(encoding="utf-8"))
        prose = [
            "".join(cell["source"]) for cell in notebook["cells"]
            if cell["cell_type"] == "markdown"
        ]
        signposts = [text for text in prose if "specs/gnn-pin.json" in text]
        self.assertTrue(any("](../specs/gnn-pin.json)" in text for text in signposts))
        pin = json.loads((ROOT / "specs" / "gnn-pin.json").read_text(encoding="utf-8"))
        for text in signposts:
            for tag in re.findall(r"\bv\d+\.\d+\.\d+\b", text):
                self.assertEqual(tag, pin["tag"])
            for revision in re.findall(r"\b[0-9a-f]{7,40}\b", text):
                self.assertTrue(pin["commit"].startswith(revision), revision)

    def test_notebook_guides_follow_project_julia_compat(self) -> None:
        project = tomllib.loads((ROOT / "Project.toml").read_text(encoding="utf-8"))
        minimum = project["compat"]["julia"]
        for name in ("README.md", "docs/guides/notebooks.md", "docs/reference/repository-layout.md"):
            with self.subTest(path=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertIn(f"{minimum} <= Julia < 2.0", text)

    def test_a_stale_sha_is_detected(self) -> None:
        workflow = action_pins("uses: astral-sh/setup-uv@" + "a" * 40)
        documented = action_pins("`astral-sh/setup-uv@" + "b" * 40 + "`")
        self.assertFalse(documented <= workflow)


class NotebookRuntimeTest(unittest.TestCase):
    def test_notebooks_refuses_partial_and_stale_installations(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copyfile(ROOT / "run.sh", root / "run.sh")
            (root / "specs").mkdir()
            requirements = Path("specs/notebook-runtime-requirements.txt")
            shutil.copyfile(ROOT / requirements, root / requirements)
            runtime = root / "_build" / "notebook-runtime"
            venv.EnvBuilder(with_pip=False).create(runtime)

            for state in ("partial", "stale"):
                with self.subTest(state=state):
                    if state == "stale":
                        (runtime / ".requirements.sha256").write_text("0" * 64 + "\n", encoding="utf-8")
                    result = subprocess.run(
                        ["bash", str(root / "run.sh"), "notebooks"],
                        env={**os.environ, "PYTHON_BIN": sys.executable},
                        capture_output=True, text=True, timeout=10, check=False,
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("run ./run.sh setup", result.stderr)


if __name__ == "__main__":
    unittest.main()
