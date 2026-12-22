// Keeps from Next.js the requests that no page of ours makes and that Next.js handles badly: it writes them into the log with the
// stack of its own error, up to 1.9 KB for each and partly in a stranger's words, or keeps their connection for ever.
//
// Node announces each request before it hands it to Next.js (its module diagnostics_channel); `next start` offers no other place that
// comes before Next.js's own reading.
import { subscribe } from "node:diagnostics_channel";
import type { IncomingMessage, Server } from "node:http";
import type { Socket } from "node:net";

/** Whether Next.js would take the request for one of its "server actions", which this server has none of, or cannot read it. */
const isOdd = ({ method, url, headers }: IncomingMessage) =>
  method === "TRACE" || !url?.startsWith("/") || "next-action" in headers || /multipart\/form-data/i.test(headers["content-type"] ?? "");

const seen = new WeakSet<Server>();

export function takeOnlyOurs(): void {
  subscribe("http.server.request.start", (message) => {
    const { request } = message as { request: IncomingMessage };
    if (!isOdd(request)) return;
    // It becomes a request for a page that does not exist, so it is answered 404. Its body is thrown away by Node.
    request.method = "GET";
    request.url = "/not-ours";
    request.headers = { host: "localhost" }; // without one Next.js answers 400
  });
  // Next.js opens no WebSocket in production, and leaves a request for one without an answer and without an end. A connection is
  // announced before its first request, so none comes too early for this.
  subscribe("net.server.socket", (message) => {
    const { server } = (message as { socket: Socket & { server?: Server } }).socket;
    if (process.env.NODE_ENV !== "production" || !server || seen.has(server)) return;
    seen.add(server);
    server.on("upgrade", (_request, socket) => void socket.destroy());
  });
}
