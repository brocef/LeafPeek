---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator read the change and looked at the pictures of every page, beside the local app's. No second reader.

- **One interface:** it is the library's `App`. The library gained three general things: the state `not_shared`, a page of an app's own, and `Brand`. None names the site.
- **Nothing secret reaches the browser:** only the player's name and how they signed in are given to the page.
- **Accepted:** `app/only-ours.ts` uses a file of Next.js's own to refuse a header that fills the log. The version is written exactly, and a test fails when it changes.
- **Accepted:** the pages have a dark look only, as the local app has.

**Tests, with the letters for Windows joined in**
- **The app and the library, on the Mac:** library 564 and 6, plain 168, database 350, browser 19, container 48.
- **Python on Windows, full run at 153c03ae:** 10512 passed, 480 skipped; timing 139 passed, 5 skipped.
- **Python on the Mac, full run at 153c03ae:** 10848 passed, 156 skipped, 4 failed; timing 141 passed, 2 skipped. The 4 expected that a description's type does not read, which it now does. Corrected in fa9ce5f9 after a look at the pictures; that file and the letters' tests pass since (372).
- **The local app's page on Windows,** in Edge without the game: the same as before, pixel for pixel.
