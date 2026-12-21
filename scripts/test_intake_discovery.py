"""Tests for the `discovery` question kind (#105): asking about a found repo, recording
the owner's answer."""
import pathlib
import sys
import tempfile
import tomllib
import unittest
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from intake_answer import append_discovery  # noqa: E402
from intake_ask import discovery_questions, discovery_rulings, in_kind_order  # noqa: E402

FOUND = {"candidates": {
    "a/kbd": {"description": "a wireless split", "stars": 4, "licence": "MIT",
              "created": "2026-10-20", "pcb": ["pcb/left.kicad_pcb"], "firmware": ["zmk"],
              "switches": 21},
    "b/pad": {"description": "", "stars": 0, "licence": None,
              "created": "2026-10-21", "pcb": ["pad.kicad_pcb"], "firmware": []},
}}


class Questions(unittest.TestCase):

    def test_one_question_per_candidate(self):
        qs = discovery_questions(FOUND, ruled=set())
        self.assertEqual([q["slug"] for q in qs], ["a/kbd", "b/pad"])

    def test_the_body_names_what_the_scan_found(self):
        body = discovery_questions(FOUND, ruled=set())[0]["body"]
        for fact in ["https://github.com/a/kbd", "a wireless split", "pcb/left.kicad_pcb",
                     "zmk", "MIT", "21 switches"]:
            self.assertIn(fact, body)

    def test_a_ruled_repo_is_not_asked_again_whatever_its_case(self):
        qs = discovery_questions(FOUND, ruled={"a/kbd"})
        self.assertEqual([q["slug"] for q in qs], ["b/pad"])


class AppendDiscovery(unittest.TestCase):

    def test_rulings_accumulate_as_entries(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "discoveries.toml"
            append_discovery(path, "a/kbd", "design", "fowlie")
            append_discovery(path, "b/pad", "not_design", "someone")
            rows = tomllib.loads(path.read_text())["entry"]
        self.assertEqual(rows, [
            {"repo": "a/kbd", "verdict": "design", "moderator": "fowlie"},
            {"repo": "b/pad", "verdict": "not_design", "moderator": "someone"},
        ])


class Order(unittest.TestCase):
    """No cap: every question is queued, grouped by kind."""

    def test_every_question_is_kept_grouped_in_kind_order(self):
        qs = [{"kind": k, "id": f"{k}{i}"} for k, n in
              (("discovery", 2), ("photo", 40), ("source", 1)) for i in range(n)]
        out = in_kind_order(qs)
        self.assertEqual(43, len(out))
        self.assertEqual(["photo0", "photo39", "source0", "discovery0", "discovery1"],
                         [out[0]["id"], out[39]["id"], out[40]["id"], out[41]["id"], out[42]["id"]])


class AutoApprove(unittest.TestCase):
    SAFE = {"licence": "MIT", "firmware": ["zmk"], "switches": 40, "description": "a split"}

    def test_a_candidate_with_every_sign_is_safe(self):
        from auto_approve_discoveries import is_safe
        self.assertTrue(is_safe(self.SAFE))

    def test_any_missing_sign_makes_it_unsafe(self):
        from auto_approve_discoveries import is_safe
        for key, bad in [("licence", None), ("licence", "NOASSERTION"), ("firmware", []),
                         ("switches", 19), ("description", "  ")]:
            self.assertFalse(is_safe({**self.SAFE, key: bad}), key)

    def test_ruled_repos_are_left_alone(self):
        from auto_approve_discoveries import safe_unruled
        found = {"candidates": {"a/x": self.SAFE, "B/Y": self.SAFE}}
        self.assertEqual(["a/x"], safe_unruled(found, {"b/y"}))


class NotFinishedYet(unittest.TestCase):
    """A third answer: a design, but not finished. Asked again after a wait (owner,
    2026-12-02), so the answers can later show which signs mark a finished design."""

    def rows(self, *rows):
        return [{"repo": r, "verdict": v, "moderator": "fowlie", **extra}
                for r, v, extra in rows]

    def test_the_question_offers_not_finished_yet(self):
        q = discovery_questions(FOUND, ruled=set())[0]
        self.assertIn({"reply": "later", "label": "Not finished yet"}, q["choices"])

    def test_the_answer_is_recorded_with_the_date_to_ask_again(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "discoveries.toml"
            append_discovery(path, "a/kbd", "unfinished", "fowlie", today=date(2026, 12, 2))
            rows = tomllib.loads(path.read_text())["entry"]
        self.assertEqual(rows, [{"repo": "a/kbd", "verdict": "unfinished", "moderator": "fowlie",
                                 "ask_again": "2027-01-01"}])

    def test_it_waits_until_the_date_then_is_asked_again(self):
        rows = self.rows(("a/kbd", "unfinished", {"ask_again": "2027-01-01"}))
        before, _ = discovery_rulings(rows, date(2026, 12, 31))
        on, _ = discovery_rulings(rows, date(2027, 1, 1))
        self.assertEqual({"a/kbd"}, before)
        self.assertEqual(set(), on)

    def test_the_latest_answer_wins(self):
        rows = self.rows(("a/kbd", "unfinished", {"ask_again": "2027-01-01"}),
                         ("A/kbd", "design", {}))
        ruled, _ = discovery_rulings(rows, date(2027, 2, 1))
        self.assertEqual({"a/kbd"}, ruled)

    def test_asking_again_is_a_new_question(self):
        """The site keeps one answer per question id; reusing the id would show the
        question as already answered and the bot would skip it as applied."""
        first = discovery_questions(FOUND, ruled=set())[0]
        again = discovery_questions(FOUND, ruled=set(), rounds={"a/kbd": 1})[0]
        self.assertEqual("a/kbd", again["slug"])
        self.assertNotEqual(first["id"], again["id"])
        self.assertIn("not finished", again["body"])

    def test_rounds_count_the_not_finished_answers(self):
        rows = self.rows(("a/kbd", "unfinished", {"ask_again": "2027-01-01"}),
                         ("a/kbd", "unfinished", {"ask_again": "2027-02-01"}))
        _, rounds = discovery_rulings(rows, date(2027, 3, 1))
        self.assertEqual({"a/kbd": 2}, rounds)

    def test_auto_approve_leaves_a_not_finished_repo_to_the_owner(self):
        from auto_approve_discoveries import settled_or_owners
        rows = self.rows(("a/kbd", "unfinished", {"ask_again": "2027-01-01"}))
        self.assertIn("a/kbd", settled_or_owners(rows, date(2027, 2, 1)))


if __name__ == "__main__":
    unittest.main()
