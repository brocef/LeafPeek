// What the page does with a player's words (app/(player)/send-feedback.ts), with a made-up server. test/browser/feedback.test.ts shows it with the real one.
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { detailsText } from "../../app/(player)/feedback-words.ts";
import { Feedback, whatWasSent } from "../../app/(player)/send-feedback.ts";

const SOURCE = { official: true, site: "abc", reader: "r1", browser: "A browser", stage: "before", trouble: "no window", view: null, look: null, lines: [] };
let sent: { path: string; form: Record<string, string> }[];
let answer: () => Promise<Response>;
let feedback: Feedback;

beforeEach(() => {
  [sent, answer] = [[], async () => new Response(null, { status: 204 })];
  vi.stubGlobal("fetch", (path: string, { body }: { body: URLSearchParams }) => { sent.push({ path, form: Object.fromEntries(body) }); return answer(); });
  feedback = new Feedback("the-account");
  feedback.open(SOURCE);
});
afterEach(() => void vi.unstubAllGlobals());

const limit = (which: string) => async () => Response.json({ limit: which }, { status: 429 });
const ids = () => sent.map(({ form }) => form.id);

it("sends a problem with the details that the page shows, once, and empties the field", async () => {
  feedback.write("It broke");
  const shown = detailsText(feedback.current().details);
  const both = [feedback.send(), feedback.send()];
  feedback.write("more"); // the field is closed meanwhile
  feedback.choose("idea");
  feedback.open({ ...SOURCE, stage: "reading" });
  expect(feedback.current()).toMatchObject({ step: "sends", words: "It broke", kind: "problem" });
  await Promise.all(both);
  expect(sent).toEqual([{ path: "/feedback", form: { account: "the-account", id: expect.stringMatching(/^[0-9a-f-]{36}$/), kind: "problem", words: "It broke", details: expect.any(String) } }]);
  expect(JSON.parse(sent[0]!.form.details!)).toEqual(JSON.parse(shown));
  expect(JSON.parse(shown)).toEqual({ format: 1, ai_may_read: true, site: "abc", reader: "r1", browser: "A browser", stage: "before", trouble: "no window" });
  expect(feedback.current()).toMatchObject({ step: "sent", words: "", wrong: "empty" });
});

it("an idea takes the site's version alone", async () => {
  feedback.choose("idea");
  feedback.write("A map");
  await feedback.send();
  expect(JSON.parse(sent[0]!.form.details!)).toEqual({ format: 1, site: "abc" });
});

it.each<[string, () => Promise<Response>, string]>([
  ["the account's limit", limit("account"), "account"], ["the site's limit", limit("site"), "site"], ["another limit, before our server", async () => new Response("slow down", { status: 429 }), "failed"],
  ["503", async () => new Response(null, { status: 503 }), "failed"], ["a page in place of an answer", async () => new Response("<p>", { status: 200 }), "failed"], ["no answer", async () => { throw new TypeError("Failed to fetch"); }, "failed"],
])("%s: the words stay", async (_, given, step) => {
  answer = given;
  feedback.write("It broke");
  await feedback.send();
  expect(feedback.current()).toMatchObject({ step, words: "It broke", wrong: null });
});

it("a second try has the same id while kind and words are the same, whatever the details are by then", async () => {
  answer = async () => new Response(null, { status: 503 });
  const send = async (change: () => void) => { change(); await feedback.send(); };
  await send(() => feedback.write("It broke"));
  await send(() => feedback.open({ ...SOURCE, stage: "reading" })); // the player looked at another page meanwhile
  expect(sent[1]!.form.details).not.toBe(sent[0]!.form.details);
  await send(() => feedback.write("It broke twice"));
  await send(() => feedback.choose("idea"));
  const [first, again, ...others] = ids();
  expect(again).toBe(first);
  expect(new Set([first, ...others]).size).toBe(3);
  answer = async () => new Response(null, { status: 204 });
  await feedback.send();
  await send(() => feedback.write("It broke twice")); // it was saved, so this is another one
  expect(ids()[4]).toBe(ids()[3]);
  expect(ids()[5]).not.toBe(ids()[4]);
});

it.each([["", "empty"], [" \n", "empty"], ["x".repeat(2001), "too long"], ["a\u001b[2J", "odd"], ["\u{1F341}".repeat(2000), null]])("words that cannot be sent are not (%#)", async (words, wrong) => {
  feedback.write(words);
  expect(feedback.current().wrong).toBe(wrong);
  await feedback.send();
  expect(sent).toHaveLength(wrong === null ? 1 : 0);
});

it("the thanks are gone when the page is opened again, and what failed is still said", async () => {
  feedback.write("It broke");
  await feedback.send();
  feedback.open(SOURCE);
  expect(feedback.current().step).toBe("writes");
  answer = async () => new Response(null, { status: 503 });
  feedback.write("It broke");
  await feedback.send();
  feedback.open(SOURCE);
  expect(feedback.current().step).toBe("failed");
});

it("the list of what was sent, or null without a good answer", async () => {
  const list = [{ day: "2026-12-23T10:00:00.000Z", kind: "idea", words: "A map", state: "new" }];
  answer = async () => Response.json(list);
  expect(await whatWasSent("the-account")).toEqual(list);
  expect(sent).toEqual([{ path: "/feedback/mine", form: { account: "the-account" } }]);
  for (const given of [async () => new Response(null, { status: 503 }), async () => new Response("<p>"), async () => { throw new TypeError("Failed to fetch"); }]) {
    answer = given;
    expect(await whatWasSent("the-account")).toBeNull();
  }
});

it("the details are shown as JSON, short things on one line", () => {
  const details = { format: 1, areas: { a: [1, 2, 3, 4], b: [5, 6, 7, 8] }, browser: "\"x\" [\n", errors: [["ERROR", "engine", 2]], places: undefined, long: Array.from({ length: 40 }, (_, index) => index) };
  const text = detailsText(details);
  expect(JSON.parse(text)).toEqual(JSON.parse(JSON.stringify(details)));
  expect(text).toContain('\n  "areas": {"a": [1, 2, 3, 4], "b": [5, 6, 7, 8]},\n');
});
