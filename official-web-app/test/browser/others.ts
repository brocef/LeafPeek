// Playwright's own Firefox and WebKit, without a window and with a new and empty profile: never the person's own Firefox or Safari. Nothing is fetched, so a test in one that is not there is skipped.
//
// `npx playwright install firefox webkit` fetches those that belong to this version of Playwright. A WebKit of another version does too, as with Chromium (chromium.ts). Firefox does not: 1.66.1 cannot drive the one of 1.65.2. For that one,
// LEAFPEEK_PLAYWRIGHT can name the folder of an older Playwright's package `playwright-core`, for a run by hand (docs/development.md).
import { once } from "node:events";
import { existsSync, readdirSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { connect, type AddressInfo, type Socket } from "node:net";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import * as ours from "@playwright/test";
import type { Browser } from "@playwright/test";

const named = process.env.LEAFPEEK_PLAYWRIGHT;
const { firefox } = (named ? await import(pathToFileURL(join(named, "index.mjs")).href) : ours) as typeof ours;
const KINDS = { Firefox: firefox, WebKit: ours.webkit };
export type Other = keyof typeof KINDS;

/** Where its program is, or nothing when there is none that can be used. */
export function programOf(which: Other): string | undefined {
  const wanted = KINDS[which].executablePath();
  if (which === "Firefox" || existsSync(wanted)) return existsSync(wanted) ? wanted : undefined;
  const [, folder, inside] = wanted.match(/^(.+)[\\/]webkit-\d+[\\/](.+)$/) ?? [];
  if (!folder) return undefined; // a system for which each has a name of its own
  const number = (name: string) => Number(name.split("-")[1]);
  return (existsSync(folder) ? readdirSync(folder) : []).filter((name) => /^webkit-\d+$/.test(name)).sort((a, b) => number(b) - number(a)).map((name) => join(folder, name, inside!)).find((path) => existsSync(path));
}

/** Leads these names to one port of this computer. Every other name leads nowhere, so no request leaves the computer. Chromium has a word of its own for that (chromium.ts). */
class Ways {
  readonly #server: Server = createServer((_, to) => to.writeHead(403).end());
  readonly #sockets = new Set<Socket>();

  constructor(names: string[], port: number) {
    this.#server.on("connect", ({ url }, socket: Socket) => {
      const [, name, to] = /^(.*):(\d+)$/.exec(url!)!;
      socket.on("error", () => undefined);
      if (!names.includes(name!) || to !== "443") return void socket.end("HTTP/1.1 403 Forbidden\r\n\r\n");
      const further = connect(port, "127.0.0.1", () => { socket.write("HTTP/1.1 200 OK\r\n\r\n"); further.pipe(socket).pipe(further); });
      further.on("error", () => socket.destroy()).on("close", () => socket.destroy());
      socket.on("close", () => { further.destroy(); this.#sockets.delete(socket); });
      this.#sockets.add(socket);
    });
  }

  async open(): Promise<string> {
    await once(this.#server.listen(0, "127.0.0.1"), "listening");
    return `http://127.0.0.1:${(this.#server.address() as AddressInfo).port}`;
  }

  close(): void {
    this.#server.close().closeAllConnections();
    for (const socket of this.#sockets) socket.destroy();
  }
}

/** Starts it. These names lead to this port of this computer, and 127.0.0.1 is asked as it is. Its contexts have to be made with `ignoreHTTPSErrors`, since neither can be told of a certificate. */
export async function startOther(which: Other, names: string[], port: number): Promise<Browser> {
  const ways = new Ways(names, port), server = await ways.open();
  try {
    const browser = await KINDS[which].launch({
      executablePath: programOf(which), proxy: { server, bypass: "127.0.0.1" },
      ...(which === "Firefox" && { firefoxUserPrefs: { "media.peerconnection.ice.loopback": true } }), // else its WebRTC asks no server of this computer
    });
    browser.on("disconnected", () => ways.close());
    return browser;
  } catch (error) {
    ways.close();
    throw error;
  }
}
