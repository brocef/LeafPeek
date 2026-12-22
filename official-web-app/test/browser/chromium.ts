// Playwright's own Chromium, without a window: never the browser of the person at this computer.
import { existsSync, readdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "@playwright/test";

/** Where the program is: that of this version of Playwright, else the newest that another version has put beside it. */
function program(): string {
  const wanted = chromium.executablePath(); // <the browsers' folder>/chromium-<number>/<the program>
  const [, folder, inside] = wanted.match(/^(.+)[\\/]chromium-\d+[\\/](.+)$/)!;
  const others = (existsSync(folder!) ? readdirSync(folder!) : []).filter((name) => /^chromium-\d+$/.test(name))
    .sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1])).map((name) => `${folder}/${name}/${inside}`);
  const found = [wanted, ...others].find((path) => existsSync(path));
  if (!found) throw new Error("The browser tests need Playwright's own Chromium. To fetch it: npx playwright install chromium");
  return found;
}

/** Starts it. These names lead to this port of this computer, and every other name nowhere, so no request leaves it. */
export const startChromium = (names: string[], port: number): Promise<Browser> => chromium.launch({
  executablePath: program(),
  args: [`--host-resolver-rules=${[...names.map((name) => `MAP ${name}:443 127.0.0.1:${port}`), "MAP * ~NOTFOUND", "EXCLUDE localhost"].join(", ")}`],
});

/** Does the work, and waits until the page has a WebSocket open at this address: it was asked for, and not refused. */
export async function connected(page: Page, address: string, work: () => Promise<unknown>): Promise<void> {
  const browser = await page.context().newCDPSession(page); // Playwright itself does not tell when a WebSocket is open
  await browser.send("Network.enable");
  const ours = new Set<string>();
  const { promise: open, resolve, reject } = Promise.withResolvers<void>();
  const late = setTimeout(() => reject(new Error(`no WebSocket was opened at ${address}`)), 10_000);
  browser.on("Network.webSocketCreated", ({ requestId, url }) => { if (url === address) ours.add(requestId); });
  browser.on("Network.webSocketHandshakeResponseReceived", ({ requestId, response }) => { if (ours.has(requestId) && response.status === 101) resolve(); });
  await Promise.all([open, work()]).finally(() => clearTimeout(late));
  await browser.detach();
}
