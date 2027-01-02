// Speaks to a Chromium that a test started, by the browser's own tools for developers: runs something in the page, opens another tab, and says which processes there are. Node brings all that it needs.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { start } from "../../tools/browser.mjs";

const LIMIT = 60_000; // milliseconds for one answer. Only a failing test takes that long

/** For `Page.visit`: starts this program so that `debugged` can speak to it.
 * @param heap MB of JavaScript's memory for each worker, so that one that fills it does not take the whole computer's */
export const forDebugging = (program, heap) => (profile, address, { log }) =>
  start(program, profile, address, { log, more: ["--remote-debugging-port=0", `--js-flags=--max-old-space-size=${heap}`, "--disable-features=SpareRendererForSitePerProcess"] });

/** Once the page has said its first word, the browser has written where it listens.
 * @param tab the one that `tab` has opened, else the page's first */
export async function debugged(profile, address, tab = undefined) {
  const [port, path] = readFileSync(join(profile, "DevToolsActivePort"), "utf8").split("\n"), socket = new WebSocket(`ws://127.0.0.1:${port}${path}`);
  await new Promise((settle, fail) => { socket.onopen = settle; socket.onerror = () => fail(new Error("the browser's tools for developers do not answer")); });
  let last = 0;
  const asked = new Map();
  socket.onmessage = ({ data }) => { const { id, ...answer } = JSON.parse(data); asked.get(id)?.(answer); };
  const asks = (method, params = {}, sessionId = undefined) => new Promise((settle, fail) => {
    const id = (last += 1), late = setTimeout(() => fail(new Error(`${method}: no answer${params.expression ? ` to ${params.expression}` : ""}`)), LIMIT);
    asked.set(id, ({ result, error }) => { clearTimeout(late); asked.delete(id); if (error) fail(new Error(`${method}: ${error.message}`)); else settle(result); });
    socket.send(JSON.stringify({ id, method, params, sessionId }));
  });
  const { targetInfos } = await asks("Target.getTargets"), { targetId } = targetInfos.find((one) => (tab ? one.targetId === tab : one.type === "page" && one.url.startsWith(address)));
  const { sessionId } = await asks("Target.attachToTarget", { targetId, flatten: true });
  return {
    /** What this gives in the page. */
    async run(expression) {
      const { result, exceptionDetails } = await asks("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId);
      if (exceptionDetails) throw new Error(`${expression}: ${exceptionDetails.exception?.description ?? exceptionDetails.text}`);
      return result.value;
    },
    /** Another tab, in front of the page. Gives what it is known by. */
    tab: async (url) => (await asks("Target.createTarget", { url })).targetId,
    /** Closes the page's own tab, as the player does. Nothing more can be run in it. */
    closes: () => asks("Target.closeTarget", { targetId }),
    /** The most bytes that this site may keep, or null for as many as before. Chromium 159 asks for it when it opens a database, and remembers for a while how much is left. */
    room: (bytes) => asks("Storage.overrideQuotaForOrigin", { origin: address, ...(bytes !== null && { quotaSize: bytes }) }, sessionId),
    /** The numbers of the processes that run pages, frames and workers. */
    renderers: async () => (await asks("SystemInfo.getProcessInfo")).processInfo.filter(({ type }) => type === "renderer").map(({ id }) => id),
    close: () => socket.close(),
  };
}
