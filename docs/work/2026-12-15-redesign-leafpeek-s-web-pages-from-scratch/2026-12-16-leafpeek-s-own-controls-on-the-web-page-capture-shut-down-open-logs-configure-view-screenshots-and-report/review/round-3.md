---
verdict: accepted
judges: 4
---

# Review round 3

A fresh reviewer read the branch as joined with main of 26 December (eba5bcc1), for version 0.2.0. Nothing blocked.

- **Safety:** about 45 kinds of hostile request to the real server, with stand-ins for the opener and the captures: other sites, the official web app, `null`, names that lead to 127.0.0.1, GET for POST, plain forms, other computers with `--network`, a proxy's headers, doubled headers, a sandboxed plugin's page, odd plugin names. None acted, and the right page did. No answer lets another site read it.
- **The joining** lost nothing of either side. An old `capture_delay` is still taken over by the overlay.
- **The controls are absent** from the official web app and the browser's reader.
- **Of 41 rules broken on purpose, 32 failed a test.**

Round 4 makes the four changes they asked for: a test for Ctrl+C in `browser-app`, what a capture shows and that it stays on the computer, a word on names in the log, one sentence in docs/privacy.md, and tests for the parts that had none. Each was seen failing.

**For qa:** a real capture, and really opening files and folders. Only stand-ins did that so far.
