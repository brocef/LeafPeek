# Plan: the Settings page says "Not saved" when the host could not write the file

1. **Tests first**, seen failing: `tests/test_settings.py` and `tests/test_host_settings.py` (criteria 1 and 2),
   `web/library/test/view.test.ts` and `web/library/test/pages/settings.test.tsx` (criteria 3 and 4).
2. **`leafpeek/host/settings.py`**: `File.unsaved`. **`leafpeek/host/host.py`**: the view's `unsaved`, made after the values, so that a
   value just changed never looks saved for one view. `tests/test_host.py` lists the view's keys and gains this one.
3. **`web/library/src/read/view.ts`** and **`web/library/src/pages/Settings.tsx`**: read it and use it.
4. `npm test`, then `npm run build:app`, and commit what it writes in `leafpeek/host/web/app/`.

## Documentation Sync

- `docs/displays.md`: the view's `unsaved`.
- `docs/capabilities/host/settings/description.md`.
- `docs/release-notes/upcoming/`: a note for players, and one for authors of displays.

## Verification

The tests cover every criterion.
