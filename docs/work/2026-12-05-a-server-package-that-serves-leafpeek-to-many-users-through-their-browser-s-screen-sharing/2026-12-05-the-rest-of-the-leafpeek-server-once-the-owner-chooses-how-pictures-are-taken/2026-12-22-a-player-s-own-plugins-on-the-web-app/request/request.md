# A player's own plugins on the web app, in a closed frame

## What and why
The owner wants people to make and try plugins easily, by loading one from their computer into the page. The site cannot know who wrote a folder on somebody's disk. So such a
plugin runs from the first day in a closed frame: a part of the page with no cookies, no storage and no address that it can reach.

## Product changes
New (`official-web-app/own-plugins`): choose a folder with `plugin.yaml` and a Python program, see the plugin on the site, change it and load it again. After the opening.

## In
- The frame, with a worker for each plugin, and the policy of the spec's section 10. What a plugin can and cannot reach, by the tables of section 9.
- Loading, "Load again", refusing the names of LeafPeek's own plugins, and the warning.
- Ending a plugin that does not answer for 10 seconds; its limit of 10 MB.

## Out of scope
Offering plugins of strangers in any way: that needs a security review of its own. Plugins that are not written in Python.

## What must hold
The parent's criteria 27, and the closed frame's half of 26. Criterion 5 holds with an own plugin too.

## Its own spec settles
- **First step, an assumption to test:** Pyodide starts from `blob:` files that the page hands to the frame. The findings loaded its script from our address.
- **A plugin's own web page:** `OwnPage.tsx` loads it from the site under `/plugins/<name>`, so the host must report none here. The point falls away if the item "Plugins bring no web
  pages" is done first.
- **A security review** of what handles a plugin's messages and drawings. Their text never becomes an address to load or code to run.
- What the plugin library needs, so that a plugin does not load NumPy only because `leafpeek.plugin` imports the engine (3 MB for each).
- Whether the page remembers a loaded folder at the next visit.

## Constraints
- A plugin's name, settings and data are in no request and no message. It gets no pictures.
- The frame and its rules are the library's; nothing there names the site. Examples and tests hold no player's name and no picture of the game.
- Documents: `docs/plugins.md`, `docs/displays.md`, `official-web-app/docs/design.md`, a release note.

## References
- The parent's spec, `../spec/spec.md`, end of section 9, and section 10. Child 18, for the plugin's data.
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, "A player's own plugin from a local folder".
