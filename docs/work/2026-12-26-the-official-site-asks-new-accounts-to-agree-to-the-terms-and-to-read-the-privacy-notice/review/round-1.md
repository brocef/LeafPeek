---
verdict: accepted
judges: 1
---

# Review round 1

Two fresh reviewers. The texts' reviewer refused the Privacy Policy of 3482da02, which spoke of the agreement while it is off; that is mended (6aee5874) and was read again in the review of the whole version. The other tried to get past the page and to have the wrong account deleted, with a test database and Supabase's part played by the tests.

- **Switched off,** as it goes online: `/` works without our database, both new addresses change nothing, and migration 0007 only adds a table. Main's version before it runs on the migrated database.
- **Switched on:** forged forms, other origins, other accounts, three "No" at once, and Supabase or the database away at each step: nobody gets in and nothing is deleted that should not be. "Delete my account" works as before.
- **The deployment's checks** find nothing wrong with a finished build, off or on. All 15 were caught when broken.

**Corrected by the Mac session:** the design said that "No" never deletes an account that has agreed. With "No" and "Continue" pressed in two tabs at the same moment it can.

**Before it is switched on:** a test that the page's title is part of the checksum (`test/checksum.ts:38`), one for the link between the hint for people under 16 and its box, and the lawyer's texts as number 1.

**Not checked:** Vercel, the real Supabase, the migration on a copy of real data.
