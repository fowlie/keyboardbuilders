#!/usr/bin/env python3
"""Read the repos people added on the site, /designs/add, so a moderator is asked about them.

The site stores `owner/name` and who added it in its database (table `submission`); this
reads each repo ONCE from GitHub -- its description, licence, KiCad boards, the largest
board's switch count, firmware signs -- and keeps that in a state file outside the repo.
`intake_ask.py` turns each into a discovery question, the same yes/no a repo the nightly
search found gets, and a yes is taken in by `import_discoveries.py` the same way.

NO FILTER. `discover_repos.py` drops repos with no board, few switches or a NOISE word,
because it reads thousands nobody chose. A person chose these, so a moderator sees every
one, with whatever could be read. A board that cannot be read is an unknown count, never
a reason to drop the repo.

A REPO GITHUB DOES NOT HAVE is remembered under `missing` and not asked about: nothing
could be read, and a moderator has nothing to rule on.

Usage: intake_submissions.py [--db /var/lib/keyboardbuilders/app.db] [--state FILE]
Prints `read N new submission(s)`; N > 0 is the poll's cue to rebuild the queue.
"""
import argparse
import json
import pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from discover_repos import count_switches, fetch_tree, firmware_hints, gh, hardware_files  # noqa: E402

STATE = pathlib.Path("/var/lib/intake/submitted.json")


def read_submissions(db):
    """`[(repo, login, at)]`, oldest first, from the site's database, READ-ONLY."""
    db = pathlib.Path(db)
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return con.execute("SELECT repo, by_login, at FROM submission ORDER BY at, repo").fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        con.close()


def candidate(meta, paths, switches_of, by, at):
    """The discovery candidate for one repo, as discover_repos.py writes them, plus who added it."""
    pcb = hardware_files(paths)
    switches = None
    if pcb:
        try:
            switches = switches_of(pcb) or None
        except Exception as e:  # noqa: BLE001 -- best effort: an unreadable board is Unknown
            print(f"  {meta['full_name']}: switch count unread: {e}", file=sys.stderr)
    return {
        "full_name": meta["full_name"],
        "description": meta.get("description") or "",
        "stars": meta.get("stargazers_count"),
        "licence": (meta.get("license") or {}).get("spdx_id"),
        "created": (meta.get("created_at") or "")[:10],
        "pcb": pcb,
        "switches": switches,
        "firmware": firmware_hints(paths),
        "submitted_by": by,
        "submitted_at": at,
    }


def update(state, submissions, read):
    """Fold new submissions into the state. `read(repo, by, at)` returns a candidate, or
    raises LookupError for a repo GitHub does not have. Any other failure leaves the repo
    unread, to be tried again at the next poll."""
    candidates = dict(state.get("candidates", {}))
    missing = dict(state.get("missing", {}))
    for repo, by, at in submissions:
        if repo in candidates or repo in missing:
            continue
        try:
            candidates[repo] = read(repo, by, at)
        except LookupError:
            missing[repo] = by
        except RuntimeError as e:
            print(f"  {repo}: not read this time: {e}", file=sys.stderr)
    return {"candidates": candidates, "missing": missing}


def read_repo(repo, by, at):
    try:
        meta = gh(f"repos/{repo}")
    except RuntimeError as e:
        if "Not Found" in str(e):
            raise LookupError(str(e)) from e
        raise
    name = meta["full_name"]
    paths = fetch_tree(name, meta["default_branch"])
    return candidate(meta, paths, lambda pcb: count_switches(name, pcb), by, at)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=pathlib.Path, default=pathlib.Path("/var/lib/keyboardbuilders/app.db"))
    ap.add_argument("--state", type=pathlib.Path, default=STATE)
    args = ap.parse_args()

    before = json.loads(args.state.read_text()) if args.state.exists() else {}
    state = update(before, read_submissions(args.db), read_repo)
    new = (len(state["candidates"]) + len(state["missing"])
           - len(before.get("candidates", {})) - len(before.get("missing", {})))
    if new:
        args.state.parent.mkdir(parents=True, exist_ok=True)
        tmp = args.state.with_name(args.state.name + ".tmp")
        tmp.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
        tmp.replace(args.state)
    print(f"read {new} new submission(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
