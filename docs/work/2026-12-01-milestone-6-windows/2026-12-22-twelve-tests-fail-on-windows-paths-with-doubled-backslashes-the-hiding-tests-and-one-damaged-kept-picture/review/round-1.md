---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator read the whole change and ran it on the Mac.

- **The rule in `hide.py`** is right, and nothing is weaker on either system. No package and nothing under `leafpeek/platform/` changed.
- **Where a long text is cut:** the change lets a folder's written form grow longer than what is read past the cut, so this was tried: a folder at each of 301 places around the cut, quoted 0 to 6 times, in LeafPeek's own lines and a plugin's. None got out.
- **On the Mac:** `test_hide.py` and `test_owner_pictures.py`, 776 passed. The full run comes before the merge.
- **On the PC the pointer test proves little,** since most of the pictures it names are not there; on the Mac it is as strict as before.
