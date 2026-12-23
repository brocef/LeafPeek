# Web app: a version counts as started only once its programs answer

The server keeps the reader's files of the two versions that started last, so that a page opened before an update still finds its own. A version is noted as started after the database's migration, but before its two programs run. So a version whose programs never come up counts too.

After version A (works), B (never comes up) and then C, the files of A are removed, though A was the last version that players had open. The README's advice, to go back to A before C is tried, avoids this. The app should not depend on it.

## Origin

A follow-up to 2026-12-22-web-app-give-out-the-reader-change. Its code review of 23 December 2026 found it and tried it with the code of the volume alone.

## References

- `official-web-app/container/reader.ts` (`withReader`) and `container/start.ts`, on the branch `reader-files-2` until its merge.
- The spec of that item, the section on the volume: the order of a start under one lock.
