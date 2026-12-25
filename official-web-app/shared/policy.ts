// What a page of the app may load and run, and where it may send anything: only its own site, and LeafPeek's overlay on the player's own computer. The browser holds it to that (Content-Security-Policy).
// proxy.ts puts it on every answer. The reader's worker has a policy of its own, in reader-files.ts.

/** Where LeafPeek's overlay listens, on the computer on which the browser runs: `PORT` of the library's `@leafpeek/web/overlay`. The player's page connects there and nowhere else (app/(player)/overlay.ts). */
export const OVERLAY = "ws://127.0.0.1:8773";

/** The policy of one answer.
 * @param once a random text of this answer alone. Next.js writes it on the inline scripts of the page, and the browser runs no others
 * @param development whether it is for `next dev`, whose tools run code out of text and add styles. A build never does
 * @param supabase the address where the app asks Supabase (SUPABASE_URL) */
export const policyFor = (once: string, development: boolean, supabase = ""): string => [
  "default-src 'none'",
  `script-src 'self' 'nonce-${once}'${development ? " 'unsafe-eval'" : ""}`,
  `style-src 'self'${development ? " 'unsafe-inline'" : ""}`,
  "font-src 'self'",
  "img-src 'self' data:",
  "worker-src 'self'",
  `connect-src 'self' ${OVERLAY}`,
  "frame-ancestors 'none'",
  "base-uri 'none'",
  // Chrome holds every redirect after the sign-in form to this. The form leads to Discord, and for a player who allowed us before, Discord may lead
  // straight on to Supabase and back here. In Docker SUPABASE_URL is an address that no browser reaches: there Supabase's program
  // stands behind our own.
  `form-action 'self' https://discord.com${/^(https:|http:\/\/localhost\b)/.test(supabase) ? ` ${supabase}` : ""}`,
].join("; ");
