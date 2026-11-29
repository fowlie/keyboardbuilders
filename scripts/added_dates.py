#!/usr/bin/env python3
"""The day each published design was added to the site -> src/main/resources/seed/added.json.

The front page's "Newly added" strip reads it (owner, 2026-11-29).

ADDED MEANS FIRST ON THE SITE, by slug OR by board file. A design keeps the earliest date
its slug, a slug it was renamed from (seed/renames.toml), or any of its board files was
published. Re-slugging is common here -- the Ferris and Dilemma variants in October, clog
and Osprette in November -- and keyed by slug alone each would read as new.

The ledger (data/added-ledger.json) only ever grows: a slug or board seen once keeps its
first date, so a design that drops out for a night and comes back is not new again. It was
backfilled on 2026-11-29 from every committed designs.json and design-boards.json since
2026-08-27, in the old forgejo history and main.
"""
import argparse
import datetime
import json
import pathlib
import tomllib
from zoneinfo import ZoneInfo


def board_keys(boards, slug):
    entry = boards.get(slug) or {}
    return [f"{entry['repo']}\t{p}" for p in entry.get("paths") or []]


def update(ledger, designs, boards, renames, today):
    """Record what is new today in `ledger`, and return {slug: date} for every design."""
    slugs, files = ledger.setdefault("slugs", {}), ledger.setdefault("boards", {})
    was = {r["now"]: r["was"] for r in renames}
    for d in designs:
        slug = d["slug"]
        if slug not in slugs:
            slugs[slug] = slugs.get(was.get(slug), today)
        for key in board_keys(boards, slug):
            files.setdefault(key, today)
    return {d["slug"]: min([slugs[d["slug"]]] + [files[k] for k in board_keys(boards, d["slug"])])
            for d in designs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--designs", default="src/main/resources/seed/designs.json")
    ap.add_argument("--boards", default="data/design-boards.json")
    ap.add_argument("--renames", default="seed/renames.toml")
    ap.add_argument("--ledger", default="data/added-ledger.json")
    ap.add_argument("--out", default="src/main/resources/seed/added.json")
    args = ap.parse_args()

    data = json.loads(pathlib.Path(args.designs).read_text())
    designs = data if isinstance(data, list) else data["designs"]
    boards = json.loads(pathlib.Path(args.boards).read_text())
    renames = tomllib.loads(pathlib.Path(args.renames).read_text()).get("entry", [])
    ledger_path = pathlib.Path(args.ledger)
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    today = datetime.datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat()

    added = update(ledger, designs, boards, renames, today)
    ledger_path.write_text(json.dumps(ledger, indent=1, sort_keys=True) + "\n")
    pathlib.Path(args.out).write_text(json.dumps(added, indent=1, sort_keys=True) + "\n")
    print(f"{sum(1 for v in added.values() if v == today)} of {len(added)} designs added today")


if __name__ == "__main__":
    main()
