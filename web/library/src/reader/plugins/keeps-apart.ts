// Whether plugins of strangers may run in this browser. LeafPeek's own run in every one.
import type { Channels } from "./channels.js";

/** Runs in the place of the guard, so in a worker of the very frame that a plugin gets. No storage may open there. In WebKit (Safari) the browser's `caches` do, and they are the same for all plugins: what one wrote there
 * another read, also after the browser was started anew. The name is made up each time, and goes again. */
const TRIES = `onmessage = async ({ ports: [reader] }) => {
  const name = "leafpeek-tries-" + Math.random(), opens = async (does) => { try { await does(); return true; } catch { return false; } };
  const all = await Promise.all([
    opens(async () => { await caches.open(name); await caches.delete(name); }),
    opens(() => new Promise((settle, fail) => { const asks = indexedDB.open(name); asks.onsuccess = () => { asks.result.close(); indexedDB.deleteDatabase(name); settle(); }; asks.onerror = fail; })),
    opens(() => navigator.storage.getDirectory()),
  ]);
  reader.postMessage({ answer: all.includes(true) ? 0 : 1 });
};`;

const LONGEST = 30_000; // milliseconds. In a hidden page on a busy computer a worker's answer took up to 4.5 s, and here a frame has to be made first

/** Tries it in a frame that is made for this and goes again. Without an answer it is a no, so ask anew when the player tries again. Keep the answer nowhere: the browser can be a newer one next time. */
export function keepsPluginsApart(channels: Pick<Channels, "start">, longest = LONGEST): Promise<boolean> {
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
