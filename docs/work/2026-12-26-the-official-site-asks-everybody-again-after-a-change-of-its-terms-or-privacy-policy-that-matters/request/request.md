# The official site asks everybody again after a change of the terms or the privacy policy that matters

## What and why

The first version of the agreement asks each account once. Any row in the table `agreements` lets an account in, whatever number of a text it names. So when a text changes in something that matters, nobody who agreed before learns of it.

The drafts of both texts, which are not public, rely on more than that: sections 10.2 of the terms and 13.2 of the privacy policy.

**This must be built before the first change of either text that matters.** Until then only small corrections may get a new number.

The thoughts below come from the longer spec of 2026-12-26, which two reviews had gone through before it was cut (commit af3484a3 has it whole). They are a start and no decision.

## Asking again

- **`STILL_COUNTS`,** beside the entries of the texts, holds for each text the oldest number that still counts. Raising it asks everybody who accepted only an older one.
- **Raising it is the owner's decision,** and never follows from a new number by itself. A test fails when it is above the current number.
- **A higher number than the current one counts too.** So after `vercel rollback` to a version with an older text, nobody who accepted the newer one is asked.
- **Whoever is asked about one text only** sees that text's part alone, under "Our Terms of Service have changed." or "Our Privacy Policy has changed."
- **"Continue" then fills in the other text's number** from the account's newest row. The server does it, and takes neither number from the form. A number that was filled in was not shown again: it counts from the first row that has it. The migration or the design has to say so.
- **Each pair of numbers is a row of its own,** and the older row stays, since a change does not count for what happened before it. The table's key allows that already.
- **Declining needs a rule of its own.** In the first version the button "No, delete my account" never deletes an account that has a row. Whoever is asked again and says no has one. The longer spec let such a player delete the account after ticking "Delete my account and all that I sent".
- **Compare with section 13.2 of the privacy policy.** Decide whether being asked is enough for what stands there, or whether a notice comes first.

## Tabs that are open

They matter when many accounts begin to be asked at once: after `STILL_COUNTS` is raised, or when `SINCE` is moved to before the first account.

- Such a page goes on reading the game, and nothing interrupts the player. The first refusal comes when it sends a report. In the first version the page then says only that no answer came, and keeps the words.
- **The refusal says why:** 403 with `{"agree": true}`. The page says: "This was not sent. Our terms have to be agreed to first. What you wrote is still here: copy it if you want to keep it."
- **A button "Go there"** leads to `/`, in the way in which the page is left today, which saves what was read. `/` says: "Please agree first. Then you can send your report."
- **The page does not leave by itself,** since that would lose up to 2,000 letters that the player has just typed.
- The same holds for a picture whose report was saved just before.
- **A tab from before this version** does not know the refusal. So accounts should be asked only some days after the version has gone online.

## The card "What you sent" on the page that asks

An account that has sent something sees there what the profile shows (`WhatYouSent`, `app/(player)/Feedback.tsx`), with the button that deletes a picture. So nobody has to agree in order to see or delete what they sent.

- It needs a script, as in the profile. Without one it says so, and whom to write to instead.
- A single report cannot be deleted there, as in the profile.
- `/feedback/mine` and `/feedback/picture/delete` are open to such accounts already.
- When it is there, the drafts can promise it again: terms 3.3, privacy policy 10.1.

## A command that prints a record

`npm run site -- agreements <account number>` prints each row of an account: the time in UTC, both numbers, and for each number the exact words of its box, its checksum and the file with its text. It changes nothing. When there is no row, it says so. The first version has a query in `docs/official-site.md` instead.

## Tests that were thought of

- An account whose row has a lower number of one text than still counts is asked for that text alone, and afterwards has both rows.
- A page drawn before accounts began to be asked keeps the words of a report that is refused, says why, and leads to `/` at the press of "Go there". The same for a picture.
- Before agreeing, an account with a report and a picture sees both, and can delete the picture.
- The command prints two rows, and says so when there is none.

## Out of scope

- A message to players about small changes of a text.
- Any agreement on a copy that somebody else runs.

## Origin

A follow-up to `2026-12-26-the-official-site-asks-new-accounts-to-agree-to-the-terms-and-to-read-the-privacy-notice`. The third review of its spec found it too large, and on 2026-12-26 these parts were taken out of it.

## References

- `2026-12-26-the-official-site-asks-new-accounts-to-agree-to-the-terms-and-to-read-the-privacy-notice`: the first version, with the table, the page and the numbers of the texts.
- `official-web-app/app/(player)/send-feedback.ts`: what an open page says when a report is refused.
- Drafts of both texts, which are not in the repository.

Blocked by the item named under "Origin": it makes the table, the page and the numbered texts on which all of this rests.
