The owner asked (2026-12-18, on the Windows PC, passed on by the Windows agent) why LeafPeek's web page always scrolls, even when everything fits.

## Cause, read in the code, not yet checked in a browser

- `.lp-app` in `web/library/src/styles.css` has `min-height: 100vh`.
- Nothing removes the browser's default 8 px margin around `body`: `web/local-app/index.html` has a plain `<body>`, and no stylesheet has a `body` or `html` rule.
- So the page is always the window's height and 16 px more. The margin also leaves a thin strip of the browser's own background around the app.

## What is asked

- With content that fits, the page does not scroll, up and down or sideways, and the app reaches the window's edges.
- With content taller than the window, it scrolls as before.

## Limits

- The margin is the local app's to set, not the library's: the library is also used inside other sites' pages (`web/next-check`), where a rule for `body` would change the whole site.
- The page's Content-Security-Policy (`style-src 'self'`) blocks styles written in the HTML, so the rule goes in a stylesheet file.
