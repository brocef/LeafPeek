// The names of the sign-in's cookies. An answer sets or clears a cookie by its name as soon as it arrives, whoever is signed in by then. So each sign-in has names of its own, made of a random text, and
// `-now` says which one counts. Only the end of a sign-in writes that one, and nothing clears it: a late renewal, sign-out or deletion then touches only cookies that count no more.

/** The front of every cookie's name. Browsers take a cookie named __Host-… only from this host, over https, for the whole site. Supabase's library calls the sign-in just this, and so did the browser's
 * cookies before each sign-in had a name of its own: without a `-now` that one counts. */
export const PREFIX = "__Host-leafpeek";
/** Of the names. Raise it before going forward again after the site went back to a version that does not know them: a `-now` from before would open the account of whoever was signed in then. */
const NUMBER = 1;

export const NOW = `${PREFIX}-now${NUMBER}`;

const SESSION = new RegExp(`^${PREFIX}(?=$|\\.\\d+$)`);
/** Of a sign-in that was begun: what ties it to this browser until the player comes back from Discord. The library has these three names, and no other counts:
 * one with an odd character could not be cleared. */
const ATTEMPT = new RegExp(`^${PREFIX}-(?:flows-|flow-[A-Za-z0-9_-]{8,64}-)?code-verifier$`);
const OWN = new RegExp(`^${PREFIX}-(?:in\\d+-[0-9a-f]{32}(?:\\.\\d+)?|now\\d+)$`);
const TEXT = /^[0-9a-f]{32}$/;

export const isSession = (name: string): boolean => SESSION.test(name);
export const isAttempt = (name: string): boolean => ATTEMPT.test(name);

/** The browser's name for one of the library's, in the sign-in with this text, or in one from before there were texts. */
export const outward = (name: string, text: string | null): string => (text === null ? name : name.replace(SESSION, `${PREFIX}-in${NUMBER}-${text}`));

export type Read = {
  /** The text of the sign-in that counts; null for one from before there were texts, or none. */
  text: string | null;
  /** What the library is to see: the sign-in that counts and the attempts, under its own names. */
  library: Map<string, string>;
  /** The browser's names of sign-ins that count no more. */
  left: string[];
};

/** Which of a request's cookies count. One whose name is in none of our forms is passed over. */
export function readCookies(cookies: readonly { name: string; value: string }[]): Read {
  const given = cookies.find(({ name }) => name === NOW)?.value ?? "";
  const text = TEXT.test(given) ? given : null;
  const ours = outward(PREFIX, text);
  const read: Read = { text, library: new Map(), left: [] };
  for (const { name, value } of cookies) {
    if (name === NOW) continue; // also one that is no text: to clear it late could clear the next one
    const piece = name === ours ? "" : name.startsWith(`${ours}.`) ? name.slice(ours.length) : null;
    if (isAttempt(name)) read.library.set(name, value);
    else if (piece !== null && isSession(PREFIX + piece)) read.library.set(PREFIX + piece, value);
    else if (isSession(name) || OWN.test(name)) read.left.push(name);
  }
  return read;
}

/** Whether the sign-in in these cookies is there with all its pieces. A browser takes the cookies of an answer one after the other, and a request can leave in between. */
export function isWhole(library: ReadonlyMap<string, string>): boolean {
  let value = library.get(PREFIX) ?? "";
  if (value === "") for (let piece = 0; library.has(`${PREFIX}.${piece}`); piece += 1) value += library.get(`${PREFIX}.${piece}`);
  try {
    JSON.parse(Buffer.from(value.replace(/^base64-/, ""), "base64url").toString());
    return true;
  } catch {
    return false;
  }
}
