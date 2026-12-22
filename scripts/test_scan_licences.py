import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scan_licences import classify  # noqa: E402


class Classify(unittest.TestCase):
    def test_wtfpl_is_named(self):
        # That-Canadian/MiniDox_PCB's LICENSE.txt opens like this. The owner accepted
        # WTFPL on 2026-11-16; before that it read as unclassified and MiniDox deferred.
        body = (b"            DO WHAT THE FUCK YOU WANT TO PUBLIC LICENSE\n"
                b"                    Version 2, December 2004\n\n"
                b" Copyright (C) 2004 Sam Hocevar <sam@hocevar.net>\n")
        self.assertEqual(classify(body)[0], "WTFPL")

    def test_mit_is_still_mit(self):
        body = b"MIT License\n\nPermission is hereby granted, free of charge, to any person"
        self.assertEqual(classify(body)[0], "MIT")


CERN = pathlib.Path(__file__).resolve().parent/"testdata/licences"


class CernVariants(unittest.TestCase):
    """Every CERN-OHL v2 text names all three variants in its preamble, so the variant
    is read from its title and clause 1.1, never from a bare `CERN-OHL-S`. Opening
    lines of 4pplet/eagle_viper_rep, Spaceboards/SpaceboardsHardware and
    carrefinho/transporter."""

    def test_each_variant_reads_as_itself(self):
        for name in ("CERN-OHL-S-2.0", "CERN-OHL-W-2.0", "CERN-OHL-P-2.0"):
            with self.subTest(name):
                body = (CERN/f"{name[:10].lower()}.txt").read_bytes()
                self.assertEqual(classify(body)[0], name)

    def test_a_copyright_line_above_the_title_changes_nothing(self):
        body = b"Copyright (c) 2026 Someone\n\n" + (CERN/"cern-ohl-p.txt").read_bytes()
        self.assertEqual(classify(body)[0], "CERN-OHL-P-2.0")

    def test_a_bare_notice_still_names_its_variant(self):
        self.assertEqual(classify(b"This hardware is licensed under CERN-OHL-W v2.")[0],
                         "CERN-OHL-W-2.0")


if __name__ == "__main__":
    unittest.main()
