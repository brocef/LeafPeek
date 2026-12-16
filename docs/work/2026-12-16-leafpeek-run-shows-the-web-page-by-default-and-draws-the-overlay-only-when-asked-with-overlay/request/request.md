# leafpeek run shows the web page by default, and draws the overlay only when asked with --overlay

Requested by the project owner on 2026-12-16 in chat. Written by the orchestrator; points the owner did not state are
marked **(assumed)**.

## What and why

The owner said: "Let's also make the default LeafPeek run params not include the overlay and the overlay is opt-in via a
flag." Asked what a plain `leafpeek run` should then show, they chose: **the web page by default**.

So:

- `leafpeek run` reads the game, runs the plugins, and serves the plugins' web page at http://127.0.0.1:8770, saying so when
  it starts.
- `leafpeek run --overlay` also draws the overlay on top of the game, as `leafpeek run` does today.
- `--page` stays accepted, so existing commands and docs keep working **(assumed)**.

This fits the project's web-first direction (the recommended setup runs as much as possible as web pages).

## Product changes

- **Changes:** a plain `leafpeek run` no longer draws anything over the game. It shows the web page instead.
- **Adds:** a `--overlay` flag.
- **Keeps:** everything the overlay does today, behind `--overlay`.

## Questions for the spec

- **Overlay-only controls.** The settings window, the Hide button and the Development plugin's panel (Report, Capture, Start
  Recording) live only on the overlay today. The spec decides what a run without the overlay offers for each, or says plainly
  that they need `--overlay` for now.
- **Overlay-only plugin features.** Anything a plugin offers only on the overlay is out of reach without `--overlay`.
- **The other commands.** Whether `leafpeek browser-app` and the Windows instructions change too.
- **A setting.** Whether a setting in `settings/core.yaml` can make the overlay the default again **(assumed: worth deciding,
  not required)**.

## Out of scope

- Redesigning the web page (the item "Redesign LeafPeek's web pages from scratch").
- Changing what the overlay draws.

## Constraints

- Update every place that tells people how to run LeafPeek: README, CONTRIBUTING, docs/recordings.md (development mode
  "whenever the owner plays"), docs/plugins.md, docs/displays.md and docs/compatibility.md as its "Keeping this current"
  says.
- Must work on the Mac and on Windows.

## References

- README.md, "Running" and the command table: today's `leafpeek run` and `--page`.
- docs/recordings.md, "Reports": the owner starts development mode whenever they play, and reports are filed from the panel
  on the overlay.
- `2026-12-16-development-plugin-panel-wrap-long-text-…`: being built now; it changes the Development panel on the
  overlay.
- Asked for more material: none provided beyond the chat.
