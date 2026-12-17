"""Run from the repository root with Python and PyYAML. No application services required."""

import re
import unittest
from pathlib import Path

import yaml

SKILLS = Path(__file__).resolve().parents[2]
ROOT = SKILLS.parents[1]


def prose(path: Path) -> str:
    """Read the project's Markdown conventions, excluding examples and comments."""
    text = path.read_text(encoding="utf-8")
    return re.sub(r"```.*?```|`[^`\n]*`|<!--.*?-->", "", text, flags=re.DOTALL)


class ProjectSkills(unittest.TestCase):
    def test_discovery(self) -> None:
        link = ROOT / ".agents" / "skills"
        self.assertTrue(link.is_symlink(), link)
        self.assertFalse(link.readlink().is_absolute())
        self.assertTrue(link.samefile(SKILLS))
        for path in SKILLS.glob("*/SKILL.md"):
            self.assertTrue((link / path.parent.name / path.name).samefile(path), path)

    def test_agent_instructions(self) -> None:
        pointer = (ROOT / "AGENTS.md").read_text(encoding="utf-8").strip()
        self.assertEqual(pointer, "Read and follow [CLAUDE.md](./CLAUDE.md).")
        self.assertTrue((ROOT / "CLAUDE.md").is_file())

    def test_catalog(self) -> None:
        names = {
            path.name
            for path in SKILLS.iterdir()
            if path.is_dir() and not path.name.startswith(".")
        }
        self.assertIn(Path(__file__).resolve().parents[1].name, names)
        instructions = prose(ROOT / "CLAUDE.md")
        self.assertIn("## Project skills\n", instructions)
        catalog = instructions.split("## Project skills\n", 1)[1].split("\n#", 1)[0]
        header = "| Task | Skills |\n| --- | --- |"
        self.assertIn(header, catalog)
        links = []
        for row in catalog.split(header, 1)[1].strip().splitlines():
            if not row.startswith("|"):
                break
            task, skills = row.strip("|").split("|")
            self.assertTrue(task.strip(), row)
            entries = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", skills)
            self.assertTrue(entries, row)
            links.extend(entries)
        expected = [(name, f"./.claude/skills/{name}/SKILL.md") for name in names]
        self.assertCountEqual(links, expected)
        for name in sorted(names):
            with self.subTest(name=name):
                path = SKILLS / name / "SKILL.md"
                start, header, body = path.read_text(encoding="utf-8").split("---\n", 2)
                self.assertEqual(start, "")
                meta = yaml.safe_load(header)
                self.assertEqual(meta["name"], name)
                self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertLessEqual(len(name), 64)
                self.assertIsInstance(meta["description"], str)
                self.assertTrue(0 < len(meta["description"].strip()) <= 1024)
                self.assertTrue(body.strip())

    def test_relative_links(self) -> None:
        for path in [ROOT / "CLAUDE.md", *SKILLS.glob("*/SKILL.md")]:
            text = prose(path)
            targets = re.findall(r"\]\(([^)\s]+)(?:\s+[^)]*)?\)", text)
            targets.extend(re.findall(r"^ {0,3}\[[^\]]+\]:\s+(\S+)", text, re.MULTILINE))
            for target in targets:
                if re.match(r"[a-zA-Z][\w+.-]*:", target):
                    continue
                with self.subTest(path=path, target=target):
                    relative, _, anchor = target.partition("#")
                    dest = path.parent / relative if relative else path
                    self.assertTrue(dest.is_dir() if relative.endswith("/") else dest.is_file())
                    if anchor and dest.suffix == ".md":
                        headings = re.findall(
                            r"^#{1,6} (.+)$", dest.read_text(encoding="utf-8"), re.MULTILINE
                        )
                        slugs = [
                            re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings
                        ]
                        self.assertIn(anchor, slugs)


if __name__ == "__main__":
    unittest.main()
