// @vitest-environment node
// How the worker for development hands what the Development plugin asks for to the local site, which is made up here, and what the plugin gets when that goes wrong.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { resultsTo } from "../reader/development/results.js";

const ADDRESS = "http://127.0.0.1:5/reader/1/development-results";
const CAPTURE = { type: "collect", kind: "capture", task: "shops", number: 41 };
const TASKS = { type: "collect", kind: "tasks" };
const savedAs = (number: number) => JSON.stringify({ answers: [{ type: "collected", status: "saved", text: `saved ${number}`, number }] });
const SAVED = savedAs(41), LISTED = JSON.stringify({ answers: [{ type: "tasks", collects: true, tasks: [] }] });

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
  vi.useRealTimers();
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

test("each request has a name of its own, by which the site knows one that the browser sends again", async () => {
  site.mockImplementation(withSecret(async () => new Response(SAVED)));
  const more = resultsTo(ADDRESS);
  await asks(more, requestOf(CAPTURE));
  await asks(more, requestOf(CAPTURE));
  const names = site.mock.calls.flatMap(([, { headers }]) => new Headers(headers).get("X-LeafPeek-Request") ?? []);
  expect([names.length, new Set(names).size, names.every((name) => /^[\w-]{16,64}$/.test(name))]).toEqual([2, 2, true]);
});

/** What the site was asked to do, in order: the kinds of the requests that were posted. */
const posted = () => site.mock.calls.flatMap(([, { body }]) => (body ? [JSON.parse(new TextDecoder().decode((body as ArrayBuffer).slice(4)).replace(/\}\}[^]*$/, "}}")).ask.kind] : []));

test("one is sent after another, in their order, and one that goes wrong holds none back", async () => {
  const under: ((answer: Response) => void)[] = [], came: string[] = [];
  site.mockImplementation(withSecret(() => new Promise((settle) => under.push(settle))));
  const more = resultsTo(ADDRESS), all = [1, 2, 3].map((number) => asks(more, requestOf({ ...CAPTURE, number })).then((text) => came.push(text)));
  const next = async (at: number, text: string) => {
    await vi.waitFor(() => expect(under).toHaveLength(at + 1));
    under[at]!(new Response(text));
  };
  await next(0, savedAs(1));
  await all[0];
  expect(came).toHaveLength(1);
  await next(1, "no JSON");
  await all[1];
  await next(2, LISTED); // the tasks, which are asked for after a failure
  await next(3, savedAs(3));
  await all[2];
  expect(came.map((text) => JSON.parse(text).answers[0]).map(({ number, status }) => [number, status])).toEqual([[1, "saved"], [2, "failed"], [3, "saved"]]);
  expect(posted()).toEqual(["capture", "capture", "tasks", "capture"]); // nothing was sent twice
});

test("after a failure the tasks are asked for once, and handed on only when they come", async () => {
  const came: string[] = [], more = resultsTo(ADDRESS);
  site.mockImplementation(withSecret(async () => new Response(posted().at(-1) === "tasks" ? LISTED : "no JSON")));
  more(requestOf(CAPTURE), (text) => came.push(text));
  await vi.waitFor(() => expect(came).toHaveLength(2));
  expect([JSON.parse(came[0]!).answers[0].status, came[1]]).toEqual(["failed", LISTED]);
  site.mockImplementation(() => Promise.reject(new TypeError("Failed to fetch")));
  more(requestOf(CAPTURE), (text) => came.push(text));
  site.mockClear();
  await vi.waitFor(() => expect(site).toHaveBeenCalledTimes(2)); // for the capture, and for the tasks
  await asks(more, requestOf(TASKS));
  expect([came.length, site.mock.calls.length]).toEqual([3, 3]);
});

test("an answer that the page's program cannot take is not followed by a second one, and the next request goes out", async () => {
  const tells = vi.spyOn(console, "error").mockImplementation(() => undefined), came: string[] = [], more = resultsTo(ADDRESS);
  site.mockImplementation(withSecret(async () => new Response(SAVED)));
  more(requestOf(CAPTURE), (text) => {
    came.push(text);
    throw new Error("it broke");
  });
  expect(await asks(more, requestOf(CAPTURE))).toBe(SAVED);
  expect([came, posted(), tells.mock.calls.length]).toEqual([[SAVED], ["capture", "capture"], 1]);
  tells.mockRestore();
});

test("an answer without a list of tasks is none to the question for them", async () => {
  site.mockImplementation(withSecret(async () => new Response('{"answers": [{"type": "tasks", "collects": true}]}')));
  expect(JSON.parse(await asks(resultsTo(ADDRESS), requestOf(TASKS))).answers[0]).toMatchObject({ collects: false, why: expect.stringContaining("cannot be understood") });
});

test("a request that never ends is given up, and the next one is sent", async () => {
  vi.useFakeTimers();
  const never = (how: RequestInit) => new Promise<never>((_, fail) => how.signal!.addEventListener("abort", () => fail(how.signal!.reason)));
  const more = resultsTo(ADDRESS), came: string[] = [];
  // Neither an answer that does not come nor one whose text does not end
  for (const post of [never, async (how: RequestInit) => new Response(new ReadableStream({ start: (into) => void never(how).catch((error) => into.error(error)) }))]) {
    came.length = 0;
    site.mockReset().mockImplementation((_, how) => (how.method !== "POST" ? Promise.resolve(new Response("a secret")) : posted().length === 1 ? post(how) : Promise.resolve(new Response(posted().at(-1) === "tasks" ? LISTED : SAVED))));
    for (let one = 0; one < 2; one += 1) more(requestOf(CAPTURE), (text) => came.push(text));
    await vi.advanceTimersByTimeAsync(89_000);
    expect([came.length, posted().length]).toEqual([0, 1]);
    await vi.advanceTimersByTimeAsync(2_000);
    expect(JSON.parse(came[0]!).answers[0].text).toBe("The connection to the local site broke: it may still have been saved.");
    expect(came.slice(1)).toEqual([LISTED, SAVED]);
  }
  expect(vi.getTimerCount()).toBe(0);
});

test("a fifth request beside four that wait is refused at once, and later there is room again", async () => {
  let ends = () => {};
  const open = new Promise<void>((settle) => { ends = settle; });
  site.mockImplementation(withSecret(() => open.then(() => new Response(SAVED))));
  const more = resultsTo(ADDRESS), four = [1, 2, 3, 4].map(() => asks(more, requestOf(CAPTURE)));
  expect(JSON.parse(await asks(more, requestOf({ ...CAPTURE, number: 5 }))).answers).toMatchObject([{ number: 5, status: "failed", text: "Nothing was saved: earlier requests still wait." }]);
  ends();
  expect(await Promise.all(four)).toEqual([SAVED, SAVED, SAVED, SAVED]);
  expect(await asks(more, requestOf(CAPTURE))).toBe(SAVED);
});

test("no question lets itself be led to another address", async () => {
  site.mockImplementation(withSecret(async () => new Response(SAVED)));
  await asks(resultsTo(ADDRESS), requestOf(CAPTURE));
  expect(site.mock.calls.map(([, { redirect }]) => redirect)).toEqual(["error", "error"]);
});

test.each<[string, (address: string, how: RequestInit) => Promise<Response>, string]>([
  ["no site", () => Promise.reject(new TypeError("Failed to fetch")), "Nothing was saved: the local site does not answer."],
  ["a site that gives no secret", async () => new Response("This address is only for this computer.\nmore", { status: 403 }), "Nothing was saved: the local site refused it (This address is only for this computer.)."],
  ["a site that refuses it", withSecret(async () => new Response("", { status: 413 })), "Nothing was saved: the local site refused it (it answered with 413)."],
  ["a connection that breaks", withSecret(() => Promise.reject(new TypeError("Failed to fetch"))), "The connection to the local site broke: it may still have been saved."],
  ["an answer that breaks off", withSecret(async () => new Response(new ReadableStream({ start: (into) => into.error(new Error("cut")) }))), "The connection to the local site broke: it may still have been saved."],
  ["bytes that the keeper takes for no request", withSecret(async () => new Response('{"answers": [], "wrong": "the head is no JSON"}')), "Nothing was saved: the head is no JSON."],
  ["a program that saves which has ended", withSecret(async () => new Response('{"answers": [], "failed": "It has ended."}')), "It has ended."],
  ["a page in the place of a reason", async () => new Response("<!doctype html>", { status: 404, headers: { "Content-Type": "text/html" } }), "Nothing was saved: the local site refused it (it answered with 404)."],
  ["a page in the place of an answer", withSecret(async () => new Response("<!doctype html>")), "The local site's answer cannot be understood: it may still have been saved."],
  ["a site that fails", withSecret(async () => new Response("The keeper ended.", { status: 500 })), "The local site failed (The keeper ended.): it may still have been saved."],
  ["an answer with no answer in it", withSecret(async () => new Response('{"answers": []}')), "The local site's answer cannot be understood: it may still have been saved."],
  ["an answer to another request", withSecret(async () => new Response(savedAs(42))), "The local site's answer cannot be understood: it may still have been saved."],
  ["an answer without its list", withSecret(async () => new Response("{}")), "The local site's answer cannot be understood: it may still have been saved."],
])("%s is told as the failure of that very request", async (_, answers, text) => {
  site.mockImplementation(answers);
  expect(JSON.parse(await asks(resultsTo(ADDRESS), requestOf(CAPTURE)))).toEqual({ answers: [{ type: "collected", task: "shops", kind: "capture", status: "failed", name: "", text, number: 41 }] });
  const { answers: [tasks] } = JSON.parse(await asks(resultsTo(ADDRESS), requestOf(TASKS)));
  expect([tasks.type, tasks.collects, tasks.why, tasks.tasks]).toEqual(["tasks", false, `${text} Turn this plugin off and on again to try once more.`, undefined]);
});
