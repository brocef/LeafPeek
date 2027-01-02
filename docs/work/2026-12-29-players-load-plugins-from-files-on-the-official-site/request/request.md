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

## Added 2027-01-02: it is wanted now

The owner: "Let's also plan to take the plugin system a bit more seriously and modify the web UI to let the user load their own plugins and unload loaded plugins. that should be fully supported as well. And we need a test to make sure that it works. I would imagine that running it from the CLI without a web UI would entail us adding CLI flags to load plugins from folders on disk or something like that. I'm not exactly sure, but we need to let people actually use their own plugins in the production website."

- **On the official site a player loads a plugin of their own, turns it off and on, puts a newer one in its place, and removes it again.** It is fully supported, and no trial.
- **A test holds it on the site itself,** from choosing the file to its drawing, over a new visit, to its removal with all that it kept. Also with a plugin that goes wrong.
- **From the command line, without a page,** somebody runs LeafPeek with plugins from a folder on the disk. The spec looks at what is there (`--plugins`, the data folder's `plugins`), and says what is lacking, such as naming a single file, running that plugin alone, and seeing at once what it logs.
- **This is no longer something for weeks or months from now** (the owner's word of 30 December). The spec says which parts of the epic it truly waits for. Waiting for all of it is not asked any more.
- **What stays:** it goes online only with the owner's yes, and with the site's texts on it.
