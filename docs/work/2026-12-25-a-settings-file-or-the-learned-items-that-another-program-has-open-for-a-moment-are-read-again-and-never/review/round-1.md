---
verdict: rejected
judges: 1
---

# Review round 1

A fresh reviewer read and tried the branch at 0a439cc2 on a Mac. (The Windows session had two reviews of its own before.) What had to be mended, and was, in implement round 2:

1. **A change could still be lost** when the file could be read but not replaced: it was never tried again.
2. **The same setting changed in the file and by a display:** the file's newer value was written over without a word.
3. **A file that the player may not read** counted as held on Windows, so LeafPeek did not start and gave the wrong reason.
4. **The stop** could take longer than its second, and could give the wrong reason.
5. **Rules without a test.**

Two faults that main has too became an item of their own.
