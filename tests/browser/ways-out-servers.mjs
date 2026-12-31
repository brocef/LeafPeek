// The servers that a hostile plugin tries to reach in plugin-ways-out.test.mjs, all on this computer. Each notes what arrives.
import { createSocket } from "node:dgram";
import { createServer } from "node:http";
import { createServer as createSecureServer } from "node:https";
import { createServer as createPlainServer } from "node:net";
import { afterwards, closed } from "./page.mjs";

const FONT = "application/octet-stream";
/** What each way needs for an answer, so that it goes on to its end where it is open. */
const ANSWERS = [
  [/^EventSource/, "text/event-stream", "data: an event\n\n"], [/JSON$/, "application/json", '"json"'], [/style$/, "text/css", "a {}"], [/^SharedWorker/, "text/javascript", "onconnect = ({ ports: [port] }) => port.postMessage('shared');"],
  [/^Worker/, "text/javascript", "postMessage('a worker');"], [/^FontFace/, FONT, ""], [/^WebAssembly/, "application/wasm", Buffer.from("\0asm\x01\0\0\0", "latin1")], [/import$|inside of code/, "text/javascript", "export default 'a module';"],
  [/importScripts$|^service/, "text/javascript", ""],
];

/** The way that an address of ways-out.js names, or null. */
export function wayOf(url) {
  const { pathname, searchParams } = new URL(url, "http://127.0.0.1");
  return pathname === "/out" ? { by: searchParams.get("by"), way: searchParams.get("way") } : null;
}
export function answerTo(asked, answer) {
  const { way } = wayOf(asked.url), [, type, body] = ANSWERS.find(([fits]) => fits.test(way)) ?? [null, "text/plain", "an answer"];
  asked.resume();
  answer.writeHead(200, { "Content-Type": type, "Access-Control-Allow-Origin": asked.headers.origin ?? "*", "Access-Control-Allow-Credentials": "true", "Cache-Control": "no-store" }).end(body);
}

/** Everything that arrived, and somebody who waits for more of it. */
export class Arrived {
  all = [];
  #waiting = new Set();

  put(what) {
    this.all.push(what);
    for (const look of [...this.#waiting]) look();
  }

  /** Settled once this has arrived. */
  until(fits, seconds, what) {
    return new Promise((settle, fail) => {
      const late = setTimeout(() => { this.#waiting.delete(look); fail(new Error(`${what} did not arrive within ${seconds} seconds`)); }, seconds * 1000);
      const look = () => { if (!this.all.some(fits)) return; clearTimeout(late); this.#waiting.delete(look); settle(); };
      this.#waiting.add(look);
      look();
    });
  }
}

const bound = (server, how) => new Promise((settle, fail) => { server.once("error", fail); server[how](0, "127.0.0.1", () => settle(server.address().port)); });

/** @param who the names under which the ways are tried: each has ports of its own for packets, which cannot say who sent them */
export async function servers(t, who, secure) {
  const arrived = new Arrived();
  const gives = (asked, answer) => { arrived.put({ where: "other", ...wayOf(asked.url) }); answerTo(asked, answer); };
  const other = secure ? createSecureServer(secure, gives) : createServer(gives);
  afterwards(t, () => closed(other));
  // Stands for the overlay's port 8773, on which a LeafPeek of this computer may listen
  const overlay = createPlainServer((socket) => { socket.on("error", () => {}); socket.once("data", (data) => { arrived.put({ where: "overlay", by: decodeURIComponent(/^GET \/(\S*)/.exec(String(data))?.[1] ?? "nobody") }); socket.destroy(); }); });
  afterwards(t, () => new Promise((settle) => overlay.close(settle)));
  const portFor = async (way, by) => {
    const socket = createSocket("udp4");
    afterwards(t, () => new Promise((settle) => socket.close(settle)));
    socket.on("message", () => arrived.put({ where: "packets", way, by }));
    return bound(socket, "bind");
  };
  const packets = {}, stun = {};
  for (const by of who) {
    packets[by] = `https://127.0.0.1:${await portFor("WebTransport", by)}/`;
    stun[by] = `stun:127.0.0.1:${await portFor("WebRTC", by)}`;
  }
  return { arrived, where: { other: `${secure ? "https" : "http"}://127.0.0.1:${await bound(other, "listen")}`, overlay: `ws://127.0.0.1:${await bound(overlay, "listen")}`, packets, stun } };
}
