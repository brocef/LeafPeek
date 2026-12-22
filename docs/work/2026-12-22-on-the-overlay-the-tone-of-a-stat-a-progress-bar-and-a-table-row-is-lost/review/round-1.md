---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole change and looked at a picture of every tone before and after. No second reviewer read it.

- **Full run at cacda748**, main included (`tools/test.py`), its output read first: 9671 passed, 154 skipped, none failed; timing 111 passed, 2 skipped; exit 0.
- `leafpeek/platform/`, `leafpeek/look/`, `web/` and the dependencies: no difference to main.
- **The rule** is that of the web page: a value with a tone of its own keeps it, and a row's mark stands once, before its first cell.
- **Without a tone nothing moves:** the worker compared 3,000 made-up cards with main's code, with no tone and with `neutral`; none differed. A lasting test guards it.
- **Room for the mark:** a unit or the widest cells are cut with a "…" where the mark needs the room.

**Left:** 30 of 27,706 made-up toned cards have a text outside the card. All hold a table that is too wide on main already, which has its own item.

**Capabilities:** `apps/connect` no longer says that a tone on every part is drawn. `docs/plugins.md` names the five that are not.
