// What both ends of the connection with the overlay prove, and how (docs/displays.md, "Who gets in"). The program's half is rust/server/src/page_link.rs, and
// tests/overlay_link/examples.json holds examples for both.

/** The connection's number. It rises only when an older overlay would draw something wrong. */
export const LINK = 1;
const MARK = "leafpeek-overlay-1"; // the first line under every proof, the same for every number of the connection
const RANDOM = 32; // bytes of a code, a key and each side's random bytes

/** What a proof is made over besides who makes it: the page's address as in `Origin`, the port that the page asks, and both sides' random bytes. */
export interface Round {
  address: string;
  port: number;
  n: string;
  m: string;
}

/** Whether this is text that `written` could have made of 32 bytes. So nothing sent can put a line of its own under a proof. */
export function isWritten(given: unknown): given is string {
  return typeof given === "string" && /^[A-Za-z0-9_-]{43}$/.test(given);
}

/** Bytes in base64url without `=`. */
function written(raw: Uint8Array): string {
  return btoa(String.fromCharCode(...raw)).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

function bytes(text: string): Uint8Array<ArrayBuffer> {
  return Uint8Array.from(atob(text.replaceAll("-", "+").replaceAll("_", "/")), (letter) => letter.charCodeAt(0));
}

export function random(): string {
  return written(crypto.getRandomValues(new Uint8Array(RANDOM)));
}

/** The code or the key in a form that proves and checks, and that no script can read back. */
export function secretOf(text: string): Promise<CryptoKey> {
  return crypto.subtle.importKey("raw", bytes(text), { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}

function lines(word: string, { address, port, n, m }: Round): Uint8Array<ArrayBuffer> {
  return new TextEncoder().encode([MARK, word, address, port, n, m].join("\n"));
}

/** The page's own proof, or with "key" the lasting key, which is never sent. */
export async function prove(secret: CryptoKey, word: "page" | "key", round: Round): Promise<string> {
  return written(new Uint8Array(await crypto.subtle.sign("HMAC", secret, lines(word, round))));
}

/** Whether the overlay's proof is right. */
export async function proved(secret: CryptoKey, round: Round, given: unknown): Promise<boolean> {
  return isWritten(given) && crypto.subtle.verify("HMAC", secret, bytes(given), lines("overlay", round));
}
