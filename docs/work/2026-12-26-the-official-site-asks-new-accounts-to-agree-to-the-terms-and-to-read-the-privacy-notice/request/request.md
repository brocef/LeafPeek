# Request: new accounts agree to the terms and read the privacy notice

## What and why

The owner asked on 26 December 2026:

> We probably should have new accounts required to agree to a privacy policy in terms of service as well. You are free to draft those, and I'll look them over with a specialist who is familiar with those kinds of legal agreements.

Today an account is made as soon as Discord sends somebody back. Nobody is asked anything, and nothing shows that a player knew the rules.

## Product changes

- Whoever signs in to the official site for the first time is asked, before anything else: one box for the terms, one for the privacy notice, and a button. "No" deletes the account that was just made.
- An account whose owner never answers stays and can use nothing. (Until 2026-12-26 this said "is deleted after 7 days"; two reviews of the spec showed that such a deletion could reach players.)
- The site keeps which version of each text a player accepted, and when. That goes with the account.
- Existing accounts can be asked too, and everybody can be asked again after a change that matters. Both can be switched on, and are off.

## Out of scope

- The texts themselves. They are drafted elsewhere, and a lawyer sees them first.
- Checking anybody's age beyond a box.
- Any agreement on a copy that somebody else runs.
- Putting it online.

## Constraints

- It works without JavaScript.
- Nothing goes online before the owner and their specialist have approved the texts.
- Migrations that are merged are never edited.
- The privacy notice names what is newly kept.

## Added on 2026-12-26

The work is cut to a small first version, after a third review of the spec.

- **One setting,** a time, says from when on accounts are asked. A time before the first account asks existing ones too. The default is new accounts only.
- **Asking everybody again after a change** is no part of this item any more. It has one of its own: `2026-12-26-the-official-site-asks-everybody-again-after-a-change-of-its-terms-or-privacy-policy-that-matters`. That one must be built before the first change of a text that matters.
- **"No" needs a tick first** when the account has sent something, and never deletes an account that has agreed.

## References

- `official-web-app/shared/sign-in.ts`: the sign-in and the deletion that exist.
- `official-web-app/database/migrations/0004-feedback.sql`: how a table of ours goes with an account.
- Drafts of both texts, which are not in the repository.
