## What happens

When the host takes a setting but cannot write `settings/core.yaml` (or a plugin's file), it still holds the new value. The
view then has the value, so the web app's Settings field says "Saved". The host's notice that the file was not written
shows beside it.

## What is asked

The field says "Not saved; see the notices." in that case. This needs the view to name the values the host holds but could
not save, which is the view's area (child 2), and the Settings page to read it (child 3).

## Where it came from

Child 3's spec, "For the orchestrator", question 1, left this to the orchestrator; review round 1 of child 3 (2026-12-17)
decided to file it rather than widen child 3.
