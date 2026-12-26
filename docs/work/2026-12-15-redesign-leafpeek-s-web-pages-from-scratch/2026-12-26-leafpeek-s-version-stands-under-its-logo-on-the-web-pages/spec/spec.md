# Spec: LeafPeek's version stands under its logo on the web pages

## Capability changes

- `leafpeek.capabilities/tools/plugins-web-page` (changed): the running LeafPeek's version stands under the name in the sidebar.
- `leafpeek.capabilities/official-web-app/plugin-pages` (changed): the same, of the LeafPeek that the site gives out.

## Problem

The logo (`Brand` in `web/library/src/pages/Sidebar.tsx`) says only "LeafPeek". The version stands on the local page's Controls page
alone (`web/library/src/pages/Controls.tsx`), and nowhere on the official web app.

## Goals

- "Version 0.2.0" in small, quiet text under the name.
- One source for the number on each page.

## Non-goals

- The overlay, `examples/web_page.py`, and the small page for developers in `web/local-app/reader/`.

## Design

**The words** are "Version 0.2.0". A number alone would say nothing to somebody who hears the page read aloud.

**The library.** `Brand` and `App` take an optional `version`. Without it, `App` uses the version in the view's `controls`, which
LeafPeek's own page server sends. With neither, `Brand` draws exactly what it drew before.

**The local page** needs nothing more. `OwnControls.view` (`leafpeek/host/own_controls.py`) puts `version` into the view for every
computer that may open the page: one on the home network gets `here: false` and no buttons, but the version all the same.

**The official web app.** The reader's files are in a folder named by LeafPeek's version, a hyphen and 12 characters of a checksum
(`version_of` in `tools/build_reader.py`), and the server knows that name (`readerVersion` in `official-web-app/shared/version.ts`).
A new function beside it, `leafpeekVersion`, gives the part before the checksum, or nothing for a name of another form. The sign-in page, the
page for an unknown address and the pages of text show it too: each is already drawn for each request by the same server, so none
depends on anything new.

**No movement.** The local page learns the version with the first view, after the logo is drawn. So the line takes no room of its own: it
stands in the free space that is already under the name. That holds in a window of any width, since the sidebar has one width.

## Acceptance criteria

1. `Brand` and `App` with a version show "Version" and that version under "LeafPeek". Without one, and with an empty one, they draw no element for it.
2. `App` without a version of its own shows the one in the view's `controls`, both with `here: true` and with `here: false`. A version given to `App` wins.
3. In a real browser, the connection's line below the logo has the same place before and after the version arrives, and the version overlaps neither it nor the name nor the link to GitHub, in windows 1280 and 390 pixels wide.
4. The text's colour and size are names from the look.
5. `leafpeekVersion` gives `0.1.0` for `0.1.0-a6256a30318b`, and nothing where there is no reader or its folder has a name of another form.
6. The official web app shows it on the player's page, before a game is shared, and on the sign-in page.

## Risks

- A very long version, as of a development build, could reach past the sidebar's edge. It stays on one line and has the sidebar's width less the leaf's, about 170 pixels, for some 25 letters.
