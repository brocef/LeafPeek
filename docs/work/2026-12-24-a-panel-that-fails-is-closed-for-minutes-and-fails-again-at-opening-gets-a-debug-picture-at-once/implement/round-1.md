# Implement, round 1

Branch `debug-picture-at-once`, worktree `.claude/worktrees/debug-picture`. `Failures` also keeps since when a failing panel is closed, and for how long it was closed before.

The first version began the 5 seconds anew after a panel had been closed. The review found that a panel that is never open for 5 seconds then gets no picture at all, so the closed time is left out in its place. The test of the closed time failed before the change; the others hold what stays.

## Read by a reviewer on this side

A reviewer compared the first version with the old code over 120,000 random sequences of pictures, and tried 13 mutations on the tests.

- **Changed after it:** a panel that is never open for 5 seconds at a time got no picture any more. The closed time is now left out, and the 5 seconds do not begin anew. The two holes in the tests that it named belonged to the first version.
- **Left, and older than this item:** when a second panel begins to fail in the very picture that is saved for the first, both get another picture a minute later.

The second version against the old code and against a plain model of the spec, 60,000 random sequences: never a picture earlier than before, and no difference from the model.
