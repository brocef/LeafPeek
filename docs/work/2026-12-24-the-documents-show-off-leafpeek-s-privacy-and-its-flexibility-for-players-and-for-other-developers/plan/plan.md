# Plan

1. **Try the examples** in a scratch folder, with recordings and made pictures: the Python program, the plugin, the page of one's own, the program in Node, the display. Done when each prints or shows a value that it read.
2. **`docs/bundled-plugins.md`:** move the README's text about the Progression Tracker and the Market Analyzer there. Done when the text is the same but for its headings and links.
3. **`docs/privacy.md`:** each claim only after its place in the code, a test or the notice was found.
4. **`docs/for-developers.md`:** with the examples from step 1, word for word.
5. **`README.md`:** the two new sections, the shorter features, the ways to run it, the links to the new pages.
6. **The first lines** of `docs/plugins.md`, `docs/displays.md`, `docs/browser-reader.md`, `CONTRIBUTING.md` and `official-web-app/README.md`, where they hide what the page is good for or contradict the new pages.
7. **Check:** links and anchors by a script; the examples in the page against those that ran.
8. **The implement round,** with the list of claims.

## Documentation Sync

- `README.md` [Public-API]: step 5.
- None of the others fires: no command, Python name, display, plugin interface, design decision, workflow or table changes.
- No release note: `docs/release-notes/upcoming/README.md` asks for one when a player or a plugin author would notice a change in LeafPeek itself.

## Verification

- `pytest` on the tests that read documents: `test_version.py`, `test_python_version.py`, `test_official_web_app_apart.py`, `test_look.py`, `test_ui_parts_host.py`, `test_build_reader.py`, `test_processes.py`, `test_host_process_less.py`.
- `python -m leafpeek check-rules leafpeek/`, `tcw validate`.
- By reading: acceptance criteria 1, 3, 4 and 6.

## Added 2026-12-24: pictures in the README

9. **`tools/readme_pictures.py`,** with a small addition to `tools/browser_reading/chromium.py` (`more` options for the browser), `docs/screenshots/README.md`, and `tests/test_readme_pictures.py`. Done when trial pictures are right and the test was seen failing.
10. **Wait** until the orchestrator says that `main` has the Overview's card, and merge `main`.
11. **Make the pictures,** look at each, and put them into `README.md`. Give the banner its full address too.
12. **A second implement round.**

13. **"Where each part runs"** in `README.md`, the beginning of `docs/displays.md`, sections 1.1 and 12.5 of `docs/design.md`, and `official-web-app/README.md`. Search all documents for "web server", "browser tab" and "not open yet". A third implement round.
