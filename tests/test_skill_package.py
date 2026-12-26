"""Offline packaging checks. No conformance fixtures or scorer runs are involved."""

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACK = Path("skills/arc-ceb")
BUILDER = Path("scripts/build_claude_skill.py")
LOCKED = (
    "locked/case.schema.json",
    "locked/ARC_CEB_1_0_RULES.md",
    "locked/SCORER_INSTRUCTIONS.md",
    "scripts/arc_ceb_enumerator.py",
)


class PackageTests(unittest.TestCase):
    def test_descriptions(self):
        descriptions = []
        for path in (ROOT / "AGENT_CONTRACT.md", ROOT / PACK / "SKILL.md"):
            header = path.read_text(encoding="utf-8").split("\n---\n", 1)[0]
            self.assertIn("name: arc-ceb", header.splitlines())
            # Both descriptions use one JSON-quoted string in YAML.
            line = next(s for s in header.splitlines() if s.startswith("description: "))
            value = json.loads(line.split(": ", 1)[1])
            self.assertIn("ARC-CEB", value)
            self.assertLessEqual(len(value), 200)
            self.assertNotRegex(value, r"[<>]|NEXT_PROMPT|CHAIN_COMPLETE")
            descriptions.append(value)
        self.assertEqual(descriptions[0], descriptions[1])

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        (self.repo / BUILDER).parent.mkdir()
        copyfile(ROOT / BUILDER, self.repo / BUILDER)
        copytree(ROOT / PACK, self.repo / PACK)
        self.archive = self.repo / "dist/arc-ceb.zip"

    def run_build(self, check=True):
        return subprocess.run([sys.executable, str(self.repo / BUILDER)],
                              cwd=self.repo / "skills", capture_output=True, check=check)

    def test_cli_discovery_and_payload(self):
        # The CLI gives a root SKILL.md priority and copies its whole directory.
        self.assertFalse(any(p.name.lower() == "skill.md" for p in ROOT.iterdir()))
        self.run_build()
        with ZipFile(self.archive) as archive:
            expected = set(archive.namelist())
        skill = ROOT / PACK
        actual = set()
        for path in skill.rglob("*"):
            if "__pycache__" in path.relative_to(skill).parts:
                continue
            self.assertFalse(path.is_symlink(), path)
            if path.is_file():
                actual.add(path.relative_to(skill.parent).as_posix())
        self.assertEqual(actual, expected)

    def test_contents_and_repeatability(self):
        pack = self.repo / PACK
        text = (pack / "SKILL.md").read_text(encoding="utf-8")
        refs = set(re.findall(r"\((references/[-a-z0-9]+\.md)\)", text))
        self.assertEqual(refs, {
            "references/conformance.md", "references/control-record.md",
            "references/enumeration.md", "references/install.md",
            "references/r1-r8.md", "references/repo-hygiene.md", "references/scoring.md",
        })
        files = refs | {"agents/openai.yaml", "SKILL.md", "scripts/audit.py", *LOCKED}
        expected = {"arc-ceb/" + p for p in files}
        for extra in ("references/local-notes.md", "locked/local.json", "scripts/private.py"):
            (pack / extra).write_text("exclude me", encoding="utf-8")
        self.run_build()
        data = self.archive.read_bytes()
        self.assertEqual(data, self.archive.with_suffix(".skill").read_bytes())
        with ZipFile(self.archive) as archive:
            self.assertIsNone(archive.testzip())
            self.assertCountEqual(archive.namelist(), expected)
            for name in expected:
                self.assertEqual(archive.read(name), (ROOT / "skills" / name).read_bytes())
        # Rebuilding after a checkout with different timestamps yields the same bytes.
        for relative in files:
            os.utime(pack / relative, (1000000000, 1000000000))
        self.archive.unlink()
        self.run_build()
        self.assertEqual(data, self.archive.read_bytes())
        self.assertEqual(data, self.archive.with_suffix(".skill").read_bytes())

    def test_locked_bytes_rejected_if_changed(self):
        for relative in LOCKED:
            with self.subTest(relative=relative):
                path = self.repo / PACK / relative
                # A single extra newline leaves the content usable but breaks the lock.
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                result = self.run_build(check=False)
                path.write_bytes(original)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"SHA-256", result.stderr)
                self.assertIn(path.name.encode(), result.stderr)
                self.assertFalse(self.archive.exists())
                self.assertFalse(self.archive.with_suffix(".skill").exists())

    def test_missing_reference_rejected(self):
        (self.repo / PACK / "references/scoring.md").unlink()
        result = self.run_build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"scoring.md", result.stderr)
        self.assertFalse(self.archive.exists())
        self.assertFalse(self.archive.with_suffix(".skill").exists())

    def test_empty_metadata_rejected(self):
        (self.repo / PACK / "agents/openai.yaml").write_bytes(b"  \n")
        result = self.run_build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"openai.yaml", result.stderr)
        self.assertFalse(self.archive.exists())
        self.assertFalse(self.archive.with_suffix(".skill").exists())


if __name__ == "__main__":
    unittest.main()
