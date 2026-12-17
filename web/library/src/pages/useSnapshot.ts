"use client";
// The connection's snapshot as React state. `current()` is the server's snapshot too, so a page drawn by Next.js on the server
// draws the same as in the browser.
import { useCallback, useSyncExternalStore } from "react";
import type { Connection, Snapshot } from "../connection/connection.js";

export function useSnapshot(connection: Connection): Snapshot {
  const subscribe = useCallback((listener: () => void) => connection.subscribe(listener), [connection]);
  const current = useCallback(() => connection.current(), [connection]);
  return useSyncExternalStore(subscribe, current, current);
}
