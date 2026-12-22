# Plan: item icons, fetched when first shown

**Order.** Nothing waits for other work: `part-tone`, which changed `Table.tsx`, `styles.css`, the built app and `overlay_layout.py`, is merged
(2026-12-22). Steps 1 to 7 are the web page and are merged together, since the setting means nothing before
step 6. Steps 8 to 10 are the overlay.

**Where the code comes from.** Branch `item-pictures` holds steps 1 to 3 of the earlier plan. Take files with `git show item-pictures:<path>`; never merge or
cherry-pick commit fdc5ef1d, which holds `item-icons.zip`.

| From `item-pictures` | |
|---|---|
| Stays | `item` in `host/ui_parts.py` and the kit, with their tests and shared cases; the term `item-icon` |
| Changes | `tables/icons.py` (only `find`, from the small table); `leafpeek tables icons` (writes that table); the page's address; the documents |
| Goes | `item-icons.zip`, `Pack`, `webp`, everything that writes WebP, `tables/*.zip` in `pyproject.toml` |

`web-controls` also changes `web_page.py`, `run.py`, `browser_app.py`, `settings.yaml` and `Settings.tsx`. Whichever is merged second builds the app again.

## 1. Tests cannot reach the internet

- **Change** `tests/conftest.py`: `_audit` refuses `socket.getaddrinfo` and `socket.connect` for any address but this computer's own (UDP `connect` allowed);
  `pytest_configure` sets `https_proxy` and `HTTPS_PROXY` to `http://127.0.0.1:9` for programs the tests start.
- **Change** `tests/test_conftest.py`.

Done when criterion 14 passes. First, since every later step relies on it.

## 2. Shared names

- **New** `leafpeek/tables/icons.py`: `find(item: int | str) -> int | None`.
- **New** `leafpeek/tools/item_icons.py`: clones the repository without file contents (`--depth 1 --filter=blob:none --no-checkout`), reads `git ls-tree`, compares
  hashes, writes the table beside its place and moves it in. `--from FOLDER` reads a copy already there.
- **Change** `leafpeek/tools/tables.py` (the action `icons`; its text on fetching), `leafpeek/own_tree.py`, `tests/test_own_tree.py`.
- **New** `leafpeek/tables/shared-icons.json`, from one run; `tests/test_item_icons.py`.

`pyproject.toml` already ships `tables/*.json`. Done when criterion 4 passes and the table has 56 names (for the repository of 2026-12-17).

## 3. The host's check, the view's `item` and the kit

- **Change** `leafpeek/host/ui_parts.py`, `leafpeek/ui_parts.py`: as on `item-pictures`.
- **Change** `tests/ui_parts/valid.json`, `refused.json`, `display.json`, `tests/test_ui_parts_host.py`, `test_ui_parts_display.py`, `test_ui_parts_kit.py`. The case of a given
  `item` stays in `test_ui_parts_display.py` until step 6, since the web reader must pass every case in `display.json`.

Done when criteria 2 and 3 and the Python half of 17 pass.

## 4. Fetching and keeping

- **New** `leafpeek/host/item_icons.py`, `ItemIcons(folder, …)`: `want(ids)`, `versions(ids)`, `png(id, version)`, `pixels(id)`, `turn(on)`, `close()`. The first three look
  only in memory. The queue and the pauses use one `Condition`. The clock and the address can be given, for tests.
- **New** `tests/icon_server.py`, a server on this computer whose answers the test holds back with events, and a clock the test moves;
  `tests/test_item_icons_fetching.py`.

Done when criteria 7 to 12 pass. The riskiest step, and still connected to nothing.

## 5. The host, the page's server and the two commands

- **Change** `leafpeek/host/host.py`: the argument `icons`; `icons` in the view, from the IDs each drawing holds (gathered once, when it is checked); the message
  `icons`; the setting left out without `ItemIcons`, and followed when it changes; `close` in `stop`, without waiting for a download.
- **Change** `leafpeek/host/plugins.py`: a `Drawing` holds the IDs of its items.
- **Change** `leafpeek/host/settings.yaml`: `item_icons`.
- **Change** `leafpeek/host/web_page.py`: `/item-icons/<ID>-<hash>.png`.
- **Change** `leafpeek/tools/run.py`, `leafpeek/tools/browser_app.py`: make `ItemIcons` on `<data folder>/item-icons`.
- **New** `tests/test_item_icons_host.py`; **change** `tests/test_host.py`, `test_host_settings.py`, `test_settings.py`, `test_host_process.py`.

Done when criteria 6, 16 and 18, and the Python halves of 5 and 13, pass.

## 6. The web library

- **Change** `web/library/src/read/types.ts`, `values.ts`, `view.ts`: `item` and `icons`.
- **New** `web/library/src/parts/icons.tsx`: the context with the view's `icons`, which gathers the missing IDs of one drawing into one message, sends each once, and
  again after the connection was lost or `icons` was `null`.
- **New** `web/library/src/parts/ItemIcon.tsx`: the place, and the `img` once there is a hash.
- **Change** `parts/Table.tsx` (the place stands before the value, so `Value.tsx` stays), `parts/Section.tsx` (a folded section asks for nothing), `pages/App.tsx` (gives the context), `pages/Settings.tsx` (the credit), `styles.css`, `index.ts`.
- **Change** `web/library/test/pages/core-declarations.json`: `item_icons`, so that the Settings page is tested with it. Its Python check compares it with a
  host without icons (`tests/test_web_page.py`), which must then get one.
- **Change** `tests/ui_parts/display.json` (the case moved here), `web/library/test/read.test.ts`, `test/view.test.ts`, `test/parts/table.test.tsx`, and the Settings page's test
  in `test/pages/`.
- Run `npm test`, then `npm run build:app`, and commit `leafpeek/host/web/app/`.

Done when criterion 15 and the web halves of 5, 13 and 17 pass, and `tests/test_built_app.py` passes.

## 7. The test plugin

- **New** `tests/plugins/item_table/main.py`, `plugin.yaml`: known items, "Leaf", "Not read", a row that can be clicked, and a second table.

Done when the page in a browser without a window, served by a host whose icons come from a server on this computer, shows them with no row moving.

**The web page can be merged here,** with its documents.

## 8. The shape and the canvases (the canvases are for the owner's review)

1. **Change** `leafpeek/overlay.py` (`Picture`), `tests/test_overlay.py` (a plugin that yields one gets the error of an unknown shape, as
   `leafpeek/plugin.py` already gives).
2. A commit of its own: `leafpeek/platform/mac/overlay.py`, `tests/test_mac_overlay.py`.
3. A commit of its own: `leafpeek/platform/win/drawing.py`, `tests/test_win_drawing.py`.

Nothing makes a `Picture` yet. Done when criteria 20 and 21 pass and `leafpeek check-rules leafpeek/` exits 0. Name both commits at the top of the report.

## 9. The overlay's layout (after step 8)

- **Change** `leafpeek/host/overlay_layout.py`: the place in every cell of a column with an item, counted in the widths and the row's height; the icon before the marks.
- **Change** `leafpeek/host/screen.py`: gives the layout the view's `icons` and the pixels, and sends the missing IDs of the rows drawn, each at most once a minute.
- **Change** `leafpeek/tools/run.py` (gives `Screen` the pixels), `leafpeek/devtools/canvas_sample.py` (a generated `Picture`).
- **New** `tests/test_item_icons_overlay.py`; **change** `tests/test_item_icons_host.py`.

Done when criterion 19 passes and today's tests are unchanged.

## 10. Look at it

The test plugin's card, drawn in memory on the Mac with real icons kept from the earlier work, at 1x and 2x, on a dark and a light ground, with icons on their way,
there, and off.

## Documentation Sync

- `docs/design.md` [Design-Decision]: sections 2 and 11 word for word as in the spec; 12.5 (the message, `icons`, `ItemIcons`, the setting); section 18's note on the licence.
- `README.md` [Public-API], [Public-CLI-API]: "What LeafPeek contacts", the credit, `leafpeek tables icons`, where icons are kept.
- `docs/displays.md` [Public-Display-API]: `item`, `icons`, the message, the address, and what a server must do.
- `docs/plugins.md` [Public-Plugin-API]: `item`, and which icon shows.
- `docs/game-data.md` [Game-Tables]: `shared-icons.json`, its command, the address icons come from, the credit, and line 140.
- `CONTRIBUTING.md` [Development-Workflow]: `tables icons` among the commands that rewrite LeafPeek's files; tests cannot reach the internet.
- `AGENTS.md` [Agent-Rules]: the same two lines. The orchestrator or the owner writes them, not the builder.
- `docs/look.md`: the icon's sizes, which are not in `look.json`: the web page's with step 6, the overlay's with step 9.
- `docs/release-notes/upcoming/2026-12-16-item-pictures-….md` [User-Visible]: "New", with what OSMS can see, and "For plugin authors".
- The capabilities and the term in `capabilities.yaml`.
- `examples/web_page.py`: unchanged. Its `Host` has no icons, and it must still run.
- Not fired: `docs/items.md`, `docs/recordings.md`, `docs/compatibility.md`.

## Verification

- `git log origin/main..HEAD -- leafpeek/tables/item-icons.zip` prints nothing (criterion 1), checked before each push.
- A search of the repository for texts that credit OSMS for icons, or put them under CC BY (criterion 22).
- One real download by `leafpeek run`, at QA and not before.
- The Windows look on a real screen: the Windows session, before QA.

## Which step meets which criterion

| Criterion | Step | Criterion | Step |
|---|---|---|---|
| 1 | Verification | 14 | 1 |
| 2, 3 | 3 | 15 | 6 |
| 4 | 2 | 16, 18 | 5 |
| 5, 13 | 5, 6 | 17 | 3, 6 |
| 6 | 5 | 19 | 9 |
| 7 to 12 | 4 | 20, 21 | 8 |
| | | 22 | Documentation Sync |
