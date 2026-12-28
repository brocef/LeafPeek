// LeafPeek's reader for a page (`@leafpeek/web/reader`), without React. worker.ts is the reader itself, and rust-worker.ts the one in Rust: each is built into one file, web/library/reader/worker.js or web/library/reader-rust/worker.js,
// which goes with the reader's files (docs/browser-reader.md), and no page imports it.
export { BROKE_AT_ITS_END } from "./broke.js";
export { heldElsewhere, onTaken, whenFree } from "./hold.js";
export { MOST_KEPT } from "./keeping.js";
export type { Answer } from "./keeping.js";
export { BrowserReader, SLOW } from "./reader.js";
export type { PictureAnswer, PictureWish, ReaderOptions, ReaderState, ReadShare, TakenPicture } from "./reader.js";
export type { TakenPixels } from "./covering.js";
export type { Keeping, Loading, Look, NoPicture, Slow } from "./messages.js";
export { deleteKept, keptParts } from "./store.js";
export type { Kept } from "./store.js";
