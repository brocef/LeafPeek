---
verdict: accepted
judges: 2
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. The full suite passed on 1976bfc5:
5232 passed, 117 skipped.

- **`leafpeek items --find "zelya's"`:** passed, run by the orchestrator with the straight and the curly apostrophe. Both gave five items and one map.
- **Not tested in the game:** either map, or any of the five items. How the game draws this apostrophe has not been seen. The collection task
  `tasks/minimap-curly-apostrophe.yaml` asks for pictures if the owner happens to be in one of the maps.
