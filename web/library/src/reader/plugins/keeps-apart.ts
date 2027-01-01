// Whether plugins of strangers may run in this browser. LeafPeek's own run in every one.
import type { Channels } from "./channels.js";

/** Runs in the place of the guard, so in a worker of the very frame that a plugin gets. No storage may open there. In WebKit (Safari) the browser's `caches` do, and they are the same for all plugins: what one wrote there
 * another read, also after the browser was started anew. The name is made up each time, and goes again. */
const TRIES = `onmessage = async ({ ports: [reader] }) => {
  const name = "leafpeek-tries-" + Math.random();
  // Only the browser's own refusal counts, or a storage that it does not have. Any other fault says nothing, so it is taken as open. In Firefox even asking for the storage's name is refused,
  // and its cache answers with NS_ERROR_FAILURE in such a frame
  const shut = async (there, opens) => { try { if (!there()) return true; await opens(); return false; } catch (error) { return ["SecurityError", "NS_ERROR_FAILURE"].includes(error?.name); } };
  const asked = (asks) => new Promise((settle, fail) => { asks.onsuccess = () => settle(asks.result); asks.onerror = () => fail(asks.error); });
  const all = await Promise.all([
    shut(() => self.caches, async () => { await caches.open(name); await caches.delete(name).catch(() => {}); }),
    shut(() => self.indexedDB, async () => { (await asked(indexedDB.open(name))).close(); await asked(indexedDB.deleteDatabase(name)).catch(() => {}); }),
    shut(() => navigator.storage?.getDirectory, () => navigator.storage.getDirectory()),
  ]);
  reader.postMessage({ answer: all.every(Boolean) ? 1 : 0 });
};`;

/** Whether a browser describes itself as WebKit, the engine of Safari and of every browser on an iPhone. Chrome and Edge keep WebKit's word in their descriptions too, beside their own.
 *
 * Elsewhere LeafPeek asks what a browser can do, and not for its name. Here it cannot: in WebKit an endless loop in WebAssembly goes on after its worker has ended, and no page sees that. So this stays a no, also once WebKit keeps
 * storage apart, until somebody has measured such loops in that WebKit (tests/browser/plugin-apart.test.mjs says what). */
const isWebKit = (description: string): boolean => description.includes("AppleWebKit/") && !description.includes("Chrome/");

const LONGEST = 30_000; // milliseconds. In a hidden page on a busy computer a worker's answer took up to 4.5 s, and here a frame has to be made first

/** Tries it in a frame that is made for this and goes again. Without an answer it is a no, so ask anew when the player tries again. Keep the answer nowhere: the browser can be a newer one next time.
 * @param description the browser's own of itself */
export function keepsPluginsApart(channels: Pick<Channels, "start">, longest = LONGEST, description = navigator.userAgent): Promise<boolean> {
  if (isWebKit(description)) return Promise.resolve(false);
  return new Promise((settle) => {
    const over = (does: boolean): void => {
      clearTimeout(late);
      channel.end();
      settle(does);
    };
    const no = (): void => over(false);
    const late = setTimeout(no, longest);
    const channel = channels.start(Promise.resolve({ guard: TRIES, plugin: null }), { answered: (answer) => over(answer === 1), ready: no, said: no, failed: no, notLoaded: no, ended: no });
  });
}
