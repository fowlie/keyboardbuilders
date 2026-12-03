"""Tests for refresh_trees.py's sparse clones of whole-firmware forks (VPS disk, 2026-12-03)."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import refresh_trees  # noqa: E402
from trees import Registry  # noqa: E402


def registry(**fields):
    return Registry([dict({"id": "fork", "reader": "qmk", "url": "u", "ref": "main",
                           "_local": pathlib.Path("/c/fork")}, **fields)])


class SparsePaths(unittest.TestCase):

    def test_a_fork_keeps_only_the_top_folders_its_rows_name(self):
        rows = [("fork", "42keebs/rev57lp"), ("fork", "42keebs/discipad"),
                ("fork", "cheapino"), ("other", "lily58")]
        self.assertEqual(refresh_trees.sparse_paths(registry(), "fork", rows),
                         ["keyboards/42keebs", "keyboards/cheapino"])

    def test_upstream_is_cloned_whole(self):
        self.assertIsNone(refresh_trees.sparse_paths(
            registry(upstream=True), "fork", [("fork", "lily58")]))

    def test_a_designers_own_repo_is_cloned_whole(self):
        for fields in ({"records": "firmware"}, {"within": "qmk_firmware"}):
            self.assertIsNone(refresh_trees.sparse_paths(
                registry(**fields), "fork", [("fork", "hem")]))

    def test_a_fork_no_row_names_is_cloned_whole(self):
        # Nothing to narrow to; an empty sparse set would check out nothing at all.
        self.assertIsNone(refresh_trees.sparse_paths(registry(), "fork", []))


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class Refresh(unittest.TestCase):

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.origin = self.tmp/"origin"
        for kb in ("42keebs/rev57lp", "lily58"):
            (self.origin/"keyboards"/kb).mkdir(parents=True)
            (self.origin/"keyboards"/kb/"keyboard.json").write_text("{}")
        git("init", "-q", "-b", "main", cwd=self.origin)
        git("-c", "user.name=t", "-c", "user.email=t@t", "add", ".", cwd=self.origin)
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x", cwd=self.origin)
        self.entry = {"url": self.origin.as_uri(), "ref": "main"}
        self.local = self.tmp/"clone"

    def present(self):
        return sorted(str(p.parent.relative_to(self.local))
                      for p in self.local.rglob("keyboard.json"))

    def test_a_new_clone_holds_only_the_named_folders(self):
        state, _ = refresh_trees.refresh(self.entry, self.local, False, True,
                                         ["keyboards/42keebs"])
        self.assertEqual(state, "cloned")
        self.assertEqual(self.present(), ["keyboards/42keebs/rev57lp"])

    def test_a_whole_clone_already_there_is_narrowed(self):
        refresh_trees.refresh(self.entry, self.local, False, True)
        self.assertEqual(len(self.present()), 2)
        state, _ = refresh_trees.refresh(self.entry, self.local, False, True,
                                         ["keyboards/42keebs"])
        self.assertEqual(state, "recloned")  # the old pack holds every blob; only a fresh clone drops them
        self.assertEqual(self.present(), ["keyboards/42keebs/rev57lp"])

    def test_a_new_row_widens_a_sparse_clone(self):
        refresh_trees.refresh(self.entry, self.local, False, True, ["keyboards/42keebs"])
        refresh_trees.refresh(self.entry, self.local, False, True,
                              ["keyboards/42keebs", "keyboards/lily58"])
        self.assertEqual(self.present(),
                         ["keyboards/42keebs/rev57lp", "keyboards/lily58"])


if __name__ == "__main__":
    unittest.main()
