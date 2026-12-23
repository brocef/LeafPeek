# Web app: a new LeafPeek version does not load the reader's packages again

All files of the browser reader stand under one address with LeafPeek's version. So each new version makes every player download everything again, about 20 MB, though LeafPeek's own part
is under 1 MB. Python, OpenCV, NumPy and PyYAML change seldom. They could have addresses with their own checksum, so that a browser keeps them and loads only LeafPeek's part anew.

This matters on the free plan of the official site's host, which allows 100 GB of traffic a month.

## Origin

The code review of the item about the reader's files, 2026-12-23.

## References

- `tools/build_reader.py` and `docs/browser-reader.md` (branch `reader-pack`) — how the files are made and given out.
- `official-web-app/reader`, `official-web-app/container/reader.ts` — how the site gives them out, one folder for each version.

Blocked by the item about the reader's files: there is nothing to give out before it.
