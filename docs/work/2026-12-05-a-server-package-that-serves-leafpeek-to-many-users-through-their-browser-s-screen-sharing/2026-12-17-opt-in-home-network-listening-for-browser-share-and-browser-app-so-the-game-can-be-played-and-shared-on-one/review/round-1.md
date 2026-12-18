---
verdict: accepted
judges: 2
---

# Review round 1

Two reviewers read implement round 1 (`507d928e..6ee573cf`); the orchestrator checked implement round 2 (`81079e78`).

- **TCW reviewer: accepted.** Criteria 1 to 11 met, 12 (the owner's two-computer test) and the Windows half of 13 are for
  QA. The item's four test files: 346 passed; check-rules and tcw validate clean.
- **Adversarial code reviewer: DONE, nothing blocking.** The peer check runs before anything is read and cannot raise; on
  browser-share a network peer reaches only `GET /latest`; browser-app's Host and Origin rule stops DNS rebinding and
  cross-site POSTs, and no CORS header is sent. Three mutated copies (the peer check always true, the `/latest`-only rule
  removed, the POST check removed) each made tests fail.
- **Five findings, all fixed in implement round 2:** displays.md's "nothing answers" reason (a share whose `--network` does
  not list this computer gives "closed"); nothing told after the reader is closed (new test); the not-listed tests send a
  body only with POST, so a reset on Windows cannot hide a missing rule; the spec names the one change without
  `--network` (a local client connecting from a non-loopback source address is now closed); displays.md says a VPN can
  change the printed address.
- **Mac, after merging into main:** the four test files 347 passed; check-rules exit 0.

## Open

- The owner's two-computer test (QA plan, comment 20261218T015828Z).
- The full suite on Windows.

## Decision

Accepted.
