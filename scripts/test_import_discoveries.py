"""Tests for import_discoveries.py (#105 step 2): a repo the owner called a design, whose
QMK record lives inside it, becomes a tree and source rows."""
import pathlib
import sys
import tomllib
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from import_discoveries import Unfit, layout, name_for, qmk_records, rows_for, tree_id  # noqa: E402


class Records(unittest.TestCase):

    def test_a_folder_with_keyboard_json_is_a_record(self):
        self.assertEqual(qmk_records(["firmware/hem/keyboard.json", "pcb/hem.kicad_pcb"]),
                         ["firmware/hem"])

    def test_keymaps_are_not_records(self):
        self.assertEqual(qmk_records(["kb/keyboard.json", "kb/keymaps/default/info.json"]),
                         ["kb"])

    def test_only_the_exact_file_names_count(self):
        self.assertEqual(qmk_records(["guide/build-info.json", "kb/info.json"]), ["kb"])

    def test_an_info_json_above_records_is_shared_settings_not_a_record(self):
        paths = ["fw/lazy/info.json", "fw/lazy/left/keyboard.json",
                 "fw/lazy/right/keyboard.json"]
        self.assertEqual(qmk_records(paths), ["fw/lazy/left", "fw/lazy/right"])

    def test_a_record_at_the_repo_root(self):
        self.assertEqual(qmk_records(["keyboard.json", "kb.kicad_pcb"]), ["."])


class Layout(unittest.TestCase):
    """Where the tree's record ids start. The id becomes the design's slug, so it must be
    the keyboard's own folder name, not `firmware`."""

    def test_after_a_keyboards_folder_as_in_qmk(self):
        self.assertEqual(layout(["vial-qmk/keyboards/ruby66"]),
                         ("vial-qmk/keyboards", ["ruby66"]))

    def test_without_one_the_id_starts_at_the_topmost_folder_holding_a_record_file(self):
        paths = ["fw/qmk/lazy/info.json", "fw/qmk/lazy/left/keyboard.json",
                 "fw/qmk/lazy/right/keyboard.json"]
        self.assertEqual(layout(qmk_records(paths), paths),
                         ("fw/qmk", ["lazy/left", "lazy/right"]))

    def test_a_revision_folder_keeps_the_keyboard_folder_above_it(self):
        paths = ["fw/qmk/omar/rev_a/keyboard.json", "fw/qmk/omar/rev_b/keyboard.json"]
        self.assertEqual(layout(qmk_records(paths), paths),
                         ("fw/qmk", ["omar/rev_a", "omar/rev_b"]))

    def test_a_record_named_for_its_role_not_the_keyboard_is_unfit(self):
        with self.assertRaises(Unfit):
            layout(["firmware"], ["firmware/keyboard.json"])

    def test_records_under_different_roots_are_unfit(self):
        with self.assertRaises(Unfit):
            layout(["a/keyboards/one", "b/keyboards/two"])


class Name(unittest.TestCase):

    def test_the_records_own_keyboard_name(self):
        self.assertEqual(name_for("omar/rev_b", [{"keyboard_name": "Omar Keyboard"}]),
                         "Omar Keyboard")

    def test_the_nearest_record_file_that_names_it(self):
        self.assertEqual(name_for("lazy/left", [{}, {"keyboard_name": "LazyDragon64"}]),
                         "LazyDragon64")

    def test_else_the_folder_skipping_a_revision(self):
        self.assertEqual(name_for("omar/rev_b", []), "omar")


class Rows(unittest.TestCase):

    def test_tree_id_is_owner_and_repo_lowercased(self):
        self.assertEqual(tree_id("Maka8295/lazydragon64"), "maka8295-lazydragon64")

    def test_one_tree_rooted_at_the_repo_and_one_source_row_per_record(self):
        tree, sources = rows_for("Cbeniaris/MagSplit", "main",
                                 "firmware", ["magsplit", "magsplit_dial"],
                                 ["MagSplit", "MagSplit Dial"])
        t = tomllib.loads(tree)["entry"][0]
        self.assertEqual((t["id"], t["reader"], t["records"], t["ref"], t["url"]),
                         ("cbeniaris-magsplit", "qmk", "firmware", "main",
                          "https://github.com/Cbeniaris/MagSplit"))
        rows = tomllib.loads(sources)["entry"]
        self.assertEqual(
            [(r["tree"], r["id"], r["name"], r["source"], r["signal"]) for r in rows],
            [("cbeniaris-magsplit", "magsplit", "MagSplit", "Cbeniaris/MagSplit", "discovery"),
             ("cbeniaris-magsplit", "magsplit_dial", "MagSplit Dial", "Cbeniaris/MagSplit",
              "discovery")])


if __name__ == "__main__":
    unittest.main()
