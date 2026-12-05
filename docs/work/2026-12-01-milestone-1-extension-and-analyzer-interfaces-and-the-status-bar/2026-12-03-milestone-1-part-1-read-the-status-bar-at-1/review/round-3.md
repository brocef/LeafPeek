---
verdict: rejected
judges: 3
---

# Review round 3: read the status bar

**Who reviewed:** a separate read-only agent, as the quick review the project owner asked for. It read the changes of commit 2788c78 and found nothing blocking.
The session that wrote the change accepts its one finding and fixes it now, because it is small.

## Belongs to this change

1. A reader, check or panel whose names cannot be used (`produces = None`, for example) is accepted when the extension is made, and then `analyse()` raises
   an error on every frame.

## No defect

- Refusing values that can change: the status bar returns none, and a reader that does is contained.
- The limit on the search for names: no differences from the search without a limit, over about 86,500 drawn names.
