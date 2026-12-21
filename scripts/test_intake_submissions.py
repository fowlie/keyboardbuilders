"""Tests for intake_submissions.py: a repo someone added on the site is read once, best
effort, and asked about like a found one."""
import pathlib
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from intake_ask import discovery_questions  # noqa: E402
from intake_submissions import candidate, read_submissions, update  # noqa: E402

META = {"full_name": "Some/Split", "description": "a split", "stargazers_count": 3,
        "license": {"spdx_id": "MIT"}, "created_at": "2026-12-01T10:00:00Z",
        "default_branch": "main"}


class Candidate(unittest.TestCase):

    def test_the_facts_a_discovery_question_shows_and_who_added_it(self):
        c = candidate(META, ["pcb/split.kicad_pcb", "config/boards/shields/s/s.zmk.yml"],
                      lambda pcb: 21, "builder", "2026-12-21T10:00:00Z")
        self.assertEqual(c, {"full_name": "Some/Split", "description": "a split", "stars": 3, "licence": "MIT",
                             "created": "2026-12-01", "pcb": ["pcb/split.kicad_pcb"],
                             "switches": 21, "firmware": ["zmk"],
                             "submitted_by": "builder", "submitted_at": "2026-12-21T10:00:00Z"})

    def test_no_filter_a_person_chose_it(self):
        c = candidate(META, [], lambda pcb: 0, "builder", "t")
        self.assertEqual((c["pcb"], c["switches"]), ([], None))

    def test_a_board_that_cannot_be_read_is_unknown_not_a_failure(self):
        def broken(pcb):
            raise RuntimeError("boom")
        self.assertIsNone(candidate(META, ["a.kicad_pcb"], broken, "b", "t")["switches"])


class Update(unittest.TestCase):

    def test_each_repo_is_read_once(self):
        seen = []

        def read(repo, by, at):
            seen.append(repo)
            return {"submitted_by": by}
        state = update({}, [("a/b", "x", "t1")], read)
        state = update(state, [("a/b", "x", "t1"), ("c/d", "y", "t2")], read)
        self.assertEqual(seen, ["a/b", "c/d"])
        self.assertEqual(sorted(state["candidates"]), ["a/b", "c/d"])

    def test_a_repo_github_does_not_have_is_remembered_as_missing(self):
        def read(repo, by, at):
            raise LookupError("Not Found")
        state = update({}, [("gone/repo", "x", "t")], read)
        self.assertEqual(state["missing"], {"gone/repo": "x"})
        self.assertEqual(state["candidates"], {})

    def test_a_github_hiccup_leaves_the_repo_to_be_read_next_time(self):
        def read(repo, by, at):
            raise RuntimeError("HTTP 502")
        self.assertEqual(update({}, [("a/b", "x", "t")], read), {"candidates": {}, "missing": {}})


class Read(unittest.TestCase):

    def test_submissions_come_from_the_sites_database_oldest_first(self):
        with tempfile.TemporaryDirectory() as d:
            db = pathlib.Path(d) / "app.db"
            con = sqlite3.connect(db)
            con.execute("CREATE TABLE submission (repo TEXT PRIMARY KEY, by_login TEXT, at TEXT)")
            con.execute("INSERT INTO submission VALUES ('b/2', 'y', '2026-12-21T11:00:00Z')")
            con.execute("INSERT INTO submission VALUES ('a/1', 'x', '2026-12-21T10:00:00Z')")
            con.commit(); con.close()
            self.assertEqual(read_submissions(db), [("a/1", "x", "2026-12-21T10:00:00Z"),
                                                    ("b/2", "y", "2026-12-21T11:00:00Z")])

    def test_no_database_or_no_table_is_no_submissions(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(read_submissions(pathlib.Path(d) / "none.db"), [])
            sqlite3.connect(pathlib.Path(d) / "empty.db").close()
            self.assertEqual(read_submissions(pathlib.Path(d) / "empty.db"), [])


class Asked(unittest.TestCase):

    FOUND = {"candidates": {"a/kbd": {"description": "", "stars": 0, "licence": None,
                                      "created": "2026-12-01", "pcb": [], "switches": None,
                                      "firmware": [], "submitted_by": "builder"}}}

    def test_the_question_says_who_added_it(self):
        q = discovery_questions(self.FOUND, ruled=set())[0]
        self.assertEqual(q["title"], "Added by @builder: is a/kbd a keyboard design?")
        self.assertIn("no KiCad board found", q["body"])

    def test_a_repo_found_and_added_is_asked_once(self):
        found = {"candidates": {"a/kbd": {"description": "", "stars": 0, "licence": None,
                                          "created": "2026-12-01", "pcb": ["x.kicad_pcb"],
                                          "firmware": []}}}
        qs = discovery_questions(found, ruled=set(), submitted=self.FOUND)
        self.assertEqual(len(qs), 1)
        self.assertTrue(qs[0]["title"].startswith("Added by @builder"))

    def test_the_repo_keeps_githubs_spelling_so_its_question_id_does_not_change(self):
        found = {"candidates": {"A/Kbd": {"description": "", "stars": 0, "licence": None,
                                          "created": "2026-12-01", "pcb": [], "firmware": []}}}
        added = {"candidates": {"a/kbd": {**self.FOUND["candidates"]["a/kbd"], "full_name": "A/Kbd"}}}
        plain = discovery_questions(found, ruled=set())[0]
        q = discovery_questions(found, ruled=set(), submitted=added)[0]
        self.assertEqual(q["id"], plain["id"])
        self.assertIn("is A/Kbd a keyboard design", q["title"])


if __name__ == "__main__":
    unittest.main()
