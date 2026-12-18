---
verdict: accepted
decided-by: Brian Cefali
judges: 2
---

# QA

Accepted by the project owner on 2026-12-18, after the two-computer test: they said it works great, and answered yes when asked to
accept this item by name with six others.

What the owner used: the game and Chrome's share on the Windows PC, `browser-app` on the Mac, and the plugins' page opened from
the PC, for a morning of play. The share was stopped and started again in between, and the Mac said so and read on by itself.

Not tried by hand: opening the share page from the Mac (scenario 2), a share that lists another address (part of scenario 3), bad
addresses (scenario 4), and the share without the option (scenario 5). What each firewall asked was not reported. The automated
tests cover the rules for addresses.

The whole suite on Windows, on main 7e58e0f0, which includes this change: 4,684 passed, 310 skipped, 0 failed, exit 0 (the Windows
agent, 2026-12-18).
