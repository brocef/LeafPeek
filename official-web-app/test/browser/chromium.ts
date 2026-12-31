// Playwright's own Chromium, without a window: never the browser of the person at this computer.
import { existsSync, readdirSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type Page, type Response } from "@playwright/test";
import { Visitor } from "../visitor.ts";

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

const how = (names: string[], port: number, key: string, overlay?: number, more: string[] = []) => ({
  executablePath: program(),
  args: [`--ignore-certificate-errors-spki-list=${key}`, `--host-resolver-rules=${[...names.map((name) => `MAP ${name}:443 127.0.0.1:${port}`), ...(overlay ? [`MAP 127.0.0.1:8773 127.0.0.1:${overlay}`] : []),
    "MAP * ~NOTFOUND", "EXCLUDE localhost", ...more].join(", ")}`, ...(overlay ? [`--ip-address-space-overrides=127.0.0.1:${port}=public`] : [])],
});

/** Starts it. These names lead to this port of this computer, and every other name nowhere, so no request leaves it.
 * @param key names the key of the certificate that it trusts there (Front). With a certificate that it does not trust, it keeps nothing, and
 *   asks for the tab's icon at each change of `#` */
export const startChromium = (names: string[], port: number, key = ""): Promise<Browser> => chromium.launch(how(names, port, key));

/** The same for a test that has servers of its own on this computer at other ports, which its pages ask at 127.0.0.1.
 * @param keys the certificates' keys, as above */
export const startChromiumBesideServers = (names: string[], port: number, keys: string[]): Promise<Browser> => chromium.launch(how(names, port, keys.join(), undefined, ["EXCLUDE 127.0.0.1"]));

/** The same for the tests of the overlay: the pages count as those of a site on the internet, so the browser asks before one of them reaches this computer. Where a page looks for the overlay it finds this port. */
export const startChromiumBesideOverlay = (names: string[], port: number, key: string, overlay: number): Promise<Browser> => chromium.launch(how(names, port, key, overlay));

/** The same as a player's own browser, which keeps what it loads in this folder. The other one keeps no large file. */
export const startChromiumIn = (folder: string, names: string[], port: number, key: string): Promise<BrowserContext> =>
  chromium.launchPersistentContext(folder, how(names, port, key));

/** Does the work, and waits until the page has an answer that tells it news (shared/news.ts). Gives that answer. */
export async function hearsNews(page: Page, work: () => Promise<unknown>): Promise<Response> {
  const [answer] = await Promise.all([page.waitForResponse((answer) => answer.url().endsWith("/news") && "leafpeek-news" in answer.headers()), work()]);
  return answer;
}

/** Lets the 5 minutes pass after which an open page asks again. Its clock must have been installed before the page was opened. */
export const fiveMinutes = (page: Page): Promise<void> => page.clock.fastForward("05:00");

const HOME = "https://play.example/";
/** Our cookies in this browser. */
export const ourCookies = async (context: BrowserContext) => (await context.cookies(HOME)).filter(({ name }) => name.includes("leafpeek"));

/** Their names. */
export const namesOfCookies = async (context: BrowserContext) => (await ourCookies(context)).map(({ name }) => name).sort();

/** What the sign-in's cookie in this browser holds, as a visitor who has the same cookies. */
export async function visitorOf(context: BrowserContext): Promise<Visitor> {
  const visitor = new Visitor(HOME);
  for (const { name, value } of await ourCookies(context)) visitor.cookies.set(name, value);
  return visitor;
}

/** Gives the browser the cookies of a visitor, so that the same player is signed in there. */
export const addCookies = (context: BrowserContext, visitor: Visitor, address = HOME): Promise<void> =>
  context.addCookies([...visitor.cookies].map(([name, value]) => ({ name, value, url: address, httpOnly: true, secure: true, sameSite: "Lax" as const })));

/** As when an hour has passed since the browser got its pass. */
export async function expire(context: BrowserContext): Promise<void> {
  const visitor = await visitorOf(context);
  visitor.expire();
  await context.clearCookies();
  await addCookies(context, visitor);
}
