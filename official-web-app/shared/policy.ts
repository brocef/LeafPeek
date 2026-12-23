// What a page of the app may load and run, and where it may send anything: only its own site. The browser holds it to that (Content-Security-Policy).
// proxy.ts puts it on every answer. The reader's worker has a policy of its own, in reader-files.ts.

/** The policy of one answer.
 * @param once a random text of this answer alone. Next.js writes it on the inline scripts of the page, and the browser runs no others
 * @param development whether it is for `next dev`, whose tools run code out of text and add styles. A build never does */
export const policyFor = (once: string, development: boolean): string => [
  "default-src 'none'",
  `script-src 'self' 'nonce-${once}'${development ? " 'unsafe-eval'" : ""}`,
  `style-src 'self'${development ? " 'unsafe-inline'" : ""}`,
  "font-src 'self'",
  "img-src 'self' data:",
  "worker-src 'self'",
  "connect-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'none'",
  "form-action 'self' https://discord.com", // without Discord, Chrome blocks the redirect after the sign-in form
].join("; ");
