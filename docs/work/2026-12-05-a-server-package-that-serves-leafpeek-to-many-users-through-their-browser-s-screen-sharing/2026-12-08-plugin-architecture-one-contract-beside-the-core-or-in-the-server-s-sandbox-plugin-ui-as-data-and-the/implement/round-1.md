# Implement round 1: the design documents, notes on related items, and the web-app child's blocker

The first implement round; there is no earlier rejection to answer. This item's own step changes documents only; the
code is in its three children (A, B and C), which are still open (decision 15).

The work is on branch `worktree-agent-a66c1e8bdf39bf22e`, in the worktree
`.claude/worktrees/agent-a66c1e8bdf39bf22e`, in the commit that adds this round. It is not merged.

## What was done, by plan step

1. **The design document** (`docs/design.md`):
   - Section 2: a new paragraph after "Nothing in LeafPeek can reach back to the game", "The overlay connected to a
     server", with the spec's "Design section 2" text.
   - 12.5: "A plugin may bring its own web page …" is gone. In its place, "A plugin's panel is UI parts": the web app and
     the overlay draw them, no plugin ships HTML, the approval of 2026-12-08 is reversed, and part B removes the pages.
   - 12.5, after "The parts and where they run": "Three ways of deploying", the table from the spec, web-first, and the
     overlay paired with a player's sign-in on a server (part C).
   - 12.8: "for other computers see open question 10" is replaced by "The overlay for a server, and a browser's share":
     the view's `share`, and a window share placed on `GameWindow.frame` only when the picture is the frame's size times
     the scale, within 2 pixels a side (part A).
   - 18, question 10: marked answered, naming this item.
   - 19: a dated entry, "Plugin architecture, spec review (2026-12-08) and review round (2026-12-15)".
2. **The epic's spec** (`../spec/spec.md`):
   - Non-goals: "Plugins that players upload" says it was postponed by the owner on 2026-12-08. The bullet that left out
     the overlay for a server now points to part C.
   - "Plugin pages": a plugin's panel is UI parts drawn by the web app's components, and no plugin page is served. The
     iframe and `Content-Security-Policy` text is gone.
   - Criterion 10 is now "No plugin page is served (part B's criteria)".
   - "Decisions confirmed by the owner": the last bullet's "not affected" now says it was reversed on 2026-12-08. A new
     list holds the owner's decisions 1 to 4, each with its date.
3. **The guides**: `docs/plugins.md` ("On a web page, and for other programs") and `docs/displays.md` ("On a web page")
   each have a short "Plugin pages are going" notice naming this item. Nothing else in them changed.
4. **Notes on related items** (`tcw work comment`, all at 2026-12-15T18:18Z): the web-app child, the UI-parts child, the
   server's held part (part C's needs, points (a) and (b) for part A, and "The token"), the Market Analyzer stub
   (decision 6), and the downloads item. **The blocker was removed:** `tcw work edit <web-app child> --unblocked-by
   <this item>`. `tcw work show` on the web-app child now lists only the shared look and the UI-parts child as blockers.
5. **Checks**, run just now:
   - `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
   - `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
   - `.venv/bin/pytest tests/test_rules.py tests/test_capture_names.py tests/test_cli_openblas.py tests/test_tasks.py`:
     149 passed. The last two are the tests that read documents.
   - The whole suite (`.venv/bin/pytest -x`): 1681 passed, 33 skipped, and `tests/test_minimap.py::test_speed` failed.
     That is a timing test, and the computer was busy with other agents' work. Run again alone,
     `tests/test_minimap.py` passed (75). The test files after it, which `-x` had not run, then passed: 1747 passed,
     13 skipped. This change touches no code, so it cannot have caused that failure.

## Acceptance criteria

1. **Met.** `grep -n "may bring its own web page" docs/design.md` finds nothing. 12.5 names the three ways of
   deploying, the overlay connecting to a server, and this item. Section 2 has the new paragraph. 12.8 talks about the
   frame and `share`. Question 10 is answered, and section 19 has the dated entry.
2. **Met.** The epic spec was read section by section (step 2 above).
3. **Met.** See step 3.
4. **Met.** The children A, B and C exist with the blockers that were set when they were made. The web-app child is no
   longer blocked by this item.
5. **Met.** See step 5. The one failure was a timing test, and it passed when run again.

## Documentation entries

- `docs/design.md` [Design-Decision], `docs/plugins.md` [Public-Plugin-API], and `docs/displays.md` [Public-Display-API]:
  these fire and are done (steps 1 and 3).
- These do not fire now, as the plan says, because nothing a player or plugin author uses has changed yet: README.md (all
  three entries), `examples/`, `examples/web_page.py`, `docs/compatibility.md`, release notes, CONTRIBUTING.md, AGENTS.md,
  `docs/recordings.md`, `docs/game-data.md` and `docs/items.md`.

## What the plan or spec got wrong

- **The epic spec's diagram** under "Where things run" still said "plugin pages in sandboxed iframes". The plan did not
  name this line, but spec criterion 2 says the epic's spec must say no plugin page is served. I followed the spec: the
  line now reads "plugin panels drawn from UI parts".
- **The epic spec's "Parts"** still lists "the plugin pages" under part 4, and criterion 10 for it. I left this alone,
  since the plan does not name it, and criterion 10's new wording already sends that check to part B. A later edit of
  the epic may tidy it.
- **The capability records.** `capabilities.yaml` declares new and changed capabilities and taxonomy entries, but no
  record was written here. That follows the plan ("written by the parts that build each"), and this item builds no
  code. A reviewer who checks the declaration against the ledger will find those entries waiting for parts A to C. This
  differs from the stage's general rule of changing records in the same change.
- **Section 19** had no entries after 2026-12-01, so the new entry is the first of the later reviews, added at the end.

## Records changed

- `docs/design.md`, `docs/plugins.md`, `docs/displays.md`, and the epic's `spec/spec.md`.
- Comments on five items, and the web-app child's `tcw-work-item.yaml` (its blocker removed).
- No taxonomy or capability records (see above).
