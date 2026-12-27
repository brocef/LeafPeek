---
verdict: accepted
judges: 1
---

# Review round 1

Read by a fresh reviewer as part of the whole version 0.2.0 (2709a548). Nothing blocked.

- The number is right on the local page, on the site signed in and out, and absent where none is known. It fits at 390 and 320 pixels. A screen reader gets the name and the version as two texts.
- An open tab of the site keeps the old number until it is loaded again, and says that there is a new version.
- The browser test, never seen failing by its builder, fails when the style is broken. One of its lines waited for the privacy page's old title after the joining; that is mended.
