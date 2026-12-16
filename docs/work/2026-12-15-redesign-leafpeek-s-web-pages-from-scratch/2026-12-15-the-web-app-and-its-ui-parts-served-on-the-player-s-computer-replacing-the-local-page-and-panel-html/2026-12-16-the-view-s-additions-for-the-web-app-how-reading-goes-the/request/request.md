# The view's additions for the web app

Child 2 of the web app (part 1 of the web redesign). The parent's spec is the contract: `../spec/spec.md`, sections "What the
view gains", "Text settings that take only some values" and "Serving it" (`/send`'s reason only); the parent's plan,
"Step 2", says what this child delivers and which files it touches.

## What and why

Python only. The view gains `reading` (`state`, `reason`, `per_second`), `declarations` for the core and each plugin (with
`choices` on the core's `font_set`, from `glyphs.CHOICES`), each plugin's `settings` and `own_page`; `POST /send` answers 400
with the host's reason; `data_folder`'s description says "On Windows, write it with / between folders". `docs/displays.md`
describes the new keys.

The page players see does not change yet; child 3 draws from these keys.

## Acceptance

The parent spec's criteria 4, 8, 9 and 10, and 34 for what this child adds.

## Blockers

The item "`leafpeek run` shows the web page by default" (it rewrites `leafpeek/host/web_page.py`'s `serve` into `listen` and
`start`, and this child changes the same file's `POST`). Not blocked by its siblings; it can be built beside child 1.
