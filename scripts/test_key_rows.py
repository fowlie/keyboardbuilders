"""Tests for key_rows: number row, function row and arrow keys, read off a design's
default keymap and the positions its firmware gives each key."""
import json
import sys
import pathlib
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from key_rows import (arrow_keys, layout_size, numpad_keys, zmk_plain, stated_thumbs, thumb_keys, qmk_base_layer, qmk_plain, qmk_tap, rows_above,  # noqa: E402
                      zmk_base_layer, zmk_plain, zmk_tap)

LETTERS = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./"]


def grid(rows, x0=0.0, stagger=(0, 0.25, 0.75)):
    """`(keys, positions)` for rows of letters, each row one unit lower, row-staggered."""
    keys, pos = [], []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            keys.append(ch if ch.isalpha() else "PUNCT")
            pos.append((x0 + c + stagger[r] + 0.5, r + 1.5))
    return keys, pos


def with_row(keys, pos, y, xs, name="OTHER"):
    return keys + [name] * len(xs), pos + [(x, y) for x in xs]


class Rows(unittest.TestCase):

    def test_three_letter_rows_have_no_number_row(self):
        self.assertEqual((False, False), rows_above(*grid(LETTERS)))

    def test_a_row_above_the_letters_is_a_number_row(self):
        keys, pos = with_row(*grid(LETTERS), 0.5, [c + 0.5 for c in range(10)])
        self.assertEqual((True, False), rows_above(keys, pos))

    def test_half_a_key_of_row_stagger_still_lines_up(self):
        """A TKL's Q sits exactly between 1 and 2 (decent/tkl: x 2.0 against 1.5, 2.5)."""
        keys, pos = with_row(*grid(LETTERS, stagger=(0.5, 0.75, 1.25)), 0.5,
                             [c + 0.5 for c in range(11)])
        self.assertTrue(rows_above(keys, pos)[0])

    def test_a_row_above_the_number_row_is_a_function_row(self):
        keys, pos = with_row(*grid(LETTERS), 0.5, [c + 0.5 for c in range(10)])
        # Grouped in fours with gaps, as F-keys are, so they don't line up key for key.
        keys, pos = with_row(keys, pos, -0.75, [1, 2, 3, 4, 5.5, 6.5, 7.5, 8.5], "F1")
        self.assertEqual((True, True), rows_above(keys, pos))

    def test_a_function_row_a_whole_key_above(self):
        """aek2_usb and gh80_1800 leave a full key's gap: F-keys at y 0.5, digits at 2.5."""
        keys, pos = with_row(*grid(LETTERS), 0.5, [c + 0.5 for c in range(10)])
        keys, pos = with_row(keys, pos, -1.5, [1, 2, 3, 4, 5.5, 6.5, 7.5, 8.5], "F1")
        self.assertEqual((True, True), rows_above(keys, pos))

    def test_f_keys_in_a_column_beside_the_letters_are_not_a_function_row(self):
        """evyd13/mx5160 puts F1-F10 in two columns down the left side."""
        keys, pos = with_row(*grid(LETTERS, x0=2), 0.5, [c + 2.5 for c in range(10)])
        for y in (0.5, 1.5, 2.5, 3.5):
            keys, pos = with_row(keys, pos, y, [0.5, 1.5], "F1")
        self.assertEqual((True, False), rows_above(keys, pos))

    def test_one_stray_key_above_is_not_a_row(self):
        keys, pos = with_row(*grid(LETTERS), 0.5, [9.5])
        self.assertEqual((False, False), rows_above(keys, pos))

    def test_half_covered_is_unknown(self):
        keys, pos = with_row(*grid(LETTERS), 0.5, [0.5, 1.5, 2.5, 3.5, 4.5])
        self.assertEqual((None, None), rows_above(keys, pos))

    def test_a_layout_that_does_not_match_its_keymap_is_unknown(self):
        """gummykey's layout lists each half's keys in turn, its keymap row by row, so
        its Y lands left of Q. Keys out of order on the top row mean the positions are
        not this keymap's."""
        keys, pos = with_row(*grid(LETTERS), 0.5, [c + 0.5 for c in range(10)])
        y, u = keys.index("Y"), keys.index("U")
        pos[y], pos[u] = pos[u], pos[y]
        self.assertEqual((None, None), rows_above(keys, pos))

    def test_a_column_stagger_is_still_in_order(self):
        keys, pos = grid(LETTERS, stagger=(0, 0, 0))
        drop = {"Q": 1.3, "W": 0.3, "P": 0.8}
        pos = [(x, y + drop.get(k, 0)) for k, (x, y) in zip(keys, pos)]
        self.assertEqual((False, False), rows_above(keys, pos))

    def test_no_letter_block_is_unknown(self):
        """A macropad or numpad has no letters to stand a number row above."""
        keys, pos = grid(["QWERTYUIOP", "ASDFG"])
        self.assertEqual((None, None), rows_above(keys, pos))


def split_hands(thumbs_at, letters=LETTERS):
    """A 3x5 split: QWERT/ASDFG/ZXCVB at x 0-4, the right hand at x 7-11, punctuation
    named PUNCT as the keymap reader names it, and thumb keys at the given (dx, dy) from
    each hand's inner bottom corner, mirrored."""
    keys, pos = [], []
    for r, row in enumerate(letters):
        for c, ch in enumerate(row):
            keys.append(ch if ch.isalpha() else "PUNCT")
            pos.append((c + 0.5 + (2 if c >= 5 else 0), r + 0.5))
    for dx, dy in thumbs_at:
        keys += ["OTHER", "OTHER"]
        pos += [(4.5 + dx, 2.5 + dy), (7.5 - dx, 2.5 + dy)]
    return keys, pos


class Thumbs(unittest.TestCase):

    def test_keys_below_the_inner_columns_are_thumb_keys(self):
        self.assertEqual(3, thumb_keys(*split_hands([(-1, 1.2), (0, 1.1), (1, 1.3)])))

    def test_punctuation_belongs_to_the_finger_block(self):
        """The right hand's ; , . / sit under letters and are not thumbs."""
        keys, pos = split_hands([(0, 1.1), (1, 1.3)])
        self.assertEqual(2, thumb_keys(keys, pos))

    def test_an_outer_pinky_column_is_not_a_thumb(self):
        """Corne's Esc and Shift beside the letters have no letter above them."""
        keys, pos = split_hands([(0, 1.1), (1, 1.3)])
        keys += ["OTHER"] * 6
        pos += [(-0.5, y) for y in (0.5, 1.5, 2.5)] + [(12.5, y) for y in (0.5, 1.5, 2.5)]
        self.assertEqual(2, thumb_keys(keys, pos))

    def test_a_key_at_nearly_letter_height_is_unknown(self):
        """elrgo_s and Dilemma: where a thumb key ends and the bottom row begins is a claim
        about how the board is held, which positions cannot settle (ticket 04)."""
        self.assertIsNone(thumb_keys(*split_hands([(0, 0.35), (1, 1.3)])))

    def test_a_key_under_the_outer_fingers_is_unknown(self):
        """A Dactyl's bottom row sits under the ring finger, where no thumb reaches."""
        self.assertIsNone(thumb_keys(*split_hands([(-3, 1.0), (1, 1.3)])))

    def test_hands_that_disagree_are_unknown(self):
        keys, pos = split_hands([(0, 1.1)])
        keys.append("OTHER")
        pos.append((4.5 + 1, 2.5 + 1.3))
        self.assertIsNone(thumb_keys(keys, pos))

    def test_the_layout_name_states_it(self):
        self.assertEqual(3, stated_thumbs("LAYOUT_split_3x5_3"))
        self.assertEqual(4, stated_thumbs("LAYOUT_split_4x6_4"))
        self.assertIsNone(stated_thumbs("LAYOUT"))
        self.assertIsNone(stated_thumbs("LAYOUT_split_5x6_2x3"))


class Arrows(unittest.TestCase):

    def test_all_four_plain_arrows(self):
        self.assertTrue(arrow_keys(["A", "UP", "DOWN", "LEFT", "RIGHT"]))

    def test_three_is_not_dedicated_arrows(self):
        self.assertFalse(arrow_keys(["A", "UP", "DOWN", "LEFT"]))

    def test_an_unreadable_key_makes_it_unknown(self):
        self.assertIsNone(arrow_keys(["A", None, "UP"]))


class LayoutSize(unittest.TestCase):
    """Widths and heights in key units, from boards named for their size (2026-12-02)."""

    def size(self, number=True, function=False, arrows=False, numpad=0, width=15, height=5):
        return layout_size(number, function, arrows, numpad, width, height)

    def test_sixty_has_a_number_row_and_nothing_more(self):
        self.assertEqual("60", self.size())

    def test_sixty_five_adds_arrows_in_a_column_wider(self):
        self.assertEqual("65", self.size(arrows=True, width=16))

    def test_seventy_five_adds_a_function_row_on_the_same_width(self):
        self.assertEqual("75", self.size(function=True, arrows=True, width=16.5, height=6.5))

    def test_tkl_is_the_full_width_without_a_numpad(self):
        self.assertEqual("tkl", self.size(function=True, arrows=True, width=18.25, height=6.5))

    def test_a_numpad_makes_it_ninety_six_or_full_size_by_width(self):
        self.assertEqual("96", self.size(function=True, arrows=True, numpad=17, width=19.5, height=6.5))
        self.assertEqual("100", self.size(function=True, arrows=True, numpad=17, width=22.5, height=6.5))

    def test_forty_is_four_rows_with_no_number_row(self):
        self.assertEqual("40", self.size(number=False, width=12, height=4))

    def test_a_shape_no_size_names_is_unknown(self):
        self.assertIsNone(self.size(arrows=True, width=17, height=8))       # ErgoDone's 8 rows
        self.assertIsNone(self.size(function=True, arrows=True, numpad=17, width=25.75, height=7.5))
        self.assertIsNone(self.size(number=None))

    def test_numpad_keys_in_either_firmware(self):
        self.assertEqual(3, numpad_keys([qmk_plain("KC_P1"), qmk_plain("KC_KP_ENTER"),
                                         zmk_plain(["&kp", "KP_N7"]), qmk_plain("KC_P")]))


class QmkKeymap(unittest.TestCase):

    C = """
    #define HOME_A LGUI_T(KC_A)
    enum layers { _BASE, _NUM };
    enum custom_keycodes { QWERTY = SAFE_RANGE };
    // [_X] = LAYOUT(KC_NO),
    const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
        [_BASE] = LAYOUT_split_3x5_2(
            HOME_A, KC_B, /* KC_C, */ LT(_NUM, KC_SPC), RSFT_T(KC_UP), QWERTY, _______
        ),
        [_NUM] = LAYOUT_split_3x5_2(KC_1, KC_2)
    };
    """

    def test_the_first_layer_with_its_macro(self):
        macro, keys = qmk_base_layer(self.C, "keymap.c")
        self.assertEqual("LAYOUT_split_3x5_2", macro)
        self.assertEqual(6, len(keys))

    def test_defines_resolve_and_a_hold_tap_types_its_tap(self):
        _, keys = qmk_base_layer(self.C, "keymap.c")
        self.assertEqual(["A", "B", "OTHER", "UP", "OTHER", "OTHER"], [qmk_tap(k) for k in keys])

    def test_only_a_plain_key_is_dedicated(self):
        _, keys = qmk_base_layer(self.C, "keymap.c")
        self.assertEqual(["OTHER", "B", "OTHER", "OTHER", "OTHER", "OTHER"],
                         [qmk_plain(k) for k in keys])

    def test_function_like_macros_expand(self):
        text = """
        #define HM(mod, kc) MT(MOD_##mod, kc)
        keymaps[][MATRIX_ROWS][MATRIX_COLS] = { [0] = LAYOUT(HM(LGUI, KC_A), KC_B) };
        """
        _, keys = qmk_base_layer(text, "keymap.c")
        self.assertEqual(["A", "B"], [qmk_tap(k) for k in keys])

    def test_json_keymap(self):
        text = json.dumps({"layout": "LAYOUT", "layers": [["KC_Q", "KC_RGHT"], ["KC_1"]]})
        self.assertEqual(("LAYOUT", ["KC_Q", "KC_RGHT"]), qmk_base_layer(text, "keymap.json"))

    def test_key_names(self):
        self.assertEqual("1", qmk_tap("KC_1"))
        self.assertEqual("F11", qmk_tap("KC_F11"))
        self.assertEqual("RIGHT", qmk_tap("KC_RGHT"))
        self.assertEqual("PUNCT", qmk_tap("KC_SCLN"))
        self.assertEqual("RIGHT", qmk_plain("KC_RIGHT"))
        self.assertEqual("OTHER", qmk_tap("LCTL(KC_UP)"), "a chord is not an arrow key")
        self.assertIsNone(qmk_tap("___BASE_L1___"), "an unresolved macro hides keys")
        self.assertIsNone(qmk_plain("___BASE_L1___"))

    def test_a_wrapper_layout_is_unreadable(self):
        text = "keymaps[][MATRIX_ROWS][MATRIX_COLS] = { [0] = LAYOUT_wrapper(___BASE___) };"
        self.assertIsNone(qmk_base_layer(text, "keymap.c"))


class ZmkKeymap(unittest.TestCase):

    K = """
    #define HRM_A &hrm LGUI A
    / {
        behaviors { hrm: homerow { compatible = "zmk,behavior-hold-tap"; }; };
        keymap {
            compatible = "zmk,keymap";
            base {
                display-name = "Base";
                bindings = <
                    HRM_A &kp N1 &mt LSHIFT UP &kp LS(N2) &trans &mo 1
                >;
            };
            num { bindings = < &kp F1 >; };
        };
    };
    """

    def test_the_first_layer_as_taps(self):
        self.assertEqual(["A", "1", "UP", "OTHER", "OTHER", "OTHER"],
                         [zmk_tap(b) for b in zmk_base_layer(self.K)])

    def test_only_kp_is_dedicated(self):
        self.assertEqual(["OTHER", "1", "OTHER", "OTHER", "OTHER", "OTHER"],
                         [zmk_plain(b) for b in zmk_base_layer(self.K)])

    def test_function_like_macros_expand(self):
        """cradio's home-row mods: `HRML(A, S, D, F)` is four keys."""
        text = """
        #define HRML(k1,k2,k3,k4) &ht LSHFT k1  &ht LALT k2 \\
                                  &ht LCTRL k3  &ht LGUI k4
        / { keymap { compatible = "zmk,keymap";
            base { bindings = < &kp Q HRML(A, S, D, F) &kp G >; }; }; };
        """
        self.assertEqual(["Q", "A", "S", "D", "F", "G"],
                         [zmk_tap(b) for b in zmk_base_layer(text)])

    def test_tap_names(self):
        self.assertEqual("PUNCT", zmk_tap(["&kp", "FSLH"]))
        self.assertEqual("PUNCT", zmk_tap(["&kp", "SEMI"]))
        self.assertEqual("RIGHT", zmk_tap(["&kp", "RIGHT_ARROW"]))
        self.assertEqual("F12", zmk_tap(["&kp", "F12"]))
        self.assertEqual("1", zmk_tap(["&kp", "NUMBER_1"]))


if __name__ == "__main__":
    unittest.main()
