// The mark that LeafPeek keeps something in this browser for a player. It lies beside the data, where the browser does not clear when the disk is full. So data that are gone while the mark is there
// were deleted by the browser. Whoever clears the site's data takes both away.
const nameOf = (part: string) => `leafpeek-kept-${part}`;

export function markIsThere(part: string): boolean {
  try {
    return localStorage.getItem(nameOf(part)) !== null;
  } catch {
    return false; // the browser refuses it, and then nobody can say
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
