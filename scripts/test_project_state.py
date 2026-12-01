import subprocess
import tempfile
import unittest
from pathlib import Path

from project_state import changed_fields, snapshot


class ProjectStateTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.root / "VERSION").write_text("0.0.1\n", encoding="utf-8")
        self.git("add", "VERSION")
        self.git("commit", "-qm", "Initial version")
        self.git("tag", "v0.0.1")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)

    def test_clean_tagged(self):
        state = snapshot(self.root)
        self.assertEqual(state["version"], "0.0.1")
        self.assertTrue(state["version_tag_at_head"])
        self.assertTrue(state["version_matches_head"])
        self.assertEqual(state["tracked_changes"], 0)
        self.assertEqual(state["untracked_entries"], 0)
        self.assertEqual(state["worktrees"], 1)
        self.assertEqual(changed_fields(state, state), [])

    def test_dirty_and_untracked(self):
        before = snapshot(self.root)
        (self.root / "VERSION").write_text("0.0.2\n", encoding="utf-8")
        (self.root / "private-name.txt").write_text("test", encoding="utf-8")
        after = snapshot(self.root)
        self.assertFalse(after["version_matches_head"])
        self.assertEqual(after["tracked_changes"], 1)
        self.assertEqual(after["untracked_entries"], 1)
        self.assertNotIn("private-name.txt", str(after))
        self.assertEqual(changed_fields(after, before),
                         ["tracked_changes", "untracked_entries", "version", "version_matches_head"])

    def test_invalid_version_and_schema(self):
        with self.assertRaises(ValueError):
            changed_fields(snapshot(self.root), {"schema": 2})
        (self.root / "VERSION").write_text("bad", encoding="utf-8")
        with self.assertRaises(ValueError):
            snapshot(self.root)


if __name__ == "__main__":
    unittest.main()
