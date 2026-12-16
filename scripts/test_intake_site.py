"""Backlog #117: the bot's questions go to a file the site reads, as data, and moderators'
answers come back from the site's database as the button they pressed."""
import json
import pathlib
import sqlite3
import sys
import tempfile
import tomllib
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import intake_answer  # noqa: E402
import intake_ask  # noqa: E402
from intake_ask import uploaded_slugs  # noqa: E402
from intake_ask import choices_for, discovery_questions, photo_question, write_questions_file  # noqa: E402
from intake_answer import read_answers, site_answers, write_checked  # noqa: E402

FOUND = {"candidates": {
    "a/kbd": {"description": "a wireless split", "stars": 4, "licence": "MIT",
              "created": "2026-10-20", "pcb": ["pcb/left.kicad_pcb"], "firmware": ["zmk"]},
}}

# The table V9__moderation_answer.sql makes in the app's database.
SCHEMA = """CREATE TABLE moderation_answer (question_id TEXT PRIMARY KEY, reply TEXT NOT NULL,
            by_login TEXT NOT NULL, at TEXT NOT NULL DEFAULT 'now')"""


class Choices(unittest.TestCase):

    def test_yes_no_kinds(self):
        self.assertEqual([c["reply"] for c in choices_for("source", None)], ["y", "n"])
        self.assertEqual([c["reply"] for c in choices_for("discovery", None)],
                         ["y", "n", "later"])

    def test_a_photo_offers_each_image_then_none_and_skip(self):
        self.assertEqual([c["reply"] for c in choices_for("photo", 3)],
                         ["1", "2", "3", "none", "skip"])

    def test_a_board_offers_each_board_then_none(self):
        self.assertEqual([c["reply"] for c in choices_for("board", 2)], ["1", "2", "none"])


class BoardLink(unittest.TestCase):
    """Two boards in one folder once linked to the same folder page (2026-11-24)."""

    def test_each_board_file_opens_drawn_in_kicanvas(self):
        self.assertEqual(
            intake_ask.board_link("Aidan-OS/Mochi40", "PCB/Hotswap PCB.kicad_pcb"),
            "https://kicanvas.org/?github=https%3A%2F%2Fgithub.com%2FAidan-OS%2FMochi40"
            "%2Fblob%2FHEAD%2FPCB%2FHotswap%2520PCB.kicad_pcb")

    def test_two_files_in_one_folder_get_two_links(self):
        self.assertNotEqual(intake_ask.board_link("a/b", "PCB/PCB.kicad_pcb"),
                            intake_ask.board_link("a/b", "PCB/Hotswap PCB.kicad_pcb"))


class Question(unittest.TestCase):

    def setUp(self):
        self.q = discovery_questions(FOUND, ruled=set())[0]

    def test_the_id_is_kind_slug_and_fingerprint(self):
        kind, slug, fp = self.q["id"].split(":", 2)
        self.assertEqual((kind, slug), ("discovery", "a/kbd"))
        self.assertTrue(fp)

    def test_the_body_is_the_question_and_nothing_about_how_to_reply(self):
        self.assertIn("a wireless split", self.q["body"])
        self.assertNotIn("Reply", self.q["body"])
        self.assertNotIn("<!--", self.q["body"])

    def test_it_carries_its_buttons(self):
        self.assertEqual([c["reply"] for c in self.q["choices"]], ["y", "n", "later"])

    def test_a_photo_question_carries_its_candidates_as_data(self):
        cand = {"repo": "https://github.com/a/kbd",
                "images": [{"url": "https://x/1.jpg"}, {"url": "https://x/2.jpg"}]}
        q = photo_question("kbd", "Kbd", cand, [], "https://site", {})
        self.assertEqual(q["images"], ["https://x/1.jpg", "https://x/2.jpg"])
        self.assertEqual(q["repo"], "https://github.com/a/kbd")
        self.assertEqual([c["reply"] for c in q["choices"]], ["1", "2", "none", "skip"])


class QuestionsFile(unittest.TestCase):

    def test_written_whole_in_the_shape_the_site_reads(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "moderation" / "questions.json"
            write_questions_file(path, discovery_questions(FOUND, ruled=set()))
            data = json.loads(path.read_text())
            leftovers = [p.name for p in path.parent.iterdir() if p.name != "questions.json"]
        self.assertEqual([q["slug"] for q in data["questions"]], ["a/kbd"])
        self.assertEqual(leftovers, [], "no temp file left behind")


class Answers(unittest.TestCase):

    def db(self, d, rows):
        path = pathlib.Path(d) / "app.db"
        con = sqlite3.connect(path)
        con.execute(SCHEMA)
        con.executemany("INSERT INTO moderation_answer (question_id, reply, by_login) VALUES (?, ?, ?)", rows)
        con.commit()
        con.close()
        return path

    def test_read_from_the_sites_database(self):
        with tempfile.TemporaryDirectory() as d:
            path = self.db(d, [("discovery:a/kbd:fp1", "y", "fowlie")])
            self.assertEqual(read_answers(path), {"discovery:a/kbd:fp1": ("y", "fowlie")})

    def test_a_missing_database_is_no_answers(self):
        self.assertEqual(read_answers(pathlib.Path("/nonexistent/app.db")), {})

    def test_an_answer_becomes_a_ruling_once(self):
        q = discovery_questions(FOUND, ruled=set())[0]
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            questions = d / "questions.json"
            write_questions_file(questions, [q])
            db = self.db(d, [(q["id"], "y", "fowlie")])
            applied = d / "applied.json"
            discoveries = d / "discoveries.toml"
            with mock.patch.object(intake_answer, "DISCOVERIES", discoveries):
                run = intake_answer.Run()
                first = site_answers(run, questions, db, applied)
                intake_answer.mark_applied(applied, first[0])
                again = site_answers(intake_answer.Run(), questions, db, applied)
            rows = tomllib.loads(discoveries.read_text())["entry"]
        self.assertEqual(first, ([q["id"]], []))
        self.assertEqual(again, ([], []), "applied answers are not applied twice")
        self.assertEqual(rows, [{"repo": "a/kbd", "verdict": "design", "moderator": "fowlie"}])

    def test_not_finished_yet_is_recorded_to_ask_again(self):
        q = discovery_questions(FOUND, ruled=set())[0]
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            questions = d / "questions.json"
            write_questions_file(questions, [q])
            db = self.db(d, [(q["id"], "later", "fowlie")])
            discoveries = d / "discoveries.toml"
            with mock.patch.object(intake_answer, "DISCOVERIES", discoveries):
                result = site_answers(intake_answer.Run(), questions, db, d / "applied.json")
            rows = tomllib.loads(discoveries.read_text())["entry"]
        self.assertEqual(result, ([q["id"]], []))
        self.assertEqual([(r["repo"], r["verdict"]) for r in rows], [("a/kbd", "unfinished")])
        self.assertIn("ask_again", rows[0])

    def test_an_answer_not_marked_applied_is_applied_again(self):
        """Marking happens after the commit; if the commit fails, the answer comes back."""
        q = discovery_questions(FOUND, ruled=set())[0]
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            questions = d / "questions.json"
            write_questions_file(questions, [q])
            db = self.db(d, [(q["id"], "y", "fowlie")])
            with mock.patch.object(intake_answer, "DISCOVERIES", d / "discoveries.toml"):
                site_answers(intake_answer.Run(), questions, db, d / "applied.json")
                again = site_answers(intake_answer.Run(), questions, db, d / "applied.json")
        self.assertEqual(again, ([q["id"]], []))


    def apply(self, q, reply, **patches):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            questions = d / "questions.json"
            write_questions_file(questions, [q])
            db = self.db(d, [(q["id"], reply, "fowlie")])
            declines = d / "photo-declines.toml"
            with mock.patch.object(intake_answer, "DECLINES", declines), \
                    mock.patch.object(intake_answer, "DISCOVERIES", d / "discoveries.toml"):
                result = site_answers(intake_answer.Run(), questions, db, d / "applied.json")
            rows = tomllib.loads(declines.read_text())["entry"] if declines.exists() else []
        return result, rows

    def test_none_of_these_photos_is_declined_against_the_images_the_question_carried(self):
        cand = {"repo": "https://github.com/a/kbd", "images": [{"url": "https://x/1.jpg"}]}
        q = photo_question("kbd", "Kbd", cand, [], "https://site", {})
        result, rows = self.apply(q, "none")
        self.assertEqual(result, ([q["id"]], []))
        self.assertEqual(rows, [{"slug": "kbd", "verdict": "none", "images": q["id"].split(":")[2],
                                 "moderator": "fowlie"}])

    def test_a_reply_that_is_none_of_the_questions_buttons_is_refused(self):
        q = discovery_questions(FOUND, ruled=set())[0]
        result, _ = self.apply(q, "maybe")
        self.assertEqual(result[0], [])
        self.assertIn("maybe", result[1][0])

    def test_a_question_from_before_questions_carried_their_data_waits_for_the_next_ask(self):
        """The file on the server predates the deploy until tonight's ask rewrites it."""
        cand = {"repo": "https://github.com/a/kbd", "images": [{"url": "https://x/1.jpg"}]}
        q = photo_question("kbd", "Kbd", cand, [], "https://site", {})
        del q["images"], q["repo"]
        self.assertEqual(self.apply(q, "1"), (([], []), []))


class QuestionId(unittest.TestCase):
    """Board and source keys carry their tree (`qmk:ai03/orbit`), so the key itself has a
    colon. Splitting at the first two colons read every such answer as stale, and none
    was ever applied (found 2026-11-25)."""

    def test_a_key_with_its_tree_stays_whole(self):
        self.assertEqual(intake_answer.parse_id("board:qmk:ai03/orbit:81d1cfd6e3f1"),
                         ("board", "qmk:ai03/orbit", "81d1cfd6e3f1"))

    def test_a_key_without_a_colon_still_parses(self):
        self.assertEqual(intake_answer.parse_id("discovery:a/kbd:f96f40c55a58"),
                         ("discovery", "a/kbd", "f96f40c55a58"))


SOURCE_ROW = '''
[[entry]]
tree     = "qmk"
id       = "ai03/orbit"
source   = "ai03-2725/orbit"
verdict  = "drafted"
note     = ""
'''


class Stale(unittest.TestCase):
    """Issue #38: for nine days every board and source answer was thrown away as stale,
    and nothing said so. The ids here carry a tree, as real ones do: the old test's
    `source:qmk:x:fp0` looked stale for the same wrong reason, so it passed."""

    QID = "source:qmk:ai03/orbit:fp1"

    def answer(self, now):
        """Answer QID `y` while the source question currently stands as `now`."""
        q = {"id": self.QID, "kind": "source", "slug": "qmk:ai03/orbit", "title": "t",
             "body": "", "choices": choices_for("source", None)}
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            write_questions_file(d / "q.json", [q])
            db = Answers.db(None, d, [(q["id"], "y", "fowlie")])
            (d / "sources.toml").write_text(SOURCE_ROW)
            with mock.patch.object(intake_answer, "source_choices", return_value=now), \
                    mock.patch.object(intake_answer, "SOURCES", d / "sources.toml"):
                run = intake_answer.Run()
                result = site_answers(run, d / "q.json", db, d / "applied.json")
        return run, result

    def test_a_current_answer_with_a_tree_in_its_key_is_applied(self):
        run, result = self.answer({"qmk:ai03/orbit": {"fp": "fp1"}})
        self.assertEqual(result, ([self.QID], []))
        self.assertEqual(run.stale, [])
        self.assertEqual(run.lines, ["qmk:ai03/orbit: confirmed"])
        self.assertIn('verdict  = "confirmed"', run.sources)

    def test_an_answer_whose_question_changed_is_used_up_not_failed(self):
        run, result = self.answer({"qmk:ai03/orbit": {"fp": "fp2"}})
        self.assertEqual(result, ([self.QID], []))
        self.assertEqual(run.lines, [], "nothing to commit")

    def test_a_stale_answer_is_counted_so_the_check_can_say_so(self):
        run, _ = self.answer({"qmk:ai03/orbit": {"fp": "fp2"}})
        self.assertEqual(run.stale, [self.QID])

    def test_the_check_reports_how_many_were_thrown_away(self):
        self.assertEqual(intake_answer.stale_line(["board:qmk:a/b:f", "source:zmk:c:g"]),
                         "2 answer(s) not applied, their question changed: "
                         "board:qmk:a/b:f, source:zmk:c:g")
        self.assertIsNone(intake_answer.stale_line([]))


class Checked(unittest.TestCase):
    """The site shows when the bot next looks, and lets an answer be undone until then."""

    def test_the_time_of_the_check_is_written_beside_the_questions(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "moderation" / "checked.json"
            write_checked(path, "2026-11-16T10:20:30Z")
            data = json.loads(path.read_text())
            leftovers = [p.name for p in path.parent.iterdir() if p.name != "checked.json"]
        self.assertEqual(data, {"at": "2026-11-16T10:20:30Z"})
        self.assertEqual(leftovers, [], "no temp file left behind")

    def test_a_check_stamps_the_time_it_read_the_answers(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            checked = d / "checked.json"
            site_answers(intake_answer.Run(), d / "questions.json", d / "app.db",
                         d / "applied.json", checked=checked)
            at = json.loads(checked.read_text())["at"]
        self.assertRegex(at, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


if __name__ == "__main__":
    unittest.main()


# The table V10__photo_upload.sql makes, as much of it as the bot reads.
UPLOADS = """CREATE TABLE photo_upload (id INTEGER PRIMARY KEY, slug TEXT NOT NULL,
             login TEXT NOT NULL, jpg TEXT NOT NULL, status TEXT NOT NULL)"""


class UploadedPhotos(unittest.TestCase):
    """2026-11-24: a design someone added a photo to on the site gets no photo question."""

    def db(self, d, rows):
        path = pathlib.Path(d) / "app.db"
        con = sqlite3.connect(path)
        con.execute(UPLOADS)
        con.executemany("INSERT INTO photo_upload (slug, login, jpg, status) VALUES (?, 'alice', 'x', ?)", rows)
        con.commit(); con.close()
        return path

    def test_waiting_and_approved_uploads_count_and_declined_ones_do_not(self):
        with tempfile.TemporaryDirectory() as d:
            db = self.db(d, [("abacus", "approved"), ("adalyn", "waiting"), ("4by3", "rejected")])
            self.assertEqual({"abacus", "adalyn"}, uploaded_slugs(db))

    def test_no_database_or_no_table_is_no_uploads(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(set(), uploaded_slugs(pathlib.Path(d) / "missing.db"))
            sqlite3.connect(pathlib.Path(d) / "old.db").close()
            self.assertEqual(set(), uploaded_slugs(pathlib.Path(d) / "old.db"))

    def test_a_design_with_an_uploaded_photo_gets_no_photo_question(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "designs.json").write_text(json.dumps([{"slug": "abacus", "name": "Abacus"},
                                                        {"slug": "adalyn", "name": "Adalyn"}]))
            (d / "photos.json").write_text("{}")
            image = {"images": [{"url": "https://example.com/a.jpg"}], "repo": "https://github.com/a/b"}
            (d / "candidates.json").write_text(json.dumps({"abacus": image, "adalyn": image}))
            with mock.patch.object(intake_ask, "DESIGNS", d / "designs.json"), \
                    mock.patch.object(intake_ask, "PHOTOS", d / "photos.json"), \
                    mock.patch.object(intake_ask, "CANDIDATES", d / "candidates.json"), \
                    mock.patch.object(intake_ask, "DECISIONS", d / "none.json"), \
                    mock.patch.object(intake_ask, "DECLINES", d / "none.toml"):
                asked = intake_ask.photo_questions("https://site", uploaded={"abacus"})
            self.assertEqual(["adalyn"], [q["slug"] for q in asked])


class PhotoFilter(unittest.TestCase):
    """The image model's scores hide what is plainly not a finished build (2026-12-16)."""

    def ask(self, images, scores, declined=None):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "declines.toml").write_text(
                f'[[entry]]\nslug = "kbd"\nverdict = "none"\nimages = "{declined}"\n' if declined else "")
            (d / "designs.json").write_text(json.dumps([{"slug": "kbd", "name": "Kbd"}]))
            (d / "photos.json").write_text("{}")
            (d / "candidates.json").write_text(json.dumps(
                {"kbd": {"images": [{"url": u} for u in images], "repo": "https://github.com/a/kbd"}}))
            (d / "scores.json").write_text(json.dumps({"scores": scores}))
            with mock.patch.object(intake_ask, "DESIGNS", d / "designs.json"), \
                    mock.patch.object(intake_ask, "PHOTOS", d / "photos.json"), \
                    mock.patch.object(intake_ask, "CANDIDATES", d / "candidates.json"), \
                    mock.patch.object(intake_ask, "DECISIONS", d / "none.json"), \
                    mock.patch.object(intake_ask, "DECLINES", d / "declines.toml"), \
                    mock.patch.object(intake_ask, "SCORES", d / "scores.json"):
                return intake_ask.photo_questions("https://site")

    def test_an_image_scored_as_no_build_is_not_offered(self):
        [q] = self.ask(["https://x/render.png", "https://x/build.jpg"],
                       {"https://x/render.png": 0.03, "https://x/build.jpg": 0.97})
        self.assertEqual(q["images"], ["https://x/build.jpg"])
        self.assertIn("1 image", q["body"])

    def test_an_unscored_image_is_offered(self):
        [q] = self.ask(["https://x/new.jpg"], {})
        self.assertEqual(q["images"], ["https://x/new.jpg"])

    def test_when_every_image_scores_low_all_are_shown(self):
        # A collage with a real build in it scored 0.02 (keotl-11squares, 2026-12-16).
        [q] = self.ask(["https://x/pcb.jpg", "https://x/diagram.png"],
                       {"https://x/pcb.jpg": 0.1, "https://x/diagram.png": 0.2})
        self.assertEqual(q["images"], ["https://x/pcb.jpg", "https://x/diagram.png"])
        self.assertNotIn("hidden", q["body"])

    def test_a_design_declined_before_images_were_hidden_is_not_asked_again(self):
        images = ["https://x/render.png", "https://x/other-board.jpg"]
        seen = intake_ask.fingerprint(images)
        self.assertEqual([], self.ask(images, {"https://x/render.png": 0.03}, declined=seen))
