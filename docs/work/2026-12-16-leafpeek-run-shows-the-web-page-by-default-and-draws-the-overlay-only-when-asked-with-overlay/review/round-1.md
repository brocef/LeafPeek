---
verdict: rejected
judges: 1
---

# Review round 1

A multi-review at 0a2934b4: a read-only reviewer agent (tcw:reviewer), Codex (read-only, five bounded questions) and the
local model (two slices), each finding checked against the code by the orchestrator.

- **Reviewer agent:** criteria 1 to 16 met on the Mac; 17 is the owner's qa check. Full suite in the worktree: 4140 passed,
  112 skipped; check-rules exit 0; tcw validate 0 errors. It also ran the real command against a port in use (one line, exit
  1) and `--help` (lists `--overlay` and `--port`, not `--page`).
- **Codex:** no defect in any of its five questions (clean stop on every path, port taken first, `serve()` unchanged, the
  Windows and Mac socket options, saving without the overlay). VERDICT: DONE.
- **Local model:** three claimed defects, all rejected. A `--page` run no longer draws the overlay: that is the change asked
  for. "`serve()` now starts its thread": the old `serve()` already did. "`self.socket` does not exist in `server_bind`":
  `TCPServer.__init__` makes the socket before it calls `server_bind`, and the real command works.

Rejected for three findings that belong to this change:

1. **C.** `implement/round-1.md` begins with a stray shell error line (`/opt/homebrew/bin/bash: child setpgid …`). Remove it.
2. **D.** The `tools/plugins-web-page` capability record says a port in use stops LeafPeek. On the Mac that holds only for a
   program bound to 127.0.0.1 (another LeafPeek), not for one listening on all addresses (finding A). Narrow the sentence to
   what the code does.
3. **E.** `leafpeek run --port 70000` ends in an `OverflowError` traceback. `--port` is new in this change, so a port outside
   0 to 65535 should get one line and exit code 1, as a port in use does, with a test.

Not reasons to reject:

- **B.** On Windows, `SO_EXCLUSIVEADDRUSE` may refuse an immediate restart while the old server's connections close. Added to
  the checks owed on the Windows PC: open the page, stop `leafpeek run`, start it again at once.
- **A** (needs a separate change, filed): on the Mac a program listening on all addresses of a port does not stop LeafPeek
  binding 127.0.0.1 on it. It was already so for `--page` and `browser-app` before this change.
