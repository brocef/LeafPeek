// LeafPeek's reader for a page (`@leafpeek/web/reader`), without React. worker.ts is the reader itself: it is built into one file, web/library/reader/worker.js,
// which goes with the reader's files (docs/browser-reader.md), and no page imports it.
export { heldElsewhere, onTaken, whenFree } from "./hold.js";
export { MOST_KEPT } from "./keeping.js";
export type { Answer } from "./keeping.js";
export { BrowserReader, SLOW } from "./reader.js";
export type { ReaderOptions, ReaderState, ReadShare } from "./reader.js";
export type { Keeping, Loading, Look, Slow } from "./messages.js";
export { deleteKept, keptParts } from "./store.js";
export type { Kept } from "./store.js";
