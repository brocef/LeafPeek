---
verdict: accepted
judges: 1
---
# Review round 1: `leafpeek browser-check`

Reviewed by two read-only `adversarial-code-reviewer` agents, which did not write the code: a first pass over the
code, and a second over the fixes. Both reproduced their findings with scratch scripts and changed nothing in the
repository.

## Criteria

1. Met: `test_a_picture_is_read_and_kept` (level 41, EXP 244913, `001.png` and `001.json` written).
2. Met: `test_what_is_not_its_own_is_refused` for Origin, Host, over 40 MB, not a PNG, and too many pixels; none
   writes anything.
3. Met before the fixes: in Playwright's Chromium, sharing the Preview window, the summary showed `NV12`. After the
   page changed, Preview stopped responding to scripting, so the page was checked again by sharing a tab, which
   arrives as `I420`; it finished with a summary.
4. Met: 575 passed, 4 skipped; check-rules exits 0.

## Findings and what was done

- Accepted and fixed: any failure other than a refusal gave no answer and left the page waiting (now a 500, and the
  page's loop catches errors); no pixel limit before decoding; "N rows" counted shop rows that were not read;
  `VideoFrame.format` null not told apart from missing; no `frame-ancestors`; the page hung on a still picture; the
  page did not say that the summary contains the character's name; the size test could pass without the size check
  (it now asserts "too large"); PNG decoding duplicated from `PushInput.submit` (now shared).
- Rejected: the copied local-only request checks from `examples/web_page.py` stay copied until a third local page
  needs them; the page will be replaced by the server's React page in any case.
- Left as minor: a picture still being uploaded when `/done` arrives can make the two summaries differ by one; a
  half-written picture if the command ends during an upload; a failed `/done` fetch shows no result.
