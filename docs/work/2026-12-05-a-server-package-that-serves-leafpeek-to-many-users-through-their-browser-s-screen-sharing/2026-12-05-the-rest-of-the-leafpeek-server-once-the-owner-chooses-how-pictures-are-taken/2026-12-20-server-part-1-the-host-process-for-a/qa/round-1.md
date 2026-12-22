---
verdict: accepted
judges: 3
---
# QA round 1

Nothing a player sees, and nothing for the owner to test. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

**Checked by the orchestrator on the Mac,** with a script that drove a real `leafpeek host-process --checking` with `TZ=Asia/Tokyo`:

- **Checking, then Start:** level 41 read, no plugin on, no `plugin-data/`. `S` was answered `taken: true`, and the three plugins turned on.
- **Again:** `R` twice a second for 10 seconds: no problem, level and EXP the same and current throughout. It ended with code 0.
- **Logs:** `core.log` and the three plugins' logs hold no path, no user name and no version but LeafPeek's. Standard error has the versions, both folders and what each name stands for.
- **Time zone:** the log's times are Tokyo's (`+0900`).

**Not done by hand:** step 1, starting `leafpeek run` and `browser-app`. The tests of both pass in the full run, and both reviewers found no change for them.
