import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from extract_zmk_shields import extract  # noqa: E402

META = """file_format: "1"
id: temper
name: Chocofi Temper
type: shield
requires: [pro_micro]
features:
  - keys
siblings:
  - temper_left
  - temper_right
"""

DTSI = """/ {
    default_transform: keymap_transform_0 {
        compatible = "zmk,matrix-transform";
        columns = <10>;
        rows = <4>;
        map = <
            RC(0,0) RC(0,1) RC(0,2)
            RC(1,0) RC(1,1) RC(1,2)
        >;
    };
};
"""


class OutOfTreeShield(unittest.TestCase):
    """A shield in a designer's own repo, not under upstream's app/boards/shields."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tree = pathlib.Path(self.tmp.name)/"temper-zmk-config"
        shield = self.tree/"boards/shields/temper"
        shield.mkdir(parents=True)
        (shield/"temper.zmk.yml").write_text(META)
        (shield/"temper.dtsi").write_text(DTSI)
        self.upstream = pathlib.Path(self.tmp.name)/"zmk"
        self.upstream.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_a_shield_outside_any_upstream_checkout(self):
        [s] = extract(self.tree/"boards/shields", self.tree, self.upstream)
        self.assertEqual(s["id"], "temper")
        self.assertTrue(s["keyboard"])
        self.assertTrue(s["split"])
        self.assertEqual(s["halves"], 2)
        self.assertEqual(s["key_counts"], [6])
        self.assertEqual(s["requires"], ["pro_micro"])

    def test_dir_is_relative_to_the_tree_it_came_from(self):
        [s] = extract(self.tree/"boards/shields", self.tree, self.upstream)
        self.assertEqual(s["dir"], "boards/shields/temper")


BOARD_META = """file_format: "1"
id: transporter
name: Transporter
type: board
arch: riscv
"""

BOARD_DTS = """/ {
    chosen {
        zmk,kscan = &kscan0;
    };
    transform_transporter: keymap_transform_0 {
        compatible = "zmk,matrix-transform";
        columns = <3>;
        rows = <2>;
        map = <
            RC(0,0) RC(0,1) RC(0,2)
            RC(1,0) RC(1,1)
        >;
    };
};
"""


class KeyboardBoard(unittest.TestCase):
    """A ZMK board: the keyboard's own PCB carries the chip, so it is no shield."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tree = pathlib.Path(self.tmp.name)/"transporter-zmk-module"
        self.boards = self.tree/"boards/carrefinho"
        (self.boards/"transporter").mkdir(parents=True)
        (self.boards/"transporter/transporter.zmk.yml").write_text(BOARD_META)
        (self.boards/"transporter/transporter_ch32x035_zmk.dts").write_text(BOARD_DTS)
        self.upstream = pathlib.Path(self.tmp.name)/"zmk"
        self.upstream.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_board_that_sets_its_own_key_scan_is_a_keyboard(self):
        [b] = extract(self.boards, self.tree, self.upstream)
        self.assertEqual((b["id"], b["type"], b["keyboard"]), ("transporter", "board", True))
        self.assertEqual(b["key_counts"], [5])
        self.assertEqual(b["dir"], "boards/carrefinho/transporter")

    def test_a_board_that_says_keys_is_a_keyboard(self):
        (self.boards/"transporter/transporter_ch32x035_zmk.dts").write_text(
            BOARD_DTS.replace("zmk,kscan = &kscan0;", ""))
        (self.boards/"transporter/transporter.zmk.yml").write_text(
            BOARD_META + "features:\n  - keys\n")
        [b] = extract(self.boards, self.tree, self.upstream)
        self.assertTrue(b["keyboard"])

    def test_a_controller_board_is_not_a_keyboard(self):
        mcu = self.boards/"nice_nano"
        mcu.mkdir()
        (mcu/"nice_nano.zmk.yml").write_text('id: nice_nano\nname: nice!nano\ntype: board\n')
        (mcu/"nice_nano.dts").write_text("/ { chosen { zephyr,console = &cdc; }; };\n")
        got = {b["id"]: b["keyboard"] for b in extract(self.boards, self.tree, self.upstream)}
        self.assertEqual(got["nice_nano"], False)


if __name__ == "__main__":
    unittest.main()
