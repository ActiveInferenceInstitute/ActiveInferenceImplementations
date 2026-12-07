"""The action SHAs quoted in ``.github/GNN.md`` must be pins ``ci.yml`` uses.

Dependabot bumps the SHA-pinned actions in the workflow; the prose that
restates a pin must move with it instead of silently describing the previous
revision. Standard library only.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTION_PIN = re.compile(r"([\w.-]+/[\w./-]+)@([0-9a-f]{40})")


def action_pins(text: str) -> set[tuple[str, str]]:
    return set(ACTION_PIN.findall(text))


class WorkflowPinDocsTest(unittest.TestCase):
    def test_pointer_quotes_only_pins_the_workflow_uses(self) -> None:
        workflow = action_pins((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
        documented = action_pins((ROOT / ".github" / "GNN.md").read_text(encoding="utf-8"))
        self.assertTrue(documented, ".github/GNN.md quotes no SHA-pinned action")
        self.assertLessEqual(documented, workflow)

    def test_a_stale_sha_is_detected(self) -> None:
        workflow = action_pins("uses: astral-sh/setup-uv@" + "a" * 40)
        documented = action_pins("`astral-sh/setup-uv@" + "b" * 40 + "`")
        self.assertFalse(documented <= workflow)


if __name__ == "__main__":
    unittest.main()
