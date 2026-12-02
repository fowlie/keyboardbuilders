"""Number row, function row and dedicated arrow keys, read off a design's firmware.

The owner's request, 2026-12-02: a filter and a design-page line for each, and "having
them on a layer doesn't count" -- only a dedicated key or row of keys.

A ROW IS WHERE THE KEYS SIT, NOT WHAT THE KEYMAP PUTS ON THEM. Avalanche's default
keymap puts Esc and F1-F10 on the row above its letters, and reviung53 puts F1-F8
there; both have a number row, whatever the author mapped to it. And evyd13/mx5160 has
F1-F10 on its base layer in two columns down the left side, which is no function row.
So the keymap is read only to find the LETTERS, and the rows are read off the positions
the firmware gives each key: QMK's `keyboard.json` layout, ZMK's physical layout. A ZMK
shield with no physical layout reads Unknown. Its matrix transform names a row and column
per key, but those follow the wiring, not the board: clog's Q is matrix column 4 and its
W column 0, and eek's columns run right to left.

  * a NUMBER ROW is a key directly above the top letter of most letter columns;
  * a FUNCTION ROW is a row of keys above that number row.

A base layer with fewer than MIN_LETTERS letters has no letter block to stand a row
above -- a macropad, a numpad, a steno board -- and reads Unknown, as does a coverage
between the two thresholds below. Unknown, never a guess.

ARROW KEYS ARE READ OFF THE KEYMAP: all four arrows as plain keys on the base layer. A
mod-tap that taps Up is the right Shift doing a second job, not an arrow key. Any key on
the base layer this cannot read (a wrapper macro, an unresolved define) makes the
answer Unknown, since the unreadable key could be an arrow.
"""
import json
import re

MIN_LETTERS = 20
NUMBER_ROW_YES, NUMBER_ROW_NO = 0.6, 0.3     # share of letter columns with a key above
FUNCTION_ROW_YES, FUNCTION_ROW_NO = 6, 2     # keys above the number row

# How far a key may sit from the one below it and still be "directly above": row stagger
# puts a TKL's Q exactly half a key from both 1 and 2.
SAME_COLUMN = 0.6
ROW_ABOVE = (-1.8, -0.4)
# A function row is grouped in fours with gaps, so it is not matched key for key, and
# may sit a whole key above the digits (aek2_usb, gh80_1800).
F_ROW_REACH = 1.0
F_ROW_ABOVE = (-2.6, -0.6)

ARROWS = ("UP", "DOWN", "LEFT", "RIGHT")
TOP_ROWS = ("QWERTYUIOP", "QWFPGJLUY", "QWFPBJLUY")
OTHER = "OTHER"       # a key this reads, which is none of the keys asked about
# The punctuation that shares the letter rows (`; , . / '`), both firmwares' spellings. It
# belongs to the finger block, so a thumb count must not mistake it for a thumb key.
PUNCTUATION = {"SCLN", "SEMICOLON", "SEMI", "COMM", "COMMA", "DOT", "PERIOD", "SLSH",
               "SLASH", "FSLH", "QUOT", "QUOTE", "SQT", "APOS", "APOSTROPHE"}


# -- Rows -----------------------------------------------------------------------------

def _above(pos, i, among, dx, dy):
    x, y = pos[i]
    return [j for j in among
            if abs(pos[j][0] - x) <= dx and dy[0] < pos[j][1] - y < dy[1]]


def rows_above(keys, pos):
    """`(number_row, function_row)`, each True, False or None (Unknown).

    `keys` is each key's tap name (`"A"`, `"1"`, OTHER, None), `pos` its centre in key
    units, y downwards, in the same order."""
    letters = [i for i, k in enumerate(keys) if k and len(k) == 1 and k.isalpha()]
    if len(letters) < MIN_LETTERS or not _in_order(keys, pos):
        return None, None
    is_letter = set(letters)
    others = [j for j in range(len(pos)) if j not in is_letter]
    tops = [i for i in letters if not _above(pos, i, letters, SAME_COLUMN, ROW_ABOVE)]
    number_row = set()
    for i in tops:
        found = _above(pos, i, others, SAME_COLUMN, ROW_ABOVE)
        if found:
            number_row.add(min(found, key=lambda j: abs(pos[j][1] - pos[i][1])))
    share = len([i for i in tops if _above(pos, i, others, SAME_COLUMN, ROW_ABOVE)]) / len(tops)
    if share <= NUMBER_ROW_NO:
        return False, False
    if share < NUMBER_ROW_YES:
        return None, None
    f_row = {j for n in number_row
             for j in _above(pos, n, others, F_ROW_REACH, F_ROW_ABOVE) if j not in number_row}
    if len(f_row) >= FUNCTION_ROW_YES:
        return True, True
    return True, (False if len(f_row) <= FUNCTION_ROW_NO else None)


def _in_order(keys, pos):
    """Does the top letter row run left to right? If not, the positions are not this
    keymap's (gummykey's layout lists each half in turn, its keymap goes row by row).
    Only x is checked: a column stagger puts Q well below E (cradio: 1.8 against 0.5).
    Checked for QWERTY and Colemak, the layouts default keymaps use; any other base
    layer passes unchecked."""
    for run in TOP_ROWS:
        if all(ch in keys for ch in run):
            xs = [pos[keys.index(ch)][0] for ch in run]
            return all(a < b for a, b in zip(xs, xs[1:]))
    return True


# -- Thumb keys -----------------------------------------------------------------------

STATED_THUMBS = re.compile(r"LAYOUT_split_(\d+)x(\d+)_(\d+)")
# Which letters a hand types, for the layouts default keymaps use.
LEFT_HANDS = (("QWERT", set("QWERTASDFGZXCVB")), ("QWFPG", set("QWFPGARSTDZXCVB")),
              ("QWFPB", set("QWFPBARSTGZXCDV")))
THUMB_BELOW = 0.5      # how far under the bottom of the finger block a thumb key sits
AMBIGUOUS_BELOW = 0.2  # closer than THUMB_BELOW but further than this: can't tell


def stated_thumbs(macro):
    """Thumb keys per hand as the author names the layout (`LAYOUT_split_3x5_3`), or None."""
    m = STATED_THUMBS.fullmatch(macro or "")
    return int(m[3]) if m else None


def thumb_keys(keys, pos):
    """Thumb keys per hand on a split, measured, or None (Unknown).

    Ticket 04 found thumb count is partly a claim about how a board is held: a_dux and
    cradio place identical keys and state 2 and 3. So this counts only what is clear --
    keys well below the bottom of the finger block (letters and their punctuation) and
    under the inner half of the hand -- and is Unknown wherever a key sits at an in-between
    height, under the outer fingers, or the two hands disagree. Scored 2026-12-02 against
    the 87 QMK layouts whose own name states the count: 58 right, 4 wrong, 25 Unknown.
    """
    letters = [i for i, k in enumerate(keys) if k and len(k) == 1 and k.isalpha()]
    if len(letters) < MIN_LETTERS or not _in_order(keys, pos):
        return None
    left = next((hand for run, hand in LEFT_HANDS if all(ch in keys for ch in run)), None)
    if left is None:
        return None
    block = set(letters) | {i for i, k in enumerate(keys) if k == "PUNCT"}
    lx = [pos[i][0] for i in letters if keys[i] in left]
    rx = [pos[i][0] for i in letters if keys[i] not in left]
    if not lx or not rx or max(lx) >= min(rx):
        return None
    mid = (max(lx) + min(rx)) / 2
    counts = []
    for is_left in (True, False):
        def on_hand(x):
            return (x < mid) == is_left
        hand = [i for i in block if on_hand(pos[i][0])]
        xs = [pos[i][0] for i in hand]
        inner, outer = (max(xs), min(xs)) if is_left else (min(xs), max(xs))
        count = 0
        for k, (x, y) in enumerate(pos):
            if k in block or not on_hand(x):
                continue
            # The bottom of the finger block above this key: its own column, or the
            # column beside it for a column with no letter (an outer pinky column).
            above = [pos[i][1] for i in hand if abs(pos[i][0] - x) <= 1.1]
            floor = max(above) if above else max(pos[i][1] for i in hand)
            if floor + AMBIGUOUS_BELOW < y <= floor + THUMB_BELOW:
                return None
            if y > floor + THUMB_BELOW:
                if abs(x - inner) > abs(x - outer):
                    return None
                count += 1
        counts.append(count)
    return counts[0] if counts[0] == counts[1] else None


def arrow_keys(plain):
    """True if all four arrows are dedicated keys, None if any key is unreadable."""
    if any(k is None for k in plain):
        return None
    return all(a in plain for a in ARROWS)


NUMPAD = re.compile(r"P[0-9]|P(?:SLS|AST|MNS|PLS|ENT|DOT|CMM|EQL)|KP_\w+")
NUMPAD_YES = 10   # a numpad's 17 keys, less the few a compact board folds onto others


def numpad_keys(plain):
    return sum(k == "NUMPAD" for k in plain)


def layout_size(number_row, function_row, arrows, numpad, width, height):
    """The size a one-piece, row-staggered or ortho board is sold as ("40", "60", "65",
    "75", "tkl", "100"), or None.

    Owner, 2026-12-02: search by 65%, 75%. The names are conventions, so each is pinned to
    the dedicated keys this file already reads plus the layout's width and height in key
    units, fitted against the boards named for their size (`60`, `65`, `75`, `tkl` in the
    name all agree). A shape between two of them, or bigger than full size, is None.
    `width` and `height` are the layout's extent, not its key centres."""
    if number_row is None or function_row is None or arrows is None:
        return None
    if numpad >= NUMPAD_YES:
        if not (number_row and function_row and 6 <= height <= 7.5):
            return None
        # A compact numpad board (about 19 wide) has a name, "96%", the owner never met
        # (2026-12-02); it stays Unknown rather than be called full size.
        return "100" if 21 <= width <= 23 else None
    if numpad:
        return None
    if number_row and function_row and arrows and 6 <= height <= 7:
        return "75" if 15.75 <= width <= 17.25 else "tkl" if 17.75 <= width <= 18.75 else None
    if number_row and not function_row and height <= 5.5:
        if arrows:
            return "65" if 15.75 <= width <= 17.25 else None
        return "60" if 14.75 <= width <= 15.25 else None
    if not number_row and not function_row and height <= 4.25 and 11.5 <= width <= 15.25:
        return "40"
    return None


# -- Shared parsing -------------------------------------------------------------------

def _strip_comments(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)


def _defines(text):
    """`(objects, functions)` from a file's `#define`s: `NAME body`, and `NAME(a, b) body`
    as `(params, body)`. Keymaps name their keys and home-row mods this way."""
    text = re.sub(r"\\\n", " ", text)
    objects, functions = {}, {}
    for name, params, body in re.findall(
            r"^[ \t]*#define[ \t]+(\w+)(\([^)]*\))?[ \t]+(.+?)[ \t]*$", text, re.M):
        if params:
            functions[name] = ([p.strip() for p in params[1:-1].split(",")], body)
        else:
            objects[name] = body
    return objects, functions


def _expand(token, defines, depth=0):
    while token in defines and depth < 8:
        token, depth = defines[token].strip(), depth + 1
    return token


def _expand_calls(text, functions):
    """Replace every call of a function-like macro with its body, arguments substituted."""
    for _ in range(4):
        changed = False
        for name, (params, body) in functions.items():
            out, at = "", 0
            for m in re.finditer(rf"\b{name}\s*\(", text):
                if m.start() < at:
                    continue
                inner = _group(text, m.end() - 1)
                if inner is None:
                    continue
                args = _split_args(inner)
                if len(args) != len(params):
                    continue
                sub = body
                for p, a in zip(params, args):
                    sub = re.sub(rf"\b{re.escape(p)}\b", a, sub)
                out += text[at:m.start()] + re.sub(r"\s*##\s*", "", sub)
                at = m.end() + len(inner) + 1
                changed = True
            text = out + text[at:]
        if not changed:
            break
    return text


def _group(text, open_at, opener="(", closer=")"):
    """The text inside the bracket opening at `text[open_at]`, or None if it never closes."""
    depth = 0
    for i in range(open_at, len(text)):
        if text[i] == opener:
            depth += 1
        elif text[i] == closer:
            depth -= 1
            if depth == 0:
                return text[open_at + 1:i]
    return None


def _split_args(body):
    out, depth, cur = [], 0, ""
    for ch in body:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _name(key):
    """A keycode's own name, in one vocabulary for both firmwares."""
    m = re.fullmatch(r"(?:N|NUMBER_)?([0-9])", key)
    if m:
        return m[1]
    if re.fullmatch(r"F([1-9]|1[0-9]|2[0-4])", key) or re.fullmatch(r"[A-Z]", key):
        return key
    if key in PUNCTUATION:
        return "PUNCT"
    if NUMPAD.fullmatch(key):
        return "NUMPAD"
    return {"UP": "UP", "UP_ARROW": "UP", "UARW": "UP",
            "DOWN": "DOWN", "DOWN_ARROW": "DOWN", "DARW": "DOWN",
            "LEFT": "LEFT", "LEFT_ARROW": "LEFT", "LARW": "LEFT",
            "RIGHT": "RIGHT", "RGHT": "RIGHT", "RIGHT_ARROW": "RIGHT", "RARW": "RIGHT",
            }.get(key, OTHER)


# -- QMK ------------------------------------------------------------------------------

KEYMAPS = re.compile(r"keymaps\s*\[[^\]]*\]\s*\[[^\]]*\]\s*\[[^\]]*\]\s*=\s*\{")
LAYOUT = re.compile(r"(LAYOUT\w*)\s*\(")
# Hold-taps whose last argument is what a tap types: LT(layer, kc), MT(mod, kc), and the
# LSFT_T(kc) family.
QMK_HOLD_TAP = re.compile(r"(?:[A-Z]+_T|MT|LT|LM)\((?:[^,]+,\s*)?(\w+)\)")
# Bare names QMK itself defines, other than keycodes: the transparent and no-op fillers.
QMK_FILLER = re.compile(r"_{3,}|X{3,}")
QMK_KNOWN = re.compile(r"(KC|QK|RGB|UG|RM|BL|BT|MS|AU|MU|OU|CK|HF|SH|DT|EE|DB|AS|CM|"
                       r"MI|MAGIC|NK|GU|AG|CL|LCG|RCG|EC|JS|PB|SQ|TL|PDF|OS|DM)_\w+")


def qmk_base_layer(text, filename):
    """`(layout macro, [token])` for a keymap's first layer, defines expanded, or None."""
    if filename.endswith(".json"):
        keymap = json.loads(text)
        return keymap.get("layout"), list(keymap["layers"][0])
    defines, functions = _defines(text)
    text = _expand_calls(_strip_comments(text), functions)
    m = KEYMAPS.search(text)
    layout = m and LAYOUT.search(text, m.end())
    if not layout or layout[1].endswith("_wrapper"):
        return None
    body = _group(text, layout.end() - 1)
    if body is None:
        return None
    customs = set()
    for enum in re.findall(r"enum\s+\w*\s*\{([^}]*)\}", text):
        customs |= {a.split("=")[0].strip() for a in enum.split(",") if a.strip()}
    keys = []
    for token in _split_args(body):
        token = _expand(token, defines)
        keys.append(OTHER if token in customs else token)
    return layout[1], keys


def qmk_tap(token):
    """What a key types when tapped, as a name, OTHER, or None if this cannot read it."""
    if token == OTHER or QMK_FILLER.fullmatch(token):
        return OTHER
    m = QMK_HOLD_TAP.fullmatch(token)
    if m:
        return qmk_tap(m[1])
    return qmk_plain(token)


def qmk_plain(token):
    """A key's name if the key does only that, OTHER if it does something else."""
    if token == OTHER or QMK_FILLER.fullmatch(token):
        return OTHER
    if re.fullmatch(r"\w+\(.*\)", token, re.S):
        return OTHER
    if token.startswith("KC_"):
        return _name(token[3:])
    if QMK_KNOWN.fullmatch(token):
        return OTHER
    return None


# -- ZMK ------------------------------------------------------------------------------

ZMK_KEYMAP = re.compile(r'compatible\s*=\s*"zmk,keymap"\s*;')
BINDINGS = re.compile(r"bindings\s*=\s*<(.*?)>\s*;", re.S)


def zmk_base_layer(text):
    """The first layer's bindings, each as its tokens (`["&kp", "N1"]`), or None."""
    defines, functions = _defines(text)
    text = _expand_calls(_strip_comments(text), functions)
    m = ZMK_KEYMAP.search(text)
    b = m and BINDINGS.search(text, m.end())
    if not b:
        return None
    body = b[1]
    for _ in range(4):  # a define may expand to another
        body = re.sub(r"\b[A-Z_][A-Z0-9_]*\b",
                      lambda t: defines[t[0]] if t[0] in defines and "&" in defines[t[0]]
                      else t[0], body)
    return [part.split() for part in re.split(r"(?=&)", body) if part.strip()]


def zmk_tap(binding):
    """What a binding types when tapped: `&kp X`, or a hold-tap's last parameter."""
    if binding[0] == "&kp" and len(binding) == 2:
        return zmk_plain(binding)
    if len(binding) == 3 and binding[0] not in ("&bt", "&out", "&rgb_ug", "&ext_power"):
        return _name(binding[2]) if "(" not in binding[2] else OTHER
    return OTHER


def zmk_plain(binding):
    if binding[0] == "&kp" and len(binding) == 2 and "(" not in binding[1]:
        return _name(binding[1])
    return OTHER
