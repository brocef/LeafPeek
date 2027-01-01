// LeafPeek's reader for a page (`@leafpeek/web/reader`), without React. worker.ts is the reader itself: it is built into one file, web/library/reader/worker.js,
// which goes with the reader's files (docs/browser-reader.md), and no page imports it.
export { BROKE_AT_ITS_END } from "./broke.js";
export { heldElsewhere, onTaken, whenFree } from "./hold.js";
export { FILE_TOO_LARGE, MOST_FOR_RECORDS, MOST_KEPT } from "./keeping.js";
export type { Answer } from "./keeping.js";
export { BrowserReader, SLOW } from "./reader.js";
export type { PictureAnswer, PictureWish, ReaderOptions, ReaderState, ReadShare, TakenPicture } from "./reader.js";
export type { TakenPixels } from "./covering.js";
export { heldBackWords } from "../read/held-back.js";
export { otherCopyWords } from "../read/other-copy.js";
export type { OtherCopyWords } from "../read/other-copy.js";
export type { HeldBack, Keeping, Loading, Look, NoPicture, NotHanded, Slow } from "./messages.js";
export type { Answered, FromFilesState, LookedAt, PluginList, PluginsFromFiles } from "./plugins/from-files.js";
export type { PluginFile, PluginKept, PluginOwn } from "./plugins/loading.js";
export { deleteKept, keptParts } from "./store.js";
export type { Kept } from "./store.js";
