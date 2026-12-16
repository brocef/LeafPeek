---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed at e5a545cc (the changes since a55cc175) by the orchestrator, against round 1's report.

- description_font: a source that gives nothing is reported by name with its reason and the run goes on; the run stops only
  when every source gave nothing, listing each reason. A task's folder still stops it at once. A missing samples folder is
  reported as "no samples kept yet", which is normal on a fresh install.
- bold14 given loose pictures now says it does not learn from them.
- samples: only an OSError switches the keeper off for the run; any other error is a defect, logged in full once (then at debug
  level) and samples go on being kept. The once-in-full limit was the builder's addition, accepted.
- design.md 12.5 records both rules.
- Each new or changed test (7) failed with its fix taken out. Full suite in the worktree: 4098 passed, 112 skipped;
  check-rules exit 0; tcw validate 0 errors.
