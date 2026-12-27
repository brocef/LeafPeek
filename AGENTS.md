# LeafPeek — instructions for coding agents

LeafPeek is an open-source Python framework for building read-only analysis tools for MapleStory Classic
World. It works only from pictures of the game's screen. The design is in `docs/design.md`; read it before
changing anything, and keep it up to date when a decision changes.

## Rules that cannot be broken

These come from the game's Terms of Service (design section 2):

- Never read, write or attach to the game process's memory.
- Never send keystrokes, mouse clicks or any other input to the game.
- Never change, add or remove game files, and never read the game's data files while running.
- Never read the game's network traffic or ask the operating system about the game's network connections.

## Tracking work with TCW

This is a TCW project (`.tcw/tcw-config.yaml`). All records live in this repository: the taxonomy in
`docs/taxonomy/`, the capabilities ledger in `docs/capabilities/`, and work items in `docs/work/`. Plan and
track changes as TCW work items, and keep the taxonomy and capabilities up to date as part of each change.
Run `tcw validate` before committing.

## Working here

- Write in plain language in code comments, commit messages and documents.
- Never use the game's own JPEG screenshots to build templates or tests; they lose detail (design section 10).
- Whole recorded frames show other players' names and chat. Keep them out of the repository; only cropped,
  blurred panel areas may be committed (design section 14.5). The README's pictures alone may show the real game, made by
  `tools/readme_pictures.py` with every name and all chat under full black (docs/screenshots/README.md).
- A picture that shows players' names may sit inside the repository's folders only if its name ends in `.untracked.png`.
  Git ignores that ending and a test fails if such a file is tracked; never force one in with `git add -f`. A test that uses
  one gets it through `untracked_picture` in `tests/untracked_pictures.py`, which skips the test where the picture is absent.
  Whole frames still stay in the data folder (design section 14.5).
- The owner reviews each change under `web/library/src/share/` (the share kit) before it is merged (design section 2).
- A person reviews each change to `leafpeek/host/page_link.py`, the overlay's connection with a page in the browser, before it is merged (design section 2).
- A change to what LeafPeek works with (a system, a way pictures arrive, window sizes, full screen, UI Size, or a reader's limits on
  Windows or from a browser) updates `docs/compatibility.md` in the same change, as its "Keeping this current" says.
- When a change needs the owner to record or capture something in the game, add a collection task in `tasks/`
  (docs/recordings.md, "Collection tasks") rather than asking in chat, and watch `tasks/events.jsonl` in the data folder to
  process each result as it arrives, and each report the owner files, whenever the owner plays in development mode
  (docs/recordings.md, "Watching for results" and "Reports").
- LeafPeek's look (colours, type, spacing, corners) lives only in `leafpeek/look/look.json`. After editing it, run
  `python -m leafpeek.look.build`; never edit what that writes (`look.css`, `mark.svg`, `docs/look.md`'s tables, and
  `web/library/look/`) by hand.

## Development

- Use the virtual environment in `.venv/` (set up as CONTRIBUTING.md says; it must be a Python that includes Tk,
  for the label window). Run `.venv/bin/python tools/test.py` after every change (on Windows, `.venv\Scripts\python
  tools\test.py`): the tests in parallel, then the timing tests in one process. `.venv/bin/pytest` alone is the parallel
  pass, the quicker check; add `-n 0` for one process (a debugger, a narrow filter). Never start more than two full runs at once.
- Never add a fixed sleep to a test: wait on an event, a queue or a program's line, and poll only through `tests/waiting.py`
  where nothing can signal (`tests/test_no_fixed_sleeps.py` checks it).
- In a Git worktree the same command tests that worktree's code: the root `conftest.py` puts the tree first on the import path
  and in `PYTHONPATH`, and stops the run (exit code 4) if `leafpeek` still comes from elsewhere (CONTRIBUTING.md, "Running
  the tests").
- In a Git worktree, run the commands that rewrite LeafPeek's own files (`tables update`, `tables icons`, `build-templates`, `minimap-font`,
  `description-font`, and the look's build) from the worktree's top folder with the main tree's Python:
  `<main tree>/.venv/bin/python -m leafpeek <command>`, or `-m leafpeek.look.build`. The main tree's `leafpeek` program refuses
  them there. `tools/learn_pictures.py` and `tools/cut_pointer_hand.py` need `PYTHONPATH=<worktree>` before the main tree's
  Python (CONTRIBUTING.md, "Commands that rewrite LeafPeek's own files").
- On Windows the tests choose their temporary folder themselves (`C:\Temp\leafpeek-tests`, outside the home folder), so no
  setting is needed. No test uses `CTRL_C_EVENT`, `send_signal`, or `os.kill` outside `tests/system_help.py`: a test stops a
  program it started with `stoppable=True` through `Child.ask_to_stop` (on Windows, Ctrl+Break to that program's own group),
  and asks whether a program it started still runs with `tests/system_help.alive`.
- Tests that need the running game, and the project owner at the Mac, are skipped unless `LEAFPEEK_LIVE=1`
  is set (for example `LEAFPEEK_LIVE=1 .venv/bin/pytest tests/platform_contract`). Only run them when the
  project owner says the game is open.
- `tests/conftest.py` refuses any write or deletion in the owner's data folder, and in the home folder outside the repository,
  and fails a test whose threads are still running 5 seconds after it ends (and the whole run for a thread still running, or
  refused, after the last test). A refusal is a defect to fix, not a check to loosen. It covers only what the test process
  itself writes, through Python or `cv2.imwrite`: not programs a test starts, not other C code, not SQLite's `ATTACH`, not
  writes through a folder handle (`os.open` with `dir_fd`), and not changes through a file already open (`fchmod`, `fchown`,
  `futimes`).
- Tests cannot reach the internet: `tests/conftest.py` fails a test that connects to another computer or looks up its name, and https
  from programs that tests start goes to a closed port. Use a small server on `127.0.0.1`.
- After changing a reader, the engine or `tools/reader-packages.json`, see that `tests/test_reader_in_browser.py` ran and was not skipped (`-rs`). Its downloads come once, by `python tools/build_reader.py
  --download-only`. A new version in that list is a dependency: the owner approves it (docs/browser-reader.md).
- Run `.venv/bin/leafpeek check-rules leafpeek/` before committing; it must exit 0.
- After changing anything under `web/`, run `npm test` at the repository's root (Node 24, as `.nvmrc` says), and `npm run
  check:next` when the library's exports or its packages change. Never commit `node_modules/` (CONTRIBUTING.md, "Node, for
  web work").
- The official LeafPeek web app lives only in `official-web-app/` and is no part of the library. Nothing in `leafpeek/`, `web/`,
  `examples/`, `guides/`, `tools/` or `tests/` may use or name it (`tests/test_official_web_app_apart.py`).
- After changing the web app, run `npm test` and `npm run test:full` in that folder; after changing `web/library/`, run `npm run library`
  there first. Only its `shared/sign-in.ts` imports the sign-in library, and merged migration files are never edited.
- Never edit `leafpeek/host/web/app/` by hand. After changing `web/library/`, `web/local-app/` or the root's npm files, run
  `npm run build:app` and commit what it writes; `tests/test_built_app.py` fails until then.
- After each recording, follow `docs/recordings.md`: cut out the key moments, sort them, and delete the rest after the checks there.
- Recordings stay in the data folder (`~/LeafPeekData`, or `LEAFPEEK_DATA`), never in the repository.
  Tests make their own small recordings from generated pictures.
