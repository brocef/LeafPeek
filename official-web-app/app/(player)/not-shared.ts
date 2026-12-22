import type { Connection, Snapshot } from "@leafpeek/web";

const NOTHING: Snapshot = { view: null, state: "not_shared", failures: 0 };

/** The connection until a game can be shared here: nothing is shared, and that never changes. The real one takes its place in Shell.tsx. */
export const notShared: Connection = {
  current: () => NOTHING,
  subscribe: () => () => undefined,
  send: async () => ({ taken: false, reason: "No game is shared." }),
  close: () => undefined,
};
