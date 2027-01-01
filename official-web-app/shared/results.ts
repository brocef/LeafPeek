// Who may hand the local site a picture to save, with `npm run dev` alone: the reader for development, in our own page on this computer (docs/browser-reader.md of the repository). It saves what the Development plugin asks for
// through a program of its own (keeper.ts).
//
// Next.js loads this file twice: with app/only-ours.ts at its start, and with the route, anew after each change of a file. So what both have to know lies in `globalThis`.
import { randomUUID, timingSafeEqual } from "node:crypto";
import type { IncomingMessage, ServerResponse } from "node:http";
import { readSettings } from "./settings.ts";

/** What scripts/dev.ts tells the server of its run, as JSON in this variable. Without it there is no development mode, and nothing is taken in here. */
export const RUN = "LEAFPEEK_RESULTS";
export type Run = {
  secret: string;
  /** The program that saves, and what it is started with; or why there is none. */
  keeper: string[] | string;
  /** The folder in which LeafPeek keeps its data. */
  data: string;
};

/** The run that the server belongs to. A build is never in one. */
export const runOf = (): Run | undefined => (process.env.NODE_ENV !== "production" && process.env[RUN] ? JSON.parse(process.env[RUN]) as Run : undefined);

/** Bytes that a request may have. A picture of 5120x2880 is 44 MB. */
export const MOST = 60_000_000;
/** One is being saved, and one waits. */
const PLACES = 2;

/** In which the page names its request. A browser sends one again by itself when a connection that it had used before ends without an answer, and then both have the same name. */
export const NAME = "x-leafpeek-request";
/** In which the page gives the secret back, in which only-ours.ts says why it refused, and in which it names the place that a request got. What a request brought in the last two counts for nothing: the one is taken away, and the other written over. */
export const SECRET = "x-leafpeek-development", REFUSED = "x-leafpeek-refused", PLACE = "x-leafpeek-place";

/** Whether this is where they go: a name in the folder of a version of the reader, since its worker may ask nothing else. */
export const isForResults = (url = ""): boolean => /^\/reader\/[^/?]+\/development-results$/.test(url.split("?")[0]!);

/** A request that was let in. `gone`: whoever sent it has left. */
export type Place = { gone: boolean };
type Shared = { places: Map<string, Place>; keeper?: unknown };

/** What the two copies of this file have in common. */
export const shared = (): Shared => ((globalThis as { [key: symbol]: Shared | undefined })[Symbol.for("leafpeek.results")] ??= { places: new Map() });

const same = (one: string, other: string) => one.length === other.length && timingSafeEqual(Buffer.from(one), Buffer.from(other));

/** Why this request is refused before a byte of its body is asked for, in words for the panel; or nothing. That it comes from this computer and by our own address was made sure of before. */
function wrong(run: Run, { method, headers }: IncomingMessage): string | undefined {
  if (method === "GET") return undefined; // the route looks at it
  if (method !== "POST") return "only GET and POST are for this address";
  if (headers.origin !== readSettings(process.env).address) return "another page asked";
  const secret = headers[SECRET];
  if (typeof secret !== "string" || !same(encodeURIComponent(secret), encodeURIComponent(run.secret))) return "the site was started again";
  if (!/^[\w-]{16,64}$/.test(String(headers[NAME]))) return "the request has no name";
  if (!/^\d+$/.test(headers["content-length"] ?? "")) return "the length is not said";
  if (Number(headers["content-length"]) > MOST) return "the picture is too large";
  return shared().places.size >= PLACES ? "another one is being saved, and one waits" : undefined;
}

/** Lets a request for this address in or not. It gets a place, which is free again when its answer is out or its connection breaks; or it is told why not, and its body is not read. */
export function letIn(request: IncomingMessage, response: ServerResponse): void {
  delete request.headers[REFUSED];
  const run = runOf();
  const why = run ? wrong(run, request) : undefined;
  if (why !== undefined) {
    request.method = "GET";
    request.headers = { host: request.headers.host, [REFUSED]: why };
  } else if (run && request.method === "POST") {
    const { places } = shared(), place: Place = { gone: false }, id = randomUUID();
    places.set(id, place);
    request.headers[PLACE] = id;
    response.once("close", () => {
      place.gone = true;
      places.delete(id);
    });
  }
}
