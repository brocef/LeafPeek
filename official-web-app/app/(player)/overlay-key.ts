// The key by which this browser and LeafPeek's overlay on the same computer know each other. It belongs to the browser and not to a player's account, so it has no part in its name.
// Whoever has it can take the page's place. So it is in no log, and is given to nobody but the library's `OverlayLink`.
const NAME = "leafpeek-overlay";

/** `asks`: whether the browser asks the player before the page reaches the overlay. False only where it was seen to ask nobody, as at `http://localhost`. */
export type Kept = { key: string; asks: boolean };

/** Null without one, when the browser refuses, or when something else stands there. */
export function keptKey(): Kept | null {
  try {
    const kept = JSON.parse(localStorage.getItem(NAME) ?? "null") as Partial<Kept> | null;
    return typeof kept?.key === "string" && /^[A-Za-z0-9_-]{43}$/.test(kept.key) ? { key: kept.key, asks: kept.asks !== false } : null;
  } catch {
    return null;
  }
}

export function keepKey({ key, asks }: Kept): void {
  try {
    localStorage.setItem(NAME, JSON.stringify({ key, asks }));
  } catch {
    // the overlay is joined until this page is closed
  }
}

export function forgetKey(): void {
  try {
    localStorage.removeItem(NAME);
  } catch {
    // as above
  }
}

/** Calls the listener when another tab has changed what is kept; gives back what stops it. */
export function onKeyChanged(listener: () => void): () => void {
  const heard = ({ key }: StorageEvent) => { if (key === NAME || key === null) listener(); }; // null: everything was deleted
  addEventListener("storage", heard);
  return () => removeEventListener("storage", heard);
}
