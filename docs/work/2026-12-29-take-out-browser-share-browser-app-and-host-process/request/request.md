From the version after 0.4.0 on, nobody gets these commands any more: only the overlay is given out, and the browser reads for players. They stay in the source until this item takes them out.

## What goes

- `leafpeek browser-share` and `browser-app`, also with `--network`, and `leafpeek host-process`, also with `--less`.
- `--shared` and `--share` of `browser-check`. The command itself stays, with its own page: it keeps real pictures from a browser for the developers.

## What has to be settled first

The answer book `host-process` has 47 cases, and `rust/books/tests-host-plugins.md` names it as what stands in for some tests of the plugins. Its cases that are whole sessions of a player's host are to be kept, driven through the host that a browser uses (`rust/host/src/driven/`). The cases about the messages themselves go.

## Places

The list is in the spec of `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`, section 3, "The item after". It names the files, the two collection tasks to rewrite, and the records and terms to remove.

## Done when

A search for the three names finds nothing in `README.md`, `docs/`, `rust/`, `web/`, `tests/`, `tools/`, `tasks/` and `official-web-app/`, but for work items, release notes and the design's review history.

## Changed 2027-01-02: `host-process` does not go with the others

The owner: "Yes, desktop applications or apps written in other languages should be able to use the core. The requirement for it to run in the browser was just for the official web app, not for all apps in general."

So this item takes out `browser-share` and `browser-app` alone. `host-process` goes only once `leafpeek.work/2027-01-02-other-applications-use-leafpeek-s-core-to-read-the-game-without-writing-a-plugin` has put something in its place, or becomes that.
