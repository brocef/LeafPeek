---
verdict: accepted
decided-by: Brian Cefali
judges: 2
---

# QA

Accepted by the project owner on 2026-12-18. They were sent the release notes, and answered yes when asked whether they were happy with
them and whether to create the public tag and the GitHub release.

## Checked on the commit that was tagged, b5480c4c

- **Mac, the whole suite:** 4,908 passed, 115 skipped, 0 failed. check-rules exits 0, and tcw validate is clean.
- **Windows, the whole suite:** 4,688 passed, 310 skipped, 0 failed (the Windows agent).
- **The README's Windows install steps**, followed in a new folder by the Windows agent: `leafpeek --version` prints 0.1.0. Python 3.14
  and the long-path settings were already on that PC, so getting those was not tested, and LeafPeek was not started from that copy.

## Released

Tag `v0.1.0` on b5480c4c, and https://github.com/brocef/LeafPeek/releases/tag/v0.1.0, published 2026-12-18 21:03 UTC.

## After the release

The README now says that on Windows `py` needs a Python from python.org: the "Without uv" line failed on the PC without one.
