"use client";
// Whether LeafPeek is ending, or was shut down: the last view said so (`stopping`), or this page's own Shut down was taken. The page
// that asked has to remember it, since LeafPeek can end before another view arrives. A later view without `stopping` means that
// LeafPeek was started again.
import { useCallback, useEffect, useRef, useState } from "react";
import type { Snapshot } from "../connection/connection.js";

export function useStopping(snapshot: Snapshot, said: boolean): { stopping: boolean; shuttingDown(): void } {
  const [asked, setAsked] = useState(false);
  const newest = useRef(snapshot.view);
  newest.current = snapshot.view;
  // Since this page's Shut down was taken: the newest view then or since, whether a view asked for before it can still arrive (the page
  // asks for one at a time, so at most one can), and whether LeafPeek has failed to answer.
  const since = useRef<{ view: unknown; onItsWay: boolean; gone: boolean } | null>(null);
  useEffect(() => {
    const held = since.current;
    if (held === null) return;
    if (snapshot.state !== "connected") {
      held.gone = true;
      return;
    }
    if (!held.gone && !said) {
      if (snapshot.view === held.view) return;
      if (held.onItsWay) {
        held.onItsWay = false;
        held.view = snapshot.view;
        return;
      }
    }
    since.current = null; // started again, or the view itself says from now on that LeafPeek is ending
    setAsked(false);
  }, [snapshot, said]);
  const shuttingDown = useCallback(() => {
    since.current = { view: newest.current, onItsWay: true, gone: false };
    setAsked(true);
  }, []);
  return { stopping: said || asked, shuttingDown };
}
