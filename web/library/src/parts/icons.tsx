"use client";
// The items' icons for the tables of a page: which are ready (the view's `icons`), and asking the host for those a table shows
// and lacks (docs/displays.md, "Items' icons"). Outside an ItemIconsProvider there are no icons, and names show alone.
import { createContext, useContext, useEffect, useMemo, type ReactNode } from "react";

/** The most IDs the host takes in one message. */
export const MOST_WANTED = 500;

export interface ItemIcons {
  /** The version of each icon that is ready, by the item's ID, or null when icons are off or the host has none. */
  versions: Record<string, string> | null;
  /** Asks for these items' icons, or null when nothing can be asked: the connection is lost, or the table is in a folded section. */
  ask: ((ids: Iterable<number>) => void) | null;
}

const NONE: ItemIcons = { versions: null, ask: null };
const ItemIconsContext = createContext<ItemIcons>(NONE);

export function useItemIcons(): ItemIcons {
  return useContext(ItemIconsContext);
}

type SendIcons = (message: Record<string, unknown>) => unknown;

/** Sends each ID once. What the tables of one drawing ask for goes in one message, after all of them have asked. */
function asker(send: SendIcons): (ids: Iterable<number>) => void {
  const asked = new Set<number>();
  let waiting: number[] = [];
  const flush = () => {
    const ids = waiting;
    waiting = [];
    for (let at = 0; at < ids.length; at += MOST_WANTED) void send({ type: "icons", ids: ids.slice(at, at + MOST_WANTED) });
  };
  return (ids) => {
    for (const id of ids) {
      if (asked.has(id)) continue;
      asked.add(id);
      if (waiting.push(id) === 1) queueMicrotask(flush);
    }
  };
}

export interface ItemIconsProviderProps {
  /** The view's `icons` (`readView(view).icons`). */
  versions: Record<string, string> | null;
  /** How to send, or null while nothing can be sent. */
  send: SendIcons | null;
  children?: ReactNode;
}

export function ItemIconsProvider({ versions, send, children }: ItemIconsProviderProps) {
  const on = versions !== null;
  // A new asker, which has asked for nothing yet, each time the connection is found again or icons are turned on again: the
  // host may have forgotten what was asked before.
  const ask = useMemo(() => (on && send !== null ? asker(send) : null), [on, send]);
  const icons = useMemo(() => ({ versions, ask }), [versions, ask]);
  return <ItemIconsContext.Provider value={icons}>{children}</ItemIconsContext.Provider>;
}

/** What is inside asks for no icon while it is hidden, as in a folded section. */
export function AskWhenShown({ shown, children }: { shown: boolean; children?: ReactNode }) {
  const { versions, ask } = useItemIcons();
  const icons = useMemo(() => ({ versions, ask: shown ? ask : null }), [versions, ask, shown]);
  return <ItemIconsContext.Provider value={icons}>{children}</ItemIconsContext.Provider>;
}

/** Asks for the icons of these items that are not ready. */
export function useAskFor(items: ReadonlySet<number>): void {
  const { versions, ask } = useItemIcons();
  useEffect(() => {
    if (ask !== null && versions !== null) ask([...items].filter((item) => !Object.hasOwn(versions, item)));
  });
}
