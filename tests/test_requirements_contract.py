"""Contract tests for pinned runtime dependencies and version metadata."""

import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINNED = re.compile(r"^[A-Za-z0-9_.-]+==[A-Za-z0-9_.+-]+$")


def requirement_lines(path):
    lines = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-r "):
            continue
        lines.append(line)
    return lines


class RequirementsContractTests(unittest.TestCase):
    def test_runtime_requirements_are_exactly_pinned(self):
        for relative in ("requirements.txt", "LLM_Methods/requirements.txt", "requirements-dev.txt"):
            lines = requirement_lines(ROOT / relative)
            self.assertTrue(lines, relative)
            for line in lines:
                self.assertRegex(line, PINNED, f"{relative}: {line}")

    def test_pyproject_dependencies_match_requirements(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(
            project["dependencies"],
            requirement_lines(ROOT / "requirements.txt"),
        )
        self.assertEqual(
            project["optional-dependencies"]["llm"],
            requirement_lines(ROOT / "LLM_Methods" / "requirements.txt"),
        )
        self.assertEqual(
            project["optional-dependencies"]["dev"],
            [line for line in requirement_lines(ROOT / "requirements-dev.txt") if line.startswith(("ruff==", "coverage=="))],
        )


if __name__ == "__main__":
    unittest.main()
