# Plan

## Steps

1. **The views and pages** (criteria 1 to 4, 7).
   - `tests/unopenable.py`: makes pathlib's questions about one folder, and reads in it, raise `PermissionError`, as Python 3.13 does.
   - Tests, each seen failing first: `tests/test_host.py` (the view, also with a real folder without permissions where the system allows it), `tests/test_host_process_server.py` (`G` and views in both orders;
     a page found but not readable), `tests/test_web_page.py` (`/view` and `/plugins/<name>`).
   - `leafpeek/host/host.py`: `page` asks with `stat`, tells and raises; `page_unread` and `page_read` keep the one memory; `_plugin_view` uses a method that answers False for the error.
   - `leafpeek/host/process.py`: `_page` uses the host's memory, and its own goes.
   - `leafpeek/host/web_page.py`: `_own_page` answers 404 for an `OSError` from `page`.
   - Done when these three test files pass.
2. **The start** (criteria 5 to 7).
   - Tests, seen failing first: `tests/test_plugins.py` (`find`: one that cannot be opened, a folder without `plugin.yaml`, a file) and `tests/test_host.py` (development mode).
   - `leafpeek/host/plugins.py`: `find` reads without asking first. `leafpeek/host/host.py`: `_allow_development` asks with `os.path.exists`.
   - Done when both files pass.

## Documentation Sync

- `docs/displays.md` [Public-Display-API]: `own_page`, `host.page()` and the operator's lines.
- `docs/release-notes/upcoming/2026-12-22-on-python-3-13-a-plugin-s-web-folder-that-cannot-be-opened-stops-the-views.md` [User-Visible]: under `## Fixed`.
- `docs/plugins.md` already says that a `plugin.yaml` that cannot be read leaves its plugin out with a line in the log. No other entry fires.

## Verification

- The changed test files with `-n 2`, `check-rules leafpeek/`, `tcw validate`.
- With Python 3.13 only if one with LeafPeek's packages is on this Mac; nothing is installed for it.
