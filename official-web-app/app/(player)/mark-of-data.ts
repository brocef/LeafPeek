// The mark that LeafPeek keeps something in this browser for a player. It lies beside the data, where the browser does not clear when the disk is full. So data that are gone while the mark is there
// were deleted by the browser. Whoever clears the site's data takes both away.
const NAME = "leafpeek-kept-"; // before the part's
const nameOf = (part: string) => NAME + part;

/** Undefined when the browser refuses it, and then nobody can say. */
export function markIsThere(part: string): boolean | undefined {
  try {
    return localStorage.getItem(nameOf(part)) !== null;
  } catch {
    return undefined;
  }
}

/** Once something is kept. It also asks the browser not to delete that by itself; it decides without a question to the player, and may say no. */
export function setMark(part: string): void {
  try {
    localStorage.setItem(nameOf(part), "1");
  } catch {
    // as above
  }
  void navigator.storage?.persist?.().catch(() => undefined);
}

export function takeMark(part: string): void {
  try {
    localStorage.removeItem(nameOf(part));
  } catch {
    // as above
  }
}

/** The part of each mark that is there. */
export function marks(): string[] {
  try {
    return Object.keys(localStorage).flatMap((name) => (name.startsWith(NAME) ? [name.slice(NAME.length)] : []));
  } catch {
    return [];
  }
}
