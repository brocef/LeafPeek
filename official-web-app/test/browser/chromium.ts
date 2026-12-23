// Playwright's own Chromium, without a window: never the browser of the person at this computer.
import { existsSync, readdirSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type Page, type Response } from "@playwright/test";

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

const how = (names: string[], port: number, key: string) => ({
  executablePath: program(),
  args: [`--ignore-certificate-errors-spki-list=${key}`, `--host-resolver-rules=${[...names.map((name) => `MAP ${name}:443 127.0.0.1:${port}`), "MAP * ~NOTFOUND", "EXCLUDE localhost"].join(", ")}`],
});

/** Starts it. These names lead to this port of this computer, and every other name nowhere, so no request leaves it.
 * @param key names the key of the certificate that it trusts there (Front). With a certificate that it does not trust, it keeps nothing, and
 *   asks for the tab's icon at each change of `#` */
export const startChromium = (names: string[], port: number, key = ""): Promise<Browser> => chromium.launch(how(names, port, key));

/** The same as a player's own browser, which keeps what it loads in this folder. The other one keeps no large file. */
export const startChromiumIn = (folder: string, names: string[], port: number, key: string): Promise<BrowserContext> =>
  chromium.launchPersistentContext(folder, how(names, port, key));

/** Does the work, and waits until the page has an answer that tells it news (shared/news.ts). Gives that answer. */
export async function hearsNews(page: Page, work: () => Promise<unknown>): Promise<Response> {
  const [answer] = await Promise.all([page.waitForResponse((answer) => /\/(news|session\/renew)$/.test(answer.url()) && "leafpeek-news" in answer.headers()), work()]);
  return answer;
}

/** Lets the 5 minutes pass after which an open page asks again. Its clock must have been installed before the page was opened. */
export const fiveMinutes = (page: Page): Promise<void> => page.clock.fastForward("05:00");
