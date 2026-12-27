---
verdict: accepted
judges: 2
---

# Review round 1

- **Reviews:** three by fresh reviewers in place of Codex: the server with the privacy, what the player sees, and the fixes. The first two found 13 points and three criteria that were not fully proved. All are mended, most with a test that failed before. The third found nothing that has to change before the merge, and one question of a page that could go on in the database for too long. That is mended too, with a test.
- **No account was found to read or change a party that it is not in.**
- **Mac:** 19,596 passed, none failed, 259 skipped; timing 152 passed. The website: 1,080 quick tests, then 127, 622 and 156, all passed. The library: 1,227 and 14 passed.
- **Windows at `7c1bb058`:** 19,192 passed, 1 failed, 647 skipped; timing 150 passed; the library 1,227 and 14 passed. The one that failed did not know that Party Quester is on now. It is skipped on a computer where the small reader page is not built, so the Mac's run did not show it. It is mended, and passes on the Mac with that page built.
- **Not done:** nothing was tried in the running game or with real accounts, and not whether Chrome goes on asking on time behind the game.

**Before it goes online:** the owner's word; the use of Vercel's plan measured (`official-web-app/docs/official-site.md`); the day in the Privacy Policy set to that of the deployment; the specialist's drafts brought up to date.
