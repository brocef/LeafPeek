// The first script of each page that app/layout.tsx draws. Next.js has a page of its own for an error that nothing caught, which that file does not draw. It takes the one-time code of LeafPeek's overlay out of the page's address, `<the site>/#/overlay/<code>`, before the browser draws the page.
// The page's other scripts come too late for that: Next.js notes the address as it starts, and writes it back later.

/** Where the script leaves the code for app/overlay-code.ts, which takes it away from there. */
export const HANDED_OVER = "leafpeekOverlayCode";

/** Whatever stands behind `#/overlay/` is taken out, and only what has the form of a code is handed over: 32 bytes in base64url. A code that comes later, into the open page, is taken by the library's `takeCodes`. */
export const EARLY = `(() => {
  const found = /^#\\/overlay\\/([^]*)$/.exec(location.hash);
  if (!found) return;
  history.replaceState(history.state, "", "#/overlay");
  if (/^[A-Za-z0-9_-]{43}$/.test(found[1])) window.${HANDED_OVER} = found[1];
})()`;
