// The compiled library loads in plain Node, with no window and no document (run from the repository's root by `npm test`).
await import("@leafpeek/web");
await import("@leafpeek/web/share");
await import("@leafpeek/web/reader");
await import("@leafpeek/web/overlay");
