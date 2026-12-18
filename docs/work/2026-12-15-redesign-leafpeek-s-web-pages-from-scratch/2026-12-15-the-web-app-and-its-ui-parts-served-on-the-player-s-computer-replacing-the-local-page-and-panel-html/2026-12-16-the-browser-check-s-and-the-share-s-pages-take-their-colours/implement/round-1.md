# Implement round 1

The work is on branch `worktree-agent-af87e37435c515553`, in the worktree `.claude/worktrees/agent-af87e37435c515553`.
Merging it into main is left to whoever moves the item on. It answers no rejection, because this is the first round.

## What was done, step by step

1. **The `/look.css` route** (commit e12cfa95). Each server, `Check` in `browser_check.py` and `Share` in
   `browser_share.py`, now answers `GET /look.css` with `look.text("look.css")` and the type `text/css; charset=utf-8`.
   It reads the file at each request and keeps the `Host` check in front. On the share, the route comes before the
   `/latest` branches, so it needs no `X-LeafPeek` header. `tests/test_look.py`'s `READERS` gained the two tools, and the
   comment above it names them. Nothing else in that file changed. The new tests in both tools' test files are
   `test_the_look_is_served_to_its_own_address` (criteria 1 and 2) and `test_the_look_is_read_at_each_request`
   (criterion 3). All four failed before the route was written.
2. **The pages** (commit 6e61479b). Each page links `/look.css` before its `<style>` element. The rules in that element
   are now the plan's, word for word: the check's page has all eleven and the share's page has its six. The diff touches
   only lines 4-17 of `browser_check.html` and lines 4-12 of `browser_share.html`, all of them between `<title>` and
   `</style>`. Nothing after `</style>` changed. The new tests in each tool's test file are `test_the_page_links_the_look`
   (criterion 4) and `test_the_page_has_no_colour_of_its_own` (criteria 5 and 6). All four failed before the pages were
   changed.
3. **Documents** (commit 970f6485). In `docs/look.md`, lines 6 and 7 now say "reads" and "read" where they said "will
   read". Line 12 now says what draws with the look today: the overlay, the plugins' panels, and these two tools' pages
   through `/look.css`. The generated tables were not touched. The new release note is
   `docs/release-notes/upcoming/2026-12-16-the-browser-check-s-and-the-share-s-pages-take-their-colours.md`, under
   `## Changed`. The plan's table of documentation entries was evaluated again, and only [User-Visible] fires.

## Checked just now

- `.venv/bin/pytest -q` (the whole suite, from the worktree): 4189 passed, 112 skipped.
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors, 0 warnings and 0 unresolved.
- Both servers were started from the worktree on free ports and fetched with curl. On both, `/` answered 200 and links
  `/look.css` once. `/look.css` answered 200 with `text/css; charset=utf-8`, and its body was the same, byte for byte, as
  `leafpeek/look/look.css`. `/look.css/` answered 404. `/look.css` with `Host: evil.example` answered 403. The servers
  were then stopped by their process id.
- The pages were not opened in a browser to look at them. That is left to QA steps 1-4.

## What the plan or spec got wrong

Nothing that changed the design. Two small differences:

- The plan has the test replace `leafpeek.look.text` through `monkeypatch.setattr(leafpeek.look, …)`. The tests instead
  call `monkeypatch.setattr(look, "text", …)` on `from leafpeek import look`. That is the same module object, so the check
  is the same.
- The plan's verification note does not say that a check run outside pytest needs the worktree first on `PYTHONPATH`.
  Without it, a script in a worktree imports the main tree's `leafpeek`, because that is the installed copy. The first
  check by hand did exactly that, and it was run again with `PYTHONPATH` set. The tests are not affected, because the root
  `conftest.py` handles this for them.

## Records

No capability or taxonomy record changed. `capabilities.yaml` declares empty lists, as the spec says.
