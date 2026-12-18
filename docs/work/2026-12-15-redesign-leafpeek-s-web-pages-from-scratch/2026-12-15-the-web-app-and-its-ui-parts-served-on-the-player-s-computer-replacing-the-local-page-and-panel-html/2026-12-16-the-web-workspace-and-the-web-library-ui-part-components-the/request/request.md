# The web workspace and the web library

Child 1 of the web app (part 1 of the web redesign). The parent's spec is the contract: `../spec/spec.md`, sections "Where the
code lives", "The look, read at run time" (the library's copies only), "The Connection seam", "What is read", "The parts on
the web" and "The lenient reader and formats"; the parent's plan, "Step 1", says what this child delivers and which files it
touches.

## What and why

The npm workspace at the repository's root, and the library `web/library/` (`@leafpeek/web`) that both the local app and,
later, the server's Next.js application import as it is: the ten part components, the TypeScript reader and formats that
match the shared cases in `tests/ui_parts/`, the `Connection` type and `PollingConnection`, `panels.json`, the copies of the
look that `python -m leafpeek.look.build` writes, and `web/next-check/`, which proves Next.js accepts the library.

Nothing that is served changes: the page players see is the same after this child.

## Acceptance

The parent spec's criteria 11, 12, 14, 15, 16, 17 (for `web/`), 18, 20 and 28, and 34 for what this child adds.

## Blockers

None among its siblings. It can be built beside child 2 ("the view's additions").
