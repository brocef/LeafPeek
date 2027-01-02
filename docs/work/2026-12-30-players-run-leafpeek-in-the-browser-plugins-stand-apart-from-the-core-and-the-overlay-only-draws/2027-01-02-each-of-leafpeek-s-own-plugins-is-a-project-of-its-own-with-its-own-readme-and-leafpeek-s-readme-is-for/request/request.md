# Each of LeafPeek's own plugins is a project of its own with its own README, and LeafPeek's README is for plugin developers

The owner, on 2 January 2027: "Another thing that I want to do is actually treat the built-in plugins as plugins in the sense that they should have their own sub-repos and project roots and their own README files. The LeafPeek README should be a README about how to use the LeafPeek core for plugin development, and the readmes for the progression tracker, market analyzer, and party cluster should be for how to use those individual plugins. while the implementation for the plugins can stay in the repository, I want to treat them as nearly separate altogether. And the dependencies the plugins have on LeafPeak should be limited to interfaces and types and things like that."

## What should change

- **Each plugin has a project root of its own** in this repository: its README, package file, code, tests and built file. It can be built and tested alone, and could be taken out into a repository of its own without a change in its code. This holds for the Progression Tracker, the Market Analyzer and Party Quester, and for the Debugger too.
- **A plugin's README is for players:** what it shows, how to use it, its settings, its limits.
- **LeafPeek's README is for plugin developers:** what the core gives, how to write a first plugin, what can be read, and where the rest is described.
- **A plugin depends on LeafPeek by the public plugin kit alone:** interfaces, types and what the kit offers to everybody. A check fails when it reaches for more.

## How it is today

- The plugins' code names only `@leafpeek/plugin-kit`. That part holds already.
- All four share one package (`plugins/package.json`), one folder of tests (`plugins/test/`) and one folder of built files.
- Some tests reach into the kit's inside (`web/plugin-kit/src/book.js`, `panels.js`), and the answer books that they play lie in `rust/books/`.
- How to use the plugins stands in one document, `docs/bundled-plugins.md`.
- `README.md` is mainly for players: installing, the overlay, features, limits.

## To settle in the spec

- **Where players read how to start.** Installing, the overlay and what LeafPeek asks of a computer leave the README's main part. Proposal: a guide of its own in `docs/`, linked at the README's top. The README still says at once what LeafPeek is, and that it never touches the game.
- **What the kit has to offer publicly** so that the tests need nothing from its inside.
- **The answer books:** whether a plugin's book moves to the plugin.
- **The helpers in the kit:** which are for everybody, and which are there for one plugin alone and belong to it.
- **The order.** The Market Analyzer's move to TypeScript is under way in the same folder. Its files move only between two of its steps.

## References

- leafpeek.work/2026-12-29-nothing-in-the-core-knows-leafpeek-s-own-plugins: the other direction, the core's side
- leafpeek.work/2027-01-02-leafpeek-keeps-what-it-knows-of-the-game-and-the-debugger-shows-that-in-place-of-what-the-newest-picture: the interface for plugins is designed there. What changes in it must not change a plugin's project
- leafpeek.work/2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit

## Added 2027-01-02: how to build a plugin

The owner: "We should definitely have a section in the repo README.md on how to build a plugin. Probably should be its own file for a detailed explanation and we link to it from the README."

- **The README has a section on building a plugin:** short, with a first plugin that really runs, and a link to the detailed explanation.
- **The detailed explanation is a file of its own.** It leads somebody from nothing to a plugin that works and is tested, step by step.
- **To settle in the spec:** how it stands to what is there already (`docs/plugins.md`, which is a long reference, `guides/` and `examples/plugins/`), so that nothing is explained twice. Whoever has never seen LeafPeek has to find the one place to begin.
- **The code in it is run by a test,** so that it cannot become wrong unnoticed.
