---
verdict: rejected
judges: 2
---

# Review round 1

Reviewed by a subagent that did not write the code, read-only. It read the code and the tests on branch `web-app-child3` at
`728b1dad` (`main..HEAD`), against the spec, the plan and implement round 1. A separate adversarial review covers
`web_page.py`'s path handling and security headers in depth, so this round goes through the criteria one by one.

## Checks, run just now in the worktree

- `.venv/bin/pytest -q` (the main checkout's environment, run from the worktree): 4350 passed, 112 skipped, exit 0.
- `npm test` at the root: the library's 28 files, 388 tests passed; the local app's 2 files, 6 tests passed; exit 0.
- `npm run check:next`: exit 0; `/` prerendered as static content.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `git status` was clean before and after the checks, so nothing the checks ran rewrote the committed build.

## Criteria

| # | Verdict | Evidence |
|---|---|---|
| C1 | met | `test_the_app_is_served_with_no_node`: a `node` and `npm` that write a file sit first on `PATH`; `/` is the built `index.html`, every `src`/`href` answers 200, and no file is written. |
| C2 | met | `test_only_a_plugin_s_own_page_is_served`: `PAGE` is gone; `/plugins/own%20page` answers its page with `sandbox allow-scripts`; `plain`, `nobody`, a bad escape and `%ff` are 404; `host.page("plain") == PANEL`. |
| C3 | met | `test_nothing_else_names_a_file` sends the five paths raw over a socket (all 404), a wrong `Host` (403) and a `POST` with no `Origin` (403). |
| C4 | met | `tests/test_host_process.py` is not in the change and passes. |
| C5 | met | `test_the_local_web_app_serves_the_look_s_three_files` (`tests/test_ui_parts_host.py`): body is `look.text(name)` in UTF-8, with the three types. |
| C6 | met | `test_every_app_file_has_the_policy_and_the_page_nothing_inline`: `/` and every listed file carry `web_page.CSP`, word for word; no inline script, `<style>` or `style=`. The built `index.html` was read too. |
| C7 | met | `test_the_list_of_the_build_is_read_on_every_request`: removed, put back, not JSON, `null`, `{"outputs": null}`, a deleted asset; plus a list with no `index.html` and a listed path that climbs out. |
| C8 | met | `test_a_look_change_needs_no_node_and_no_rebuild`: copy of the package, colour changed, the look built with `PATH` holding only an empty folder; `host/web/app/` is the same byte for byte, and a server started from the copy serves the new colour. |
| C9 | met | `test_a_build_older_than_its_sources_fails_naming_the_command` covers all seven failing cases, plus a changed rules file; the `\r\n`, untracked-file and `look.css` cases pass. The copies are Git repositories in `tmp_path`. |
| C10 | met | The `host/web_page.py` entry is removed from `ALLOWED` in `tests/test_look.py`; `tests/test_web_library.py:70` searches `web/local-app/`. Both pass. |
| C11 | met | `test_the_build_is_at_most_600_kb` (the build is 357,092 bytes); `test_the_package_takes_every_file_of_the_build` checks the globs in `pyproject.toml`. |
| C12 | met | `app.test.tsx`: accessible names "…, On/Off/Problem", tooltips, `lp-state-on` (filled), `lp-state-off` (ring, `styles.css`) and ✕ in the bad tone. |
| C13 | met | Web side: `plugin-page.test.tsx` checks the two messages. Python side: `test_run_and_show_on_game_reach_the_plugin_s_file` finds `started: false` and `shown: false` in the file. |
| C14 | met | `plugin-page.test.tsx` "old rows": one card with no heading, `lp-mono` rows with `white-space: pre` and spaces kept, and Reset sends `click`. |
| C15 | met | "51–100 of 1,240"; Later sends offset 100; a paged header has no sort button and the order does not change; an unpaged sort holds through a new view. |
| C16 | met | A row with detail opens and stays open (`aria-expanded`) through a new view. |
| C17 | met | The input sends on Enter and on its button; the Hats chip sends `click` with `hats`. |
| C18 | met | `settings.test.tsx` checks every case the criterion names, with a fake clock for "Not saved". `test_each_kind_of_setting_the_form_sends_reaches_its_file` covers the integer, number, boolean, text and `font_set` cases, and the 400 for `capture_delay` 99. |
| C19 | met | `sentence.test.tsx` covers every row of the table, the three `per_second` forms, recovery, `lost`/`reconnecting` with no look, and a real `PollingConnection` over a fake `fetch` (refusing, held 3 s, waiting, stopped as the page opens). `test_what_the_server_gives_in_each_connection_state` is the Python half. `web/local-app/test/look.test.ts` covers the fallback to `readLook({})` after 3 failed fetches, then the real look, and `main.tsx` uses that function. The shared case file passes on both sides. |
| C20 | met | `overview.test.tsx`: seven lines in order, only the status bar ✓, no `nonsense`; also the card rules, Off with Run, and a problem first. |
| C21 | met (as narrowed) | `keyboard.test.tsx`: Tab follows document order over every control of `every-part.json`; the focus rule is in `styles.css` and the 2px sizes in `look.css`; toned elements have a mark. The ring as drawn is QA's, as the spec's narrowing says. |
| C22 | met | `app.test.tsx` "banners": notices and a problem with the real look's marks (`!`, ✕); with no marks, the words are still shown. |
| C23 | met | `own-page.test.tsx`: `sandbox` is exactly `allow-scripts`, the `src` is encoded, the entry is posted on `ready` and on each new view, and a click is taken only from its own frame. |
| C24 | met | `connection.test.ts`: 200 and 204 are taken, 300 is not, and a 400 gives its body. |
| C25 | met | `app.test.tsx`: `{}`, `[]` and every key wrong all draw the shell; `#/plugin/nobody` shows the line and a link to the Overview. `routes.test.ts`: unknown hashes give the Overview. |
| C26 | met | `web/next-check/app/shell.tsx` draws `App` over a fixed connection; `npm run check:next` passed. |
| C27 | met | All five checks passed, as listed above. |
| C28 | met | `test_many_rows_fills_the_drawing_to_just_under_every_limit` checks against the imported `MOST_*` constants: 1,499 entries, 19,664 letters, 3,963 points, 198 ids. `test_many_rows_is_drawn_with_no_problem` checks it through the fake host. |
| C29 | met | `tests/web_cases/answers.json` holds the five cases and is read in place by `tests/test_web_answers.py` and `web/library/test/answers.test.ts`. |
| C30 | met | Two Python tests compare `core-declarations.json` with `host.view()` and `kill-counter.json` with the panel the plugin draws. |

## Records

- `tools/plugins-web-page`: the description matches the code. The sidebar shows states, a line gives the connection's
  state, the page recovers, the Overview shows "what LeafPeek reads", a plugin page is drawn from its parts and its own
  page sits in a framed card, Run and Show on game work, Settings is there, and playing needs no Node. The new `web-app`
  Subject resolves.
- `host/settings`: "every setting … text included, under Settings … written to the same file, … 'Saved' once LeafPeek has
  taken it, or why it was refused" matches `Settings.tsx`. "Saved" waits for the view; the spec accepts that it shows
  even when the file could not be written.
- Taxonomy `web-app`: new, related to `web-library` and `host`, and describes `web/local-app/` and its build correctly.

## Findings (none block)

1. **Checks in a real browser were not run.** The plan's step 9 asked implement to open the app in Chrome and Safari, read
   the console for policy reports, time the view at the limits, and run `examples/web_page.py`. None of these were done.
   - The spec's one **(assumption)**, that React's styles work under `style-src 'self'`, is therefore still unchecked.
   - The timing cannot change the code. The plan slows polling only for a view over 500 KB, and the measured view is
     196,840 bytes.
   - These are QA steps 1, 8, 9 and 12, and none is an acceptance criterion.
2. **The "Saved" status after a failed file write** is the case the spec leaves to the orchestrator ("For the
   orchestrator", question 1). It is unchanged and still open.
3. **A narrow edge for the adversarial review.** In `leafpeek/host/web_page.py:112`, `_own_page` reads `page.read_bytes()`
   with no `OSError` guard. `Host.page` (`host.py:292-295`) checks that the file exists on every call, so this fails only
   when `web/index.html` is removed, or cannot be read, between that check and the read. The handler would then raise.
   `_app_file` guards the same kind of read. This round leaves it to the review that is covering `web_page.py`.

## The adversarial code review

A second read-only reviewer (`adversarial-code-reviewer`) went through `main..HEAD` at `728b1dad`. It found the serving code
sound: no path leaves the app folder, the headers match the spec, the own-page frame is confined, `readView` never throws,
and the freshness test cannot pass on a stale build. It ended NOT DONE. The orchestrator checked each finding in the code.

### Accepted, to fix in implement round 2

1. **A plugin page keeps the last plugin's state** (`web/library/src/pages/App.tsx:58`). `PluginPage` has no `key`, so moving
   from plugin A to plugin B reuses A's parts: typed text, folded sections, a table's sort and open rows, and `OwnPage`'s
   `ready` flag. Typing in A's search box and opening B sends A's text as B's. Confirmed: line 58 has no `key`, while
   Settings uses `<Form key={owner}>`. Fix: `key={plugin.name}`, and a test that switches between two plugins.
2. **`many_rows` is far from the worst case.** The spec ("The test plugin with every part") wants the view near 992,352 bytes;
   it measured 196,840, because ids are short and numbers small. The slower polling (over 500 KB) can then never switch on.
   Decided below.
3. **"-0" in an integer field says "Not saved"** (`Settings.tsx:52,72`, `allowed.ts:7`). `check()` turns `-0` into `0`.
4. **A focused field misses an outside change** (`Settings.tsx:102-110`). Leaving a field with nothing typed shows the current
   value.
5. **`view.declarations[owner]` reads built-in names** (`Settings.tsx:187`). A plugin named `constructor` in a view without
   `declarations` crashes the page, which C25 promises not to do. Use `Object.hasOwn`, and add the case to the test.
6. **`_plain` lets a listed path name a drive or a stream on Windows** (`web_page.py:42-44`). Also refuse `:`, and check the
   resolved path is inside the app folder.
7. **A Finder `.DS_Store` fails the freshness and size tests** (`tests/test_built_app.py:64-67`). The outputs ignore
   `.DS_Store` and `Thumbs.db`.
8. **`_own_page` does not catch `OSError`** (`web_page.py:104-112`). Older than this change, but both reviewers found it and the
   file is changed here: answer 404 as `_app_file` does.

### Decisions on the open questions

- **The worst-case view and the slower polling (finding 2).** `many_rows` is brought to at least 900,000 bytes of view text,
  with ids at their longest and numbers at their widest, as the spec says. The slower polling is no longer left to a
  measurement that may not happen: `PollingConnection` asks every 1,000 ms instead of 200 while the last view's text is over
  300,000 bytes, with a web test. Reason: jsdom took a median of 160 ms for the 197 KB view; Chrome is usually several times
  faster, so 100 ms falls somewhere above 300 KB, and normal views are a few KB, so players see no change. Implement times
  the near-worst view in jsdom, and in headless Chromium if Playwright and a Chromium are already installed, and writes both
  in round 2. The check in a real Chrome stays a QA step.
- **"Saved" after a failed file write** ("For the orchestrator", question 1). Not fixed here: the view would have to name unsaved
  values, which is child 2's area. Filed as its own item; the notice beside the field already says the file was not written.

## Decision

Rejected. Every criterion was met as this round's first reviewer read them, but the adversarial review's finding 1 breaks
every plugin page after the first one opened, and findings 2 to 8 are small and in the files this change touches. Back to
implement for round 2.
