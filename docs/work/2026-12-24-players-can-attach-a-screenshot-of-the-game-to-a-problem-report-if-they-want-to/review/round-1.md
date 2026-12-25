---
verdict: accepted
judges: 5
---

# Review round 1

Written by the orchestrator from the reviews and runs of the parts, on 2026-12-24. The orchestrator wrote only the small change of implement round 5.

- **The covering of names** was reviewed on the Mac and on Windows, each time by a fresh reviewer who had not written it, after rounds 1, 2, 3 and 4. The last one, on bdd5778d, found nothing shown that the older rule covered.
- **Round 5** (the gap's colour, and tests) was looked at on Windows as a difference, since it can only cover more.
- **Over 5,023 real pictures** (5,822 with the sent and halved forms), at cd9b7670: 9,633 names read in the whole pictures, none in the covered ones, and nothing else reads differently.
- **Tests at cd9b7670:** the Mac 15,246 of Python, 1,062 of the library, 880, 102, 442 with a database, 62 with containers, 118 in a browser, and 141 of timing. Windows 14,955 and 139 of timing.

**Accepted as it is:** what 12.5 of `docs/design.md` names under "What stays possible". A player looks at the picture before it is sent.

**Not online yet.** The deployment needs the owner's yes, the firewall's rule `Bodies` as `official-web-app/docs/official-site.md` has it, and the notice's day in `official-web-app/app/privacy/Notice.tsx`.
