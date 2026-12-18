---
verdict: accepted
judges: 2
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. The orchestrator ran the real
programs on the Mac from this branch, with a throwaway data folder and a headless Chromium. The full suite passed on b1a75c0b: 5,061 passed,
117 skipped. After main was merged in (172fe055, which brought two test files and a design section), seven related test files: 369 passed.

The share was asked by this Mac's name on the home network, which it refuses.

- **`browser-app`:** passed. One line gave the reason and the address, and said it is not asked again. The program kept running, and no second line came
  during the rest of the checks.
- **`browser-check --shared`:** passed. It gave the same reason and ended with 1 after 0.2 of its 60 seconds.
- **Not tested by hand:** a refusal after pictures (a test covers it), and another program on that port.
