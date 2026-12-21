-- A GitHub repo someone signed in asked the site to add (2026-12-21). The app writes it;
-- the intake bot reads it (scripts/intake_submissions.py) and asks a moderator.
-- `repo` is `owner/name`, lowercased, so one repo is one row whatever its spelling.
CREATE TABLE submission (
    repo     TEXT PRIMARY KEY,
    by_login TEXT NOT NULL,
    at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ'))
);
