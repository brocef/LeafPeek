# Plugins' data saved in the browser, one page at a time

## What and why
Until now the reader forgets everything when its page closes. This part keeps the plugins' files and settings in the browser's own database (IndexedDB), and sees to it that
two tabs never write over each other. After it, the owner plays with the site for the first time.

## Product changes
- What plugins keep is there after a reload, a closed browser and a new version.
- A second tab says "LeafPeek runs in another tab", with "Use it here".
- The page says when it cannot save, when the limit is near, and when the browser has deleted the data.

## In
- Saving, as the table in section 9 says: when, as one moment, the limit of 200 MB and 2,000 files.
- The Web Lock, and "Use it here".
- Each account's own part, with its name made from the site's random key in the database; the cookie that marks that an account has data here.
- The number of the data's format, and the refusal of newer data. The page then offers waiting or "Start with no data"; "Save my data to a file" comes with child 10.

## Out of scope
The file of everything (child 10); settings with the account (child 11); deleting (child 15); converting a format, which its first change brings; the interface for values and
records (child 18).

## What must hold
The parent's criteria 11, 12 and 13; from 14, that newer data are neither opened nor changed; from 24, that a new version opens the old data.

## Its own spec settles
- What of this is the library's (saving, the lock, the format) and what is the site's (the key, the accounts' parts, the cookie), so that a developer's own page can save too.
- How the browser is killed at any point of a save in a test, and how a single refused file is made.
- What a page shows in the time between child 9 and child 10, when it meets newer data.
- Assumption to test: Chrome keeps cookies when it deletes a site's data because the disk is full.

## Constraints
- The lock is never taken by force. No shipped plugin keeps an SQLite transaction open between two messages; a test fails if one does.
- The migration adds the key once. It is never written to a log. Merged migrations are not edited.
- Tests use made-up data: no player's name and no picture of the game goes into the repository.
- **Then the owner tries it** (QA plan, steps 1 to 3), with an ordinary laptop too. Children 10, 11 and 13 start after that.
- Documents: `official-web-app/docs/design.md`, `docs/displays.md` (saving for a page of one's own), `docs/plugins.md` (when a plugin's files are safe), a release note.

## References
- The parent's spec, `../spec/spec.md`, section 9. The interface of child 8, `../2026-12-22-one-way-for-plugins-to-keep-data/`.
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, "Keeping data in the browser".
