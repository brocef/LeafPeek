# Plan: the toolbar and the web page show how many pictures a second LeafPeek reads

All paths are below the repository's top. This item needs nothing of the item on the setting. It is built first, so that the other one can be watched with it.

## Steps

### 1. The toolbar's handle

- `rust/overlay/src/dock.rs`: `DockItem::Grip` also takes an optional text. With one, `item_width` adds the fixed room, and `dock_shapes` draws the text beside the leaf, inside the same button.
- `rust/web/src/proof/overlay/drawing.rs`: gives none.

**Tests** in `dock.rs`: criteria 2 and 6.

### 2. What the handle says

- `rust/host/src/screen/pace.rs` (new): makes the text out of the view's `reading`, and keeps a number for a second.
- `rust/host/src/screen/drawing.rs`, `mod.rs`: hold it. Both `dock_items` and `dock_only` use it.

**Tests** in `pace.rs`: criteria 1, 3, 4 and 5, on a made clock. The overlay's recorded answers are compared again.

### 3. The page

- `web/library/src/pages/usePace.ts` (new): the text, and the second for which a number stands.
- `web/library/src/pages/sentence.ts`: the connection line says only "Reading".
- `web/library/src/pages/Sidebar.tsx`: `Brand` takes the number; `Sidebar` hands it on.
- `web/library/src/pages/App.tsx`: gives it while the connection is live and the game is read, else none.
- `web/library/src/styles.css`: the second line, and room for it under the name where a version stands.
- `leafpeek/host/web/app/`: made again by `npm run build:app`. Python's page shows the number too, from the same view.

**Tests** in `web/library/test/pages/pace.test.tsx`: criteria 3, 7 and 8. In `official-web-app`: `npm run library` and `npm test`, and criterion 9 in `test/browser/share.test.ts` and `pages.test.ts`.

### 4. Documentation Sync

- `README.md` [Public-API]: the text beside the pictures, if it names the toolbar's parts.
- `docs/displays.md` [Public-Display-API]: what stands under the version.
- `docs/design.md` [Design-Decision]: the toolbar and the page's sidebar.
- `docs/screenshots/` [Screenshots]: the pictures that show the toolbar or the sidebar.
- `docs/release-notes/upcoming/2026-12-28-the-overlay-s-toolbar-and-the-web-page-show-how-many-pictures-a-second-leafpeek-reads.md` [User-Visible].
- The three capabilities.

## Verification

- Criterion 8, and how both displays look at the smallest and the largest text: with pictures of a made game, drawn by the developer tools and by a browser at a page with a made view. Never with the real screen.
- That the number is easy to read over the game: in the QA round.
