# Players load plugins from files on the official site

A player can load a plugin from a file on the official site, also in the place of one of LeafPeek's own, and go back at any time.

**Since 30 December 2026 it stands apart, after the item that holds the changes of 29 December** (`2026-12-30-players-run-leafpeek-in-the-browser-plugins-stand-apart-from-the-core-and-the-overlay-only-draws`). The owner: "It is not something that needs to happen in the epic and might take weeks or months to do."

How it works stands in the spec of the plugin kit's item (`2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-…`), in sections 1, 2, 4 and 8. Steps 7a, 7b and 7c of that item's plan belong here now, with the criteria that only they meet: nothing else needs them. LeafPeek's own plugins run shut in without them, and a developer tries a plugin file with `leafpeek run`.

## What is wanted

- Steps 7a to 7c of the kit's plan: the core keeps, starts and removes plugins from files; the library's functions and pages; the whole in a real browser.
- The button and the pages of the library, switched on for the site.
- The site's own texts: what a plugin from a file can and cannot do, in its Terms and Privacy Policy.
- "Delete my data" takes the plugins from files with it, code, settings and data.
- The record `official-web-app/plugin-pages`.

## What it waits for

- **The item of 29 December's changes,** with all its parts.
- **The texts** of the Terms and the Privacy Policy.
- **The owner's word** before it is switched on. They have already said that such a plugin may see other players' names after a plain warning (29 December 2026).

## What proves it

- The tests of the kit item's criteria 1, 12, 13, 17 and 19 on the site itself, with a signed-in player.
- Firefox and WebKit, by hand, with the result in `docs/compatibility.md`. Not in Safari at first: browsers of its kind do not keep plugins apart (`keepsPluginsApart`).
- The documents, which were written anew before this, tell of it for players and for plugin authors.
