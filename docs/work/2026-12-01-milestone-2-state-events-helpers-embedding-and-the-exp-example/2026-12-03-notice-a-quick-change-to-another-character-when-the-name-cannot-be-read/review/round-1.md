---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The spec** had two independent reviews before anything was built: Codex (read-only) and an adversarial spec reviewer. Both asked for changes first.
- **The code** was read whole by the orchestrator, who did not write it. No second reviewer read the code, which is three small changes.
- **Tests.** Full suite on the Mac on 2a480b7a, with main merged in: 5,365 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate` 0 errors.
  Not run on Windows.

## Findings

- **Corrected:** the taxonomy term `game-state/identity-check` still said that values are held during a check. It now says that none is accepted or kept.
- Nothing else to fix.

## Acceptance criteria

All met, by implement round 1 and the tests. Criterion 11 was measured once by the builder on all 90 recordings, and not repeated here.

## Autonomous decisions

- **Only the folded name was built; the wait became an item of its own.** Codex: keep the wait, but limit it and define it exactly. The second reviewer: build the
  folded name alone, since no recording shows a real switch. I followed the second: the wait could hold back values of every panel for far longer than 2 seconds,
  and mostly prevents one picture of wrong HP and MP.
- **An extension with only its own `character_name`** is documented, not handled. No such extension is known.
- **Two names that differ only in I against l** count as one character. Rare, and stated in the design, the capability and the release note.
- **Left for later, not filed:** in a browser's share, when the game stands still right after a switch, a name seen once cannot be confirmed, and the stint ends after 30
  seconds as `character_unknown`. Names without I or l behave so today.
