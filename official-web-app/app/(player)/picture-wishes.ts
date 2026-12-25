// How a player wants pictures for their reports to be taken: remembered in this browser, for each player.
export type Wishes = { seconds: number; sound: boolean };

export const SECONDS = { most: 30, first: 5 } as const;
const NAME = "leafpeek-picture-"; // before the part's

/** So many seconds as there may be, whatever was typed in. */
export const readSeconds = (value: unknown): number => (typeof value === "number" && Number.isFinite(value) ? Math.min(SECONDS.most, Math.max(0, Math.round(value))) : SECONDS.first);

/** What is remembered, or 5 seconds with a sound: also when the browser refuses, or when something else stands there. */
export function wishesOf(part: string): Wishes {
  let kept: Partial<Wishes> | null = null;
  try {
    kept = JSON.parse(localStorage.getItem(NAME + part) ?? "null");
  } catch {
    // as if there was nothing
  }
  return { seconds: readSeconds(kept?.seconds), sound: kept?.sound !== false };
}

export function keepWishes(part: string, { seconds, sound }: Wishes): void {
  try {
    localStorage.setItem(NAME + part, JSON.stringify({ seconds: readSeconds(seconds), sound }));
  } catch {
    // the next page begins with 5 seconds and a sound again
  }
}

export function forgetWishes(part: string): void {
  try {
    localStorage.removeItem(NAME + part);
  } catch {
    // as above
  }
}

/** The parts for which something is remembered. */
export function partsWithWishes(): string[] {
  try {
    return Object.keys(localStorage).flatMap((name) => (name.startsWith(NAME) ? [name.slice(NAME.length)] : []));
  } catch {
    return [];
  }
}
