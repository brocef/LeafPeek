---
verdict: accepted
judges: 3
---

# Review round 1

Built on Windows. Reviewed by two agents that did not build it, one on the Mac and one on Windows; the six entries of round 3 were looked at once more on the Mac, with all 16 pictures.

1. **Only by the tool: met.** The letters come from `leafpeek minimap-font --font-set windows`, which found no contradiction.
2. **Every title against every other: met.** Each reads as itself or as nothing, at every gap seen, touching letters drawn touching. A test keeps this.
3. **Stored pictures: met.** Over 3,184 stored Windows pictures the 1,356 titles read before read the same. 1,181 more are read, 29 different maps, each looked at by eye. 7,028 Mac pictures read the same too.
4. **The minimized bar: met.** 7 empty columns before the colon, with a test.
5. **The missing letters: met.** `tasks/win-minimap-letters.yaml` asks for eight maps.

At most 227 of the 378 titles can be read now, 36 before. The first number, 217, was too high for what was learned then; the review on the Mac found it.

Checks: merged into main as 4e23a7a8, the same outside docs/work as 46415cd5, on which the full runs passed: Mac 14,533 Python tests, timing 141; Windows 14,188, timing 139. On main itself 358 near tests passed.

Can wait: "The Dimlit Path", whose icon hides its title from the search.
