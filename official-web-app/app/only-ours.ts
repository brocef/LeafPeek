// Keeps from Next.js the requests that no page of ours makes and that Next.js handles badly: it writes them into the log with the
// stack of its own error, up to 1.9 KB for each and partly in a stranger's words, or keeps their connection for ever.
//
// Node announces each request before it hands it to Next.js (its module diagnostics_channel); `next start` offers no other place that
// comes before Next.js's own reading.
import { subscribe } from "node:diagnostics_channel";
import type { IncomingMessage, Server, ServerResponse } from "node:http";
import type { Socket } from "node:net";
// A file of Next.js's own that it offers to nobody; its version is written exactly in package.json, and the tests would see it change.
import { parseAndValidateFlightRouterState } from "next/dist/server/app-render/parse-and-validate-flight-router-state.js";
import { PICTURES } from "../shared/feedback.ts";
import { isForResults, letIn, MOST as MOST_RESULTS, runOf } from "../shared/results.ts";
import { readSettings } from "../shared/settings.ts";

/** Whether Next.js can read the path and the header in which a page of ours says what it shows already. Next.js throws an error where it
 * cannot: for `%` signs that stand for no text, before a page with a name in its address, and for any other header. */
function isReadable(path: string, shown: string | string[] | undefined): boolean {
  try {
    decodeURIComponent(path);
    parseAndValidateFlightRouterState(shown);
    return true;
  } catch {
    return false;
  }
}

/** Bytes that a request may bring. Since there is a proxy.ts, Next.js reads the whole of a body into its memory before any route is asked, and
 * writes a line with the address into the log for one of more than 10 MB. The largest form of ours has 60,000 bytes (feedback/route.ts); what
 * Next.js's development tools send is larger. */
const MOST = 100_000;
/** Whether it brings what LeafPeek for development wants saved, which `npm run dev` alone takes. Its own rules hold for it (shared/results.ts). */
const isResult = ({ url }: IncomingMessage) => isForResults(url) && runOf() !== undefined;
/** The two addresses that take more: the picture of a problem (feedback/picture/route.ts), and that one. */
const mostFor = (request: IncomingMessage) => (request.method !== "POST" ? MOST : request.url?.split("?")[0] === "/feedback/picture" ? PICTURES.bytes : isResult(request) ? MOST_RESULTS : MOST);

/** Vercel takes no body of more than 4.5 MB, and its papers do not say whether it tells us the length. So there a form may come without one. Which of the two names is set
 * depends on a setting of the project. */
const onVercel = () => Boolean(process.env.VERCEL || process.env.VERCEL_REGION);

/** Whether its body is larger than that, or of a length that it does not say. */
const isTooLong = (request: IncomingMessage) => ("transfer-encoding" in request.headers && !onVercel()) || Number(request.headers["content-length"] ?? 0) > mostFor(request);

/** Whether Next.js would take the request for one of its "server actions", which this server has none of, or cannot read it. */
const isOdd = (request: IncomingMessage) => {
  const { method, url, headers } = request;
  return method === "TRACE" || isTooLong(request) || !url?.startsWith("/") || !isReadable(url.split("?")[0]!, headers["next-router-state-tree"]) || "next-action" in headers || /multipart\/form-data/i.test(headers["content-type"] ?? "");
};

/** With LEAFPEEK_NAME_SIGN_IN, anybody who reaches the app can sign in as anybody; and in development mode the app saves files on this computer. So only this computer may, and only by the app's own
 * address: another site can have its own name lead to this computer (DNS rebinding), and its pages could then read ours. */
const onlyHere = () => Boolean(process.env.LEAFPEEK_NAME_SIGN_IN) || runOf() !== undefined;
const isThisComputer = (address = "") => /^(127\.|::1$|::ffff:127\.)/.test(address);
const isOurHost = ({ headers }: IncomingMessage) => headers.host === new URL(readSettings(process.env).address).host;

/** Most tunnels and proxies say in a header for whom they ask, and whoever asks through them cannot take it away. No browser sends one.
 * This is a help and no wall: a plain forward of the port adds nothing, and looks like this computer. */
const isForwarded = ({ headers }: IncomingMessage) => Object.keys(headers).some((name) => /^(x-forwarded-.*|forwarded|x-real-ip|via)$/.test(name));

const seen = new WeakSet<Server>();

export function takeOnlyOurs(): void {
  subscribe("http.server.request.start", (message) => {
    const { request, response } = message as { request: IncomingMessage; response: ServerResponse };
    // When a connection is cut off while Next.js reads the body for proxy.ts, it writes the error with its stack into the log. It is silent for
    // an error with this code alone, which it takes for a page that does not exist; nobody is there any more to get that answer. Node tells
    // whoever listened first, so the code is there before Next.js looks.
    request.once("error", (error: NodeJS.ErrnoException) => { error.code = "ENOENT"; });
    // Once it has read the body, Next.js puts the functions of another stream over the request's own. With the other `_destroy`, a sender who leaves
    // before a route listens is an error that nobody catches. Node's own passes over it when nobody listens, so it stays.
    const ofNode = request._destroy;
    Object.defineProperty(request, "_destroy", { configurable: true, enumerable: true, get: () => ofNode, set: () => undefined });
    const isForeign = onlyHere() && (!isOurHost(request) || isForwarded(request));
    if (!isForeign && isResult(request)) letIn(request, response);
    if (!isOdd(request) && !isForeign) return;
    // It becomes a request for a page that does not exist, so it is answered 404. Its body is thrown away by Node.
    request.method = "GET";
    request.url = "/not-ours";
    request.headers = { host: "localhost" }; // without one Next.js answers 400
  });
  // Next.js opens no WebSocket in production, and leaves a request for one without an answer and without an end. A connection is
  // announced before its first request, so none comes too early for this.
  subscribe("net.server.socket", (message) => {
    const { socket } = message as { socket: Socket & { server?: Server } };
    const { server } = socket;
    if (onlyHere() && !isThisComputer(socket.remoteAddress)) return void socket.destroy();
    if (!server || seen.has(server)) return;
    seen.add(server);
    if (process.env.NODE_ENV === "production") server.on("upgrade", (_request, socket) => void socket.destroy());
    // Next.js's development tools have a WebSocket of their own, and would open it to any page of this computer.
    else if (onlyHere()) {
      server.prependListener("upgrade", (request, socket) => {
        if (!isOurHost(request) || isForwarded(request) || request.headers.origin !== readSettings(process.env).address) socket.destroy();
      });
    }
  });
}
