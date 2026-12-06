# Plan

## Steps

1. **Reading separated from serving in the check.** `leafpeek/tools/browser_check.py`: a `Results` class (the folder, the
   results, `add`), which `Check` uses. Proof: `tests/test_browser_check.py` passes unchanged.
2. **The share.** `leafpeek/tools/browser_share.py` (new): `Share` (server, latest picture, number, run id, arrival time,
   `/`, `/picture`, `/latest`, the local-only checks), and the `browser-share` command; `leafpeek/tools/browser_share.html`
   (new), the page; `leafpeek/cli.py` registers it. Proof: `tests/test_browser_share.py` (new), criteria 1 and 2, written
   first and seen failing.
3. **`SharedInput`** in `leafpeek/tools/browser_share.py`. Proof: tests for criteria 3 and 4 in `tests/test_browser_share.py`.
4. **`browser-check --shared`.** `leafpeek/tools/browser_check.py`: the option, reading from the share with `SharedInput`'s
   client for `--seconds`. Proof: criterion 5 tests in `tests/test_browser_check.py`.
5. **The plugins page moved.** `leafpeek/host/web_page.py` (new, from `examples/web_page.py`), `examples/web_page.py`
   imports it. Proof: `test_the_example_web_page` passes unchanged.
6. **`browser-app`.** `leafpeek/tools/browser_app.py` (new): the host in `<data>/browser-app`, the page, SIGINT and SIGTERM;
   `leafpeek/cli.py` registers it. Proof: criterion 6 tests in `tests/test_browser_share.py`, including a SIGTERM in a
   subprocess with `LEAFPEEK_DATA` set to a temporary folder.
7. **Records and documents.** `docs/capabilities/tools/browser-share/tcw-capability.yaml` (new),
   `docs/capabilities/tools/browser-check/tcw-capability.yaml`, `docs/displays.md`, `README.md`. Proof: `tcw validate`.

## Documentation Sync

CLAUDE.md has no Documentation Sync section; `docs/design.md` is kept up to date: the commands are tools, not a design
decision, but its list of tools (if it names `browser-check`) gains the two new ones.

## Verification the tests cannot do

The page's behaviour in Chrome (no time limit, sending again, retrying, the share surviving restarts, a long share in the
background) is checked in QA with the owner (criterion 7).
