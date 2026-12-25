---
verdict: accepted
judges: 7
---

# Review round 1

- **The program's side** was reviewed twice, and the owner looked at `leafpeek/host/page_link.py` and agreed on 2026-12-25.
- **The site's side** was reviewed by three fresh reviewers in turn, and by the orchestrator. What they found is mended and written down in rounds 6 and 7, each with a test that failed before.
- **Tried with the real overlay program** on Windows, with the site run on that computer, Chromium without a window and an invented game: joining, by itself after a restart, two tabs, forgetting, deleting, other programs and sites at the port.
- **Tests on the last commit (fa452c5e).** Mac: Python 15,566 passed and 216 skipped, library 1,158, the web app 942, 102, 473, 64 and 130. Windows: the web app 931 passed and 11 skipped, near Python tests 1,844 passed; the full run there was on 6a7b1ad6, after which nothing under
  `leafpeek/`, `web/` or `tests/` was changed for this item.

**Known and left:** "Forget the overlay" pressed in one tab in the very second in which another one is joining: the joining brings a new key. Pressing it again ends it.
