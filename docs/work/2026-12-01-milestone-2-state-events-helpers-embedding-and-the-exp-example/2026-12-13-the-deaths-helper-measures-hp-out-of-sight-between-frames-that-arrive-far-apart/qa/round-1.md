---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything.

- **Tests:** passed on both systems (the review round has the figures).
- **Recorded play:** Main (afd81604) and this branch (b24b7404, the same program code) gave exactly the same 3,289 events on 42 recordings, 7,213 pictures, each with the level as read and with it hidden. No recording has a false level-up or a picture sent again, so this shows that nothing else changed; the new behaviour rests on the tests.
- **Not tested by hand:** a death while the share sends nothing for some seconds (scenario 2). No recording shows a real death.
