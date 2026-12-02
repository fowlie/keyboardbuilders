#!/usr/bin/env python3
"""Measure each design's number row, function row and arrow keys off its firmware.

The rules are `key_rows.py`'s. This finds, for each of a design's firmware records, its
default keymap and the position of every key, and writes one `{slug: true/false}` file
per field for `measured_fields.py`. A slug missing from a file is Unknown.

LAYOUT SIZE (60%, 65%, TKL...) is `key_rows.layout_size`, asked only of a one-piece board
that is not column-staggered: the names belong to the row-staggered (and ortho 40%) world,
and an Atreus is not a 40%.

THUMB KEYS, on splits only, are first what the author states: a QMK layout named
`LAYOUT_split_3x5_3` says three. Only where no record states it does the measured count
(`key_rows.thumb_keys`, which leaves the unclear cases Unknown) stand in.

A DESIGN WITH SEVERAL RECORDS (revisions, or a QMK and a ZMK record) takes the answer
its readable records agree on. Records that disagree leave it Unknown and are printed,
since a revision that gained a row is a fact a person should look at, not average.

Usage: measure_key_rows.py [--qmk ~/code/qmk_firmware] [--zmk ~/code/zmk]
"""
import argparse
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import firmware_records  # noqa: E402
import key_rows  # noqa: E402
import qmk_metadata  # noqa: E402
import trees as tree_registry  # noqa: E402
from attributed_boards import REPO, SCRATCH  # noqa: E402
from build_silhouettes import merged_layouts  # noqa: E402
from zmk_physical_layouts import physical_layouts  # noqa: E402

FIELDS = {"numberRow": "number-row-scan.json", "functionRow": "function-row-scan.json",
          "arrowKeys": "arrow-keys-scan.json", "thumbKeys": "thumb-keys-scan.json",
          "layoutSize": "layout-size-scan.json"}


def qmk_keymap(record_dir, root):
    """The default keymap QMK builds for this record: its own, or an ancestor's."""
    d = record_dir
    while True:
        for name in ("keymap.c", "keymap.json"):
            path = d/"keymaps"/"default"/name
            if path.exists():
                return path
        if d == root or d.parent == d:
            return None
        d = d.parent


def qmk_positions(kb_id, root, macro, count):
    """`(key centres, (width, height))` for the layout `macro` names, if it has `count`
    keys; the extent is the layout's edges in key units."""
    info = {}
    parts = kb_id.split("/")
    for i in range(len(parts)):
        for name in ("info.json", "keyboard.json"):
            path = root.joinpath(*parts[:i + 1])/name
            if path.exists():
                try:
                    info.update(qmk_metadata.load(path))
                except ValueError:
                    pass
    macro = (info.get("layout_aliases") or {}).get(macro, macro)
    layout = merged_layouts(kb_id, root).get(macro)
    if not layout or len(layout["layout"]) != count:
        return None
    keys = [(k["x"], k["y"], k.get("w", 1), k.get("h", 1)) for k in layout["layout"]]
    return [(x + w / 2, y + h / 2) for x, y, w, h in keys], extent(keys)


def extent(keys):
    """`(width, height)` of `(x, y, w, h)` keys, unrotated."""
    return (round(max(x + w for x, _, w, _ in keys) - min(x for x, *_ in keys), 2),
            round(max(y + h for _, y, _, h in keys) - min(y for _, y, *_ in keys), 2))


def read_qmk(kb_id, root):
    path = qmk_keymap(root/kb_id, root)
    if not path:
        return None
    layer = key_rows.qmk_base_layer(path.read_text(errors="ignore"), path.name)
    if not layer:
        return None
    macro, tokens = layer
    taps = [key_rows.qmk_tap(t) for t in tokens]
    plain = [key_rows.qmk_plain(t) for t in tokens]
    pos, size = (qmk_positions(kb_id, root, macro, len(tokens)) if macro else None) or (None, None)
    return taps, plain, pos, key_rows.stated_thumbs(macro), size


def read_zmk(shield, local, upstream):
    where = local/shield["dir"]
    keymaps = sorted(where.glob(f"{shield['id']}.keymap")) or sorted(where.glob("*.keymap")) \
        or sorted(local.glob(f"config/{shield['id']}.keymap"))
    if not keymaps:
        return None
    bindings = key_rows.zmk_base_layer(keymaps[0].read_text(errors="ignore"))
    if not bindings:
        return None
    taps = [key_rows.zmk_tap(b) for b in bindings]
    plain = [key_rows.zmk_plain(b) for b in bindings]
    layout = physical_layouts(where, upstream).get(len(bindings))
    pos = [(k[0] + k[2] / 2, k[1] + k[3] / 2) for k in layout["keys"]] if layout else None
    return taps, plain, pos, None, extent([k[:4] for k in layout["keys"]]) if layout else None


def answers(reading, split, column=False):
    """`{field: value}` from one record's reading; a field it can't answer is absent.
    `statedThumbs` is kept apart from the measured `thumbKeys` so the stated one can win."""
    taps, plain, pos, stated, size = reading
    out = {"arrowKeys": key_rows.arrow_keys(plain)}
    if pos:
        out["numberRow"], out["functionRow"] = key_rows.rows_above(taps, pos)
        if not split and not column and size:
            out["layoutSize"] = key_rows.layout_size(
                out["numberRow"], out["functionRow"], out["arrowKeys"],
                key_rows.numpad_keys(plain), *size)
    if split:
        out["statedThumbs"] = stated
        out["thumbKeys"] = key_rows.thumb_keys(taps, pos) if pos else None
    return {k: v for k, v in out.items() if v is not None}


def agree(readings):
    """`({field: value}, [fields the records disagree on])`."""
    seen = collections.defaultdict(set)
    for r in readings:
        for k, v in r.items():
            seen[k].add(v)
    return ({k: vs.pop() for k, vs in seen.items() if len(vs) == 1},
            sorted(k for k, vs in seen.items() if len(vs) > 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qmk", default=str(pathlib.Path.home()/"code/qmk_firmware"))
    ap.add_argument("--zmk", default=str(pathlib.Path.home()/"code/zmk"))
    args = ap.parse_args()

    reg = tree_registry.load(qmk=args.qmk, zmk=args.zmk)
    records = firmware_records.FirmwareRecords(reg)
    shields = records._shields
    upstream_zmk = next(reg.local(t) for t in reg.ids()
                        if reg.reader(t) == "zmk" and reg.upstream(t))
    designs = json.loads((REPO/"src/main/resources/seed/designs.json").read_text())
    design_trees = json.loads((SCRATCH/"design-trees.json").read_text())

    out = {f: {} for f in FIELDS}
    for d in designs:
        readings = []
        for fw, tree in zip(d.get("firmware") or [], design_trees.get(d["slug"]) or []):
            if tree not in reg:
                continue
            reading = None
            if reg.reader(tree) == "qmk" and reg.root(tree) and fw.get("path"):
                reading = read_qmk(fw["path"], reg.root(tree))
            elif reg.reader(tree) == "zmk" and fw.get("shield"):
                shield = shields.get(tree, {}).get(fw["shield"])
                if shield and shield.get("dir"):
                    reading = read_zmk(shield, reg.local(tree), upstream_zmk)
            if reading:
                readings.append(answers(reading, (d.get("body") or {}).get("kind") == "split",
                                        d.get("stagger") == "column"))
        found, disputed = agree(readings)
        stated = found.pop("statedThumbs", None)
        if stated is not None:
            found["thumbKeys"] = stated
            disputed = [f for f in disputed if f != "thumbKeys"]
        for field, value in found.items():
            out[field][d["slug"]] = value
        if disputed:
            print(f"  {d['slug']}: its records disagree on {', '.join(disputed)}; left Unknown")

    for field, name in FIELDS.items():
        (REPO/"data"/name).write_text(json.dumps(out[field], indent=1, sort_keys=True) + "\n")
        if field in ("thumbKeys", "layoutSize"):
            tally = collections.Counter(out[field].values())
            print(f"  {field:<12} " + ", ".join(f"{n}: {c}" for n, c in sorted(tally.items()))
                  + f"   -> data/{name}")
            continue
        yes = sum(out[field].values())
        print(f"  {field:<12} yes {yes:>4}   no {len(out[field]) - yes:>4}   "
              f"unknown {len(designs) - len(out[field]):>4}   -> data/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
