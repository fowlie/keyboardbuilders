import unittest

from added_dates import update

BOARDS = {"a": {"repo": "x/a", "paths": ["a.kicad_pcb"]},
          "a-v1": {"repo": "x/a", "paths": ["a.kicad_pcb"]},
          "b": {"repo": "x/b", "paths": ["b.kicad_pcb"]}}


class AddedDatesTest(unittest.TestCase):
    def test_a_new_design_is_added_today(self):
        ledger = {}
        self.assertEqual(update(ledger, [{"slug": "b"}], BOARDS, [], "2026-11-29"), {"b": "2026-11-29"})

    def test_a_design_seen_before_keeps_its_first_date(self):
        ledger = {"slugs": {"b": "2026-09-01"}, "boards": {"x/b\tb.kicad_pcb": "2026-09-01"}}
        self.assertEqual(update(ledger, [{"slug": "b"}], BOARDS, [], "2026-11-29"), {"b": "2026-09-01"})

    def test_a_new_slug_on_an_old_board_is_not_new(self):
        ledger = {"slugs": {"a": "2026-08-29"}, "boards": {"x/a\ta.kicad_pcb": "2026-08-29"}}
        self.assertEqual(update(ledger, [{"slug": "a-v1"}], BOARDS, [], "2026-11-29"), {"a-v1": "2026-08-29"})

    def test_a_renamed_slug_keeps_the_old_slugs_date(self):
        ledger = {"slugs": {"old": "2026-08-29"}}
        got = update(ledger, [{"slug": "b"}], BOARDS, [{"was": "old", "now": "b"}], "2026-11-29")
        self.assertEqual(got, {"b": "2026-08-29"})


if __name__ == "__main__":
    unittest.main()
