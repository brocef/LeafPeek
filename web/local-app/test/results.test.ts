// @vitest-environment node
// How the worker for development hands what the Development plugin asks for to the local site, which is made up here, and what the plugin gets when that goes wrong.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { resultsTo } from "../reader/development/results.js";

const ADDRESS = "http://127.0.0.1:5/reader/1/development-results";
const CAPTURE = { type: "collect", kind: "capture", task: "shops", number: 41 };
const SAVED = JSON.stringify({ answers: [{ type: "collected", status: "saved", text: "saved shops-1", number: 41 }] });

/** A request as LeafPeek's program hands it out. */
function requestOf(ask: object, pixels: number[] = []): ArrayBuffer {
  const head = new TextEncoder().encode(JSON.stringify({ ask })), bytes = new Uint8Array(4 + head.length + pixels.length);
  new DataView(bytes.buffer).setUint32(0, head.length, true);
  bytes.set(head, 4);
  bytes.set(pixels, 4 + head.length);
  return bytes.buffer;
}

const site = vi.fn<(address: string, how: RequestInit) => Promise<Response>>();
beforeEach(() => void vi.stubGlobal("fetch", site));
afterEach(() => {
  vi.unstubAllGlobals();
  site.mockReset();
});

const asks = (more: ReturnType<typeof resultsTo>, request: ArrayBuffer) => new Promise<string>((settle) => more(request, settle));
const withSecret = (post: () => Promise<Response>) => (_: string, { method = "GET" }: RequestInit) => (method === "GET" ? Promise.resolve(new Response("a secret\n")) : post());

test("the request goes out as it is with the secret of the site's run, and the answer comes back as it is", async () => {
  site.mockImplementation(withSecret(async () => new Response(SAVED)));
  const request = requestOf(CAPTURE, [1, 2, 3]);
  expect(await asks(resultsTo(ADDRESS), request)).toBe(SAVED);
  expect(site.mock.calls.map(([address, { method }]) => [address, method])).toEqual([[ADDRESS, undefined], [ADDRESS, "POST"]]);
  const [, sent] = site.mock.calls[1]!;
  expect([sent.body === request, new Headers(sent.headers).get("X-LeafPeek-Development")]).toEqual([true, "a secret"]);
});

test("one is sent after another, in their order, and one that goes wrong holds none back", async () => {
  const under: ((answer: Response) => void)[] = [], came: string[] = [];
  site.mockImplementation(withSecret(() => new Promise((settle) => under.push(settle))));
  const more = resultsTo(ADDRESS), all = [1, 2, 3].map((number) => asks(more, requestOf({ ...CAPTURE, number })).then((text) => came.push(text)));
  for (const [at, text] of ["first", "no JSON", "third"].entries()) {
    await vi.waitFor(() => expect(under).toHaveLength(at + 1));
    expect(came).toHaveLength(at);
    under[at]!(new Response(at === 1 ? text : JSON.stringify({ answers: [text] })));
    await all[at];
  }
  expect(came.map((text) => JSON.parse(text).answers[0].status ?? JSON.parse(text).answers[0])).toEqual(["first", "failed", "third"]);
  expect(site.mock.calls).toHaveLength(6); // nothing was sent twice
});

test.each<[string, (address: string, how: RequestInit) => Promise<Response>, string]>([
  ["no site", () => Promise.reject(new TypeError("Failed to fetch")), "Nothing was saved: the local site does not answer."],
  ["a site that gives no secret", async () => new Response("This address is only for this computer.\nmore", { status: 403 }), "Nothing was saved: the local site refused it (This address is only for this computer.)."],
  ["a site that refuses it", withSecret(async () => new Response("", { status: 413 })), "Nothing was saved: the local site refused it (it answered with 413)."],
  ["a connection that breaks", withSecret(() => Promise.reject(new TypeError("Failed to fetch"))), "The connection to the local site broke: it may still have been saved."],
  ["an answer that breaks off", withSecret(async () => new Response(new ReadableStream({ start: (into) => into.error(new Error("cut")) }))), "The connection to the local site broke: it may still have been saved."],
  ["bytes that the keeper takes for no request", withSecret(async () => new Response('{"answers": [], "wrong": "the head is no JSON"}')), "Nothing was saved: the head is no JSON."],
  ["a page in the place of an answer", withSecret(async () => new Response("<!doctype html>")), "The local site's answer cannot be understood: it may still have been saved."],
  ["an answer without its list", withSecret(async () => new Response("{}")), "The local site's answer cannot be understood: it may still have been saved."],
])("%s is told as the failure of that very request", async (_, answers, text) => {
  site.mockImplementation(answers);
  expect(JSON.parse(await asks(resultsTo(ADDRESS), requestOf(CAPTURE)))).toEqual({ answers: [{ type: "collected", task: "shops", kind: "capture", status: "failed", name: "", text, number: 41 }] });
  const { answers: [tasks] } = JSON.parse(await asks(resultsTo(ADDRESS), requestOf({ type: "collect", kind: "tasks" })));
  expect([tasks.type, tasks.collects, tasks.why, tasks.tasks]).toEqual(["tasks", false, `${text} Turn this plugin off and on again to try once more.`, []]);
});
