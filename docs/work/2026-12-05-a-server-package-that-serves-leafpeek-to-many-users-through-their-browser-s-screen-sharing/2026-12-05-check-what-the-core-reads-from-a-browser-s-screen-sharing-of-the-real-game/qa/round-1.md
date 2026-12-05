---
verdict: accepted
judges: 1
---
# QA round 1: `leafpeek browser-check`

## Scenarios

- **Passed:** the agent ran the real command's server and page in Playwright's Chromium, sharing a window with a
  recorded frame. Six pictures were read and the summary showed `NV12` and BT.709 limited range. Pictures 1 and 5
  were kept in the data folder.
- **Passed, after the review fixes:** sharing a still tab, the page sent one picture, said that the shared picture
  had not changed, and finished with a summary (`I420`) instead of waiting forever.
- **Passed:** the page is refused to another Host, and its answers carry `frame-ancestors 'none'`.
- **Not run:** with the real game, and in Firefox, Safari or Chrome on Windows. The game was closed; this is the
  owner's run, and the reason the command exists.

## Autonomous decisions

- The verdict is the agent's, on the evidence above and two read-only reviews. The command meets its spec; what it
  finds with the real game is a result for the owner, not a condition of this item.
