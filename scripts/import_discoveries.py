#!/usr/bin/env python3
"""Take in the repos the owner called a design, when their QMK record lives in the repo --
backlog #105, step 2.

A `design` ruling in seed/discoveries.toml said "the site should have this", and until now
nothing read it. A repo whose own QMK record sits beside its PCB is the shape Hem was added
in by hand (`81698f3`): one seed/trees.toml entry naming the repo as a tree, and one
seed/sources.toml row per record, the repo as its own source. This writes those rows. The
build does the rest as for any other row: it attributes the board, measures it, and
publishes the design only if the gate passes, so a row here is a candidate, not a page.

THE RECORD ID BECOMES THE SLUG (build_seed.py slugifies `row["id"]`), so the tree's
`records` root is chosen to leave the keyboard's own folder name as the id: after the last
`keyboards/` folder, as in QMK itself, or else above the topmost folder holding a record
file. A record whose id would still be a role and not a name (`firmware/keyboard.json` ->
`firmware`), and a repo whose records sit under different roots, are reported as unfit
and left for a person: guessing a name is the mistake this avoids.

A ZMK SHIELD IN THE REPO is taken in the same way, as a `reader = "zmk"` tree whose
`records` is the folder holding the shields: the shape Temper, Totem and AONAMI were added
in by hand. The shield's own `id` is the record id. A repo with both kinds is read as QMK.

RMK repos, and repos with no record at all, are not taken in: RMK has no reader, and
without a record the build has no key count or split to publish from.

Usage: import_discoveries.py [--dry-run]
`gh` supplies the credential (GH_TOKEN on the VPS), as in discover_repos.py.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import tomllib
from datetime import date
from posixpath import dirname, relpath

from extract_zmk_shields import is_keyboard, yaml_ish

REPO = pathlib.Path(__file__).resolve().parent.parent
TREES = REPO / "seed/trees.toml"
SOURCES = REPO / "seed/sources.toml"
DISCOVERIES = REPO / "seed/discoveries.toml"

RECORD_FILES = ("keyboard.json", "info.json")
# A folder named for what it holds rather than which keyboard it is. As an id it would
# make a slug like `firmware`.
ROLE_NAMES = {".", "firmware", "fw", "qmk", "qmk_firmware", "src", "keyboard", "keyboards",
              "code", "software"}
# A folder named for a revision (`rev_a`, `v2`): the keyboard's name is the folder above.
REVISION = re.compile(r"^(rev|v)[0-9_.a-z]*$", re.I)
# More records than this is a vendored copy of a firmware tree, not one design's.
MAX_RECORDS = 12


class Unfit(Exception):
    """The repo's records do not fit a tree without a person's choice."""


def _name(path):
    return path.rsplit("/", 1)[-1]


def qmk_records(paths):
    """The record folders in a repo's file list: a folder with keyboard.json, or with
    info.json and no record below it (an info.json above records is their shared settings).
    Keymaps are not records."""
    dirs = {}
    for p in paths:
        if _name(p) in RECORD_FILES and "/keymaps/" not in f"/{p}":
            dirs.setdefault(dirname(p) or ".", set()).add(_name(p))
    out = []
    for d, files in dirs.items():
        below = any(o != d and (d == "." or o.startswith(d + "/")) for o in dirs)
        if "keyboard.json" in files or not below:
            out.append(d)
    return sorted(out)


def layout(records, paths=None):
    """`(records root, [record ids])` for one tree, or raise Unfit."""
    if not records:
        raise Unfit("no QMK record")
    if len(records) > MAX_RECORDS:
        raise Unfit(f"{len(records)} records: a copy of a firmware tree, not one design")
    record_dirs = {dirname(p) or "." for p in paths or [] if _name(p) in RECORD_FILES}
    roots, ids = set(), []
    for rec in records:
        parts = rec.split("/")
        if "keyboards" in parts[:-1]:
            cut = len(parts) - 1 - parts[::-1].index("keyboards")
            root, rid = "/".join(parts[:cut + 1]), "/".join(parts[cut + 1:])
        else:
            top = rec
            while dirname(top) and (dirname(top) in record_dirs
                                    or REVISION.match(_name(top))):
                top = dirname(top)
            root = dirname(top) or "."
            rid = rec if root == "." else relpath(rec, root)
        if rid.split("/")[0].lower() in ROLE_NAMES:
            raise Unfit(f"record `{rec}` is named for its role, not the keyboard")
        roots.add(root)
        ids.append(rid)
    if len(roots) > 1:
        raise Unfit(f"records under {len(roots)} different folders: {', '.join(sorted(roots))}")
    return roots.pop(), ids


def zmk_shield_files(paths):
    return [p for p in paths if p.endswith(".zmk.yml")]


def zmk_layout(metas, dts=lambda path: []):
    """`(records root, [record ids], [names])` from `[(path, parsed .zmk.yml)]`, or raise
    Unfit. Only keyboards count, shields and boards, as `extract_zmk_shields.is_keyboard`
    reads them; `dts(path)` gives the devicetree texts beside a board that does not say
    `keys`."""
    roots, ids, names = set(), [], []
    for path, meta in metas:
        board_unsaid = meta.get("type") == "board" and "keys" not in (meta.get("features") or [])
        if not is_keyboard(meta, dts(path) if board_unsaid else []):
            continue
        if not meta.get("id"):
            raise Unfit(f"{meta['type']} `{path}` states no id")
        parts = dirname(path).split("/")
        if meta["type"] == "shield" and "shields" in parts[:-1]:
            cut = len(parts) - 1 - parts[::-1].index("shields")
            roots.add("/".join(parts[:cut + 1]))
        else:
            roots.add(dirname(dirname(path)) or ".")
        ids.append(meta["id"])
        names.append(meta.get("name") or meta["id"])
    if not ids:
        raise Unfit("no ZMK keyboard shield or board")
    if len(ids) > MAX_RECORDS:
        raise Unfit(f"{len(ids)} shields: a copy of a firmware tree, not one design")
    if len(roots) > 1:
        raise Unfit(f"shields under {len(roots)} different folders: {', '.join(sorted(roots))}")
    return roots.pop(), ids, names


def name_for(rid, docs):
    """The keyboard's name: `keyboard_name` from the record's files, nearest first, else
    its folder name (the one above a revision folder)."""
    for doc in docs:
        if isinstance(doc, dict) and str(doc.get("keyboard_name") or "").strip():
            return doc["keyboard_name"].strip()
    parts = rid.split("/")
    while len(parts) > 1 and REVISION.match(parts[-1]):
        parts.pop()
    return parts[-1]


def record_docs(repo, branch, root, rid, paths):
    """The record's keyboard.json and info.json files, its own folder first, then each
    folder above it up to the records root."""
    have, docs, folder = set(paths), [], f"{root}/{rid}" if root != "." else rid
    while True:
        for f in RECORD_FILES:
            p = f"{folder}/{f}"
            if p in have:
                try:
                    docs.append(json.loads(gh_raw(repo, branch, p)))
                except (RuntimeError, ValueError):
                    pass
        if folder == root or "/" not in folder:
            return docs
        folder = dirname(folder)


def _slug(rid):
    return re.sub(r"[^a-z0-9]+", "-", rid.lower()).strip("-")


def clashing(ids_by_repo, existing):
    """Repos whose record ids would slug the same as the corpus's or another new repo's.
    The id becomes the slug, and one slug from two repos merges them into one page."""
    taken = {_slug(i) for i in existing}
    owners = {}
    for repo, ids in ids_by_repo.items():
        for i in ids:
            owners.setdefault(_slug(i), set()).add(repo)
    return {r for slug, repos in owners.items() if len(repos) > 1 or slug in taken for r in repos}


def tree_id(repo):
    return repo.lower().replace("/", "-")


def _q(s):
    return json.dumps(s, ensure_ascii=False)


def rows_for(repo, branch, root, ids, names, today=None, reader="qmk"):
    """`(trees.toml text, sources.toml text)` for one repo."""
    today = (today or date.today()).isoformat()
    tid, url = tree_id(repo), f"https://github.com/{repo}"
    record = "QMK record" if reader == "qmk" else "ZMK shield"
    tree = (f"\n[[entry]]\nid      = {_q(tid)}\nreader  = {_q(reader)}\nurl     = {_q(url)}\n"
            f"ref     = {_q(branch)}\nlocal   = {_q('~/code/' + tid)}\nrecords = {_q(root)}\n"
            f"note    = {_q(f'{today}, taken in by import_discoveries.py (backlog #105 step 2): a moderator ruled the repo a design, and its {record} lives in the repo.')}\n")
    sources = "".join(
        f"\n[[entry]]\ntree     = {_q(tid)}\nid       = {_q(rid)}\nname     = {_q(name)}\n"
        f"source   = {_q(repo)}\n"
        f"path     = false\nstated   = {_q(url)}\nsignal   = \"discovery\"\n"
        f"verdict  = \"confirmed\"\nnote     = {_q(f'{today}: a moderator ruled {repo} a design (seed/discoveries.toml); the record `{root}/{rid}` sits in that repo, so it is its own source.')}\n"
        for rid, name in zip(ids, names))
    return tree, sources


def gh(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[:200])
    return json.loads(out.stdout)


def gh_raw(repo, branch, path):
    out = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github.raw",
                          f"repos/{repo}/contents/{path}?ref={branch}"],
                         capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[:200])
    return out.stdout


def ruled_designs():
    latest = {}
    for r in tomllib.loads(DISCOVERIES.read_text())["entry"]:
        latest[r["repo"].lower()] = r
    return sorted(r["repo"] for r in latest.values() if r["verdict"] == "design")


def known():
    """Repos already a tree or a source, lowercased."""
    found = {e.get("url", "").lower().removeprefix("https://github.com/")
             for e in tomllib.loads(TREES.read_text())["entry"]}
    found |= {e["source"].lower() for e in tomllib.loads(SOURCES.read_text())["entry"]
              if isinstance(e.get("source"), str)}
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    have = known()
    existing = {e["id"] for e in tomllib.loads(SOURCES.read_text())["entry"]}
    found, unfit = {}, []
    for repo in ruled_designs():
        if repo.lower() in have:
            continue
        try:
            branch = gh(f"repos/{repo}")["default_branch"]
            paths = [t["path"] for t in
                     gh(f"repos/{repo}/git/trees/{branch}?recursive=1").get("tree", [])]
            records, reader = qmk_records(paths), "qmk"
            if records:
                root, ids = layout(records, paths)
                names = [name_for(rid, record_docs(repo, branch, root, rid, paths)) for rid in ids]
            elif zmk_shield_files(paths):
                reader = "zmk"
                root, ids, names = zmk_layout(
                    [(p, yaml_ish(gh_raw(repo, branch, p))) for p in zmk_shield_files(paths)],
                    dts=lambda p: [gh_raw(repo, branch, q) for q in paths
                                   if q.endswith(".dts") and dirname(q) == dirname(p)])
            else:
                continue  # RMK or nothing: no reader to publish from
        except (Unfit, RuntimeError) as e:
            unfit.append(f"{repo}: {e}")
            continue
        found[repo] = (branch, root, ids, names, reader)
    clash = clashing({r: f[2] for r, f in found.items()}, existing)
    trees, sources, taken = "", "", []
    for repo, (branch, root, ids, names, reader) in found.items():
        if repo in clash:
            unfit.append(f"{repo}: record id {', '.join(ids)} is another design's too")
            continue
        t, s = rows_for(repo, branch, root, ids, names, reader=reader)
        trees, sources = trees + t, sources + s
        taken.append(f"{repo}: {', '.join(ids)} (under {root})")
    for line in taken:
        print(f"take in {line}")
    for line in unfit:
        print(f"left for a person -- {line}")
    if taken and not args.dry_run:
        with TREES.open("a") as f:
            f.write(trees)
        with SOURCES.open("a") as f:
            f.write(sources)
    print(f"took in {len(taken)} repo(s){' (dry run)' if args.dry_run else ''}, "
          f"{len(unfit)} left for a person")
    return 0


if __name__ == "__main__":
    sys.exit(main())
