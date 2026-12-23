# Implement, round 1: plain requests in place of the WebSocket

All six steps of the plan. Branch `plain-requests`, worktree `.claude/worktrees/plain-requests`. It answers no rejection.

**A person reviews before the merge:** the commit b72c1ce1 takes the packages `ws` and `@types/ws` out, and holds nothing else.

## What was done

1. **A renewal sets no cookie** (`shared/sign-in.ts`). The cookie of a sign-in lives for 90 days, and the database says how long the session counts.
2. **The news** (`shared/news.ts`, `app/answer-who.ts`): the header `leafpeek-news` on the answers of `POST /news` (new) and `POST /session/renew`.
3. **The page** (`app/(player)/follow-news.ts`, `app/tabs.ts`, `app/sign-in/Tabs.tsx`): when it asks, what it does without news, the message to the other tabs, and the covered page.
4. **One program:** `session/`, its tests, `shared/messages.ts`, the setting `LEAFPEEK_SESSION_ADDRESS`, port 3001 and the rule for `/ws` are gone.
5. **The packages,** by `npm uninstall --package-lock-only`, which installs nothing. The lock file loses these two entries alone.
6. **Records:** the capability `official-web-app/sign-in`; the app's `README.md`, `docs/design.md` and `docs/development.md`. No release note, since the site is not public.

## Lines, without the lock file

| | gone | come |
|---|---|---|
| Code and settings | 497 | 231 |
| Tests | 1,437 | 888 |
| Documents and the capability | 29 | 54 |

## What a page sends

Measured in the test's browser: about 0.7 KB for a question and 0.5 KB for its answer.

- **An hour of play:** 13 requests, one renewal at the opening and 12 times news, and one more for each return to the tab. About 15 KB.
- **An hour in the background:** 10 to 12, since browsers slow the clock of a hidden page to a minute's steps. A tab that the browser froze asks nothing until the player comes back.
- **The server's own question every 2 seconds** is gone, which was 1,800 an hour whether anybody was there or not.

**What news cost the server,** counted in Postgres's log: two reads by a unique key, the session's row and then the account's; none for a browser without a cookie. Better Auth asks them one after the other.
Nothing is kept in memory from one request to the next but the connections to the database. Each answer says `Cache-Control: no-store`, which `test/visitor.ts` checks.

## Tests

- `npm run test:full`: 1, 294 and 39 passed. `npm run test:container`: 57 passed, with Docker 29.8.1. The type check, `tests/test_official_web_app_apart.py` (5), `check-rules` and `tcw validate` pass.
- **`npm test`: all pass but one,** `test/plain/development.test.ts`, "the run answers at 127.0.0.1 alone". It asks each address of this Mac, and that of a VPN (`utun9`) gives no answer within the
  test's 5 seconds. Neither the test nor what it tests is changed here.
- **Seen failing:** the server's tests against the build of before (32 failed). The page's code was broken in 28 ways, and the plain tests noticed each. Two builds broken in three ways each made 9 and 7 browser tests fail.

## What the plan or spec got wrong

- **The steps could not each pass the full tests,** so 1 to 4 and 6 became one commit. The plan says so now.
- **The covered page had a gap** that the spec did not name: a question asked before the tab froze can end just as the player comes back, and then looked like fresh news. What counts now is when a question was asked.
- **Another site's `fetch`** cannot be watched in the browser when it is refused for its origin, so that test sends it in the way that needs no permission (`no-cors`).

## Decisions to look at

- **The opening sends one request, not two:** the renewal's answer holds the news.
- **The cookie stays in the browser for up to 90 days,** also after the sign-in has ended. The privacy notice must say so.
- **An open page says nothing while the server is away,** as before. Only a page that is loaded then says so.
- **The sign-in page goes on by itself** when somebody signs in in another tab.

## Left for others

- The item `2026-12-22-web-app-a-late-answer-cannot-change` is now about the sign-out alone.
- The QA plan stands at the end of the spec, for the item's comments.

## After the review

A code reviewer read 0463beac: no defect in signing out, in the tabs, in the clock, or in the one program. Two mends in `follow-news.ts`, made by the orchestrating session, each with tests seen failing without it:

- **A page that was well could be covered at the player's return,** since the limit was 5 minutes and a hidden page can take 6 between two questions. It is 10 now.
- **After a sleep the page was shown at the first failed question,** though the network only came back. Now it stays covered for up to 10 seconds, or until the next question after them has failed.
