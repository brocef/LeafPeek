// What the page does with a player's words (app/(player)/send-feedback.ts), with a made-up server. test/browser/feedback.test.ts shows it with the real one.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { PictureAnswer, TakenPicture } from "@leafpeek/web/reader";
import { detailsText } from "../../app/(player)/feedback-words.ts";
import { pixelsOf, ReportPicture, type Shown } from "../../app/(player)/report-picture.ts";
import { Feedback, maySend, whatWasSent } from "../../app/(player)/send-feedback.ts";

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

describe("a picture with a problem", () => {
  const PICTURE = "/feedback/picture", DELETE = "/feedback/picture/delete";
  const VIEW = { picture: [2, 1], values: { level: { value: 42, age: null } } };
  const pixels = (grey: number) => new Uint8ClampedArray(8).fill(grey);
  const TAKEN: TakenPicture = { taken: true, width: 2, height: 1, covered: pixels(120), nearlyWhole: pixels(200), found: true, view: VIEW, look: { width: 2, height: 1, took: 5, perSecond: 4, slow: null, problem: null } as unknown as TakenPicture["look"] };
  let next: () => Promise<PictureAnswer>;
  let size: number;
  let asked: { path: string; headers: Record<string, string>; body: unknown }[];
  /** What the site answers at each address. */
  let site: Record<string, () => Promise<Response>>;
  const status = (code: number) => async () => new Response(null, { status: code });

  beforeEach(() => {
    [next, size, asked] = [async () => TAKEN, 10, []];
    site = { "/feedback": status(204), [PICTURE]: status(204), [DELETE]: status(204) };
    vi.stubGlobal("fetch", (path: string, { headers = {}, body }: { headers?: Record<string, string>; body: unknown }) => { asked.push({ path, headers, body: body instanceof URLSearchParams ? Object.fromEntries(body) : body }); return site[path]!(); });
    feedback = new Feedback("the-account", new ReportPicture({ sharing: () => true, takePicture: () => next(), png: async (shown) => new Blob([pixelsOf(shown), new Uint8Array(size)]) }));
    feedback.open(SOURCE, () => ({ ...SOURCE, stage: "reading" }));
    feedback.write("It broke");
  });
  const take = () => feedback.picture.take({ seconds: 0, sound: false });
  const paths = () => asked.map(({ path }) => path);
  const shown = () => feedback.current();

  it("goes after its report, with the report's id and the account beside it, and is forgotten", async () => {
    await take();
    feedback.picture.draw([0, 0], [0, 0]);
    const expected = pixelsOf(feedback.picture.current() as Shown);
    await feedback.send();
    expect(paths()).toEqual(["/feedback", PICTURE]);
    const [report, picture] = asked as unknown as [{ body: { id: string } }, { headers: Record<string, string>; body: Blob }];
    expect(picture.headers).toEqual({ "content-type": "image/png", "leafpeek-account": "the-account", "leafpeek-report": report.body.id });
    expect(new Uint8ClampedArray(await picture.body.arrayBuffer()).subarray(0, 8)).toEqual(expected);
    expect(shown()).toMatchObject({ step: "sent", words: "", after: null, leftOut: false, picture: { step: "closed" } });
    await feedback.sendPicture();
    expect(paths()).toHaveLength(2);
  });

  it("brings its own view and look into the details, and what else holds at that moment", async () => {
    expect(shown().details).toEqual({ format: 1, ai_may_read: true, site: "abc", reader: "r1", browser: "A browser", stage: "before", trouble: "no window" });
    await take();
    expect(shown().details).toMatchObject({ stage: "reading", picture: [2, 1], values: { level: { value: 42 } }, look: { width: 2, per_second: 4 } });
    const before = shown().details;
    feedback.picture.draw([0, 0], [1, 0]);
    feedback.open({ ...SOURCE, site: "newer" }); // as when the site has a new version
    expect(shown().details).toBe(before);
    await feedback.send();
    expect(JSON.parse((asked[0]!.body as Record<string, string>).details!)).toEqual(JSON.parse(JSON.stringify(before)));
  });

  it("holds the mark for an AI assistant at the official site alone, as its report", async () => {
    for (const official of [true, false]) {
      feedback.open({ ...SOURCE, official });
      await take();
      expect(shown().details.ai_may_read).toBe(official ? true : undefined);
    }
  });

  it("does not go with an idea, and is gone when the player chooses that", async () => {
    await take();
    feedback.choose("idea");
    expect(shown()).toMatchObject({ picture: { step: "closed" }, leftOut: false });
    await take(); // no button of the page does this
    await feedback.send();
    expect(paths()).toEqual(["/feedback"]);
  });

  it("holds the report back while it is counted down or a part is chosen, but not when LeafPeek knew nothing: then the report goes alone", async () => {
    let settle: (answer: PictureAnswer) => void = () => undefined;
    next = () => new Promise((go) => { settle = go; });
    const over = take();
    expect(maySend(shown())).toBe(false);
    await feedback.send();
    settle(TAKEN);
    await over;
    feedback.picture.add(true);
    expect(maySend(shown())).toBe(false);
    await feedback.send();
    expect(asked).toEqual([]);
    next = async () => ({ ...TAKEN, found: false });
    await take();
    expect(maySend(shown())).toBe(true);
    await feedback.send();
    expect([paths(), shown().after]).toEqual([["/feedback"], null]);
  });

  it("holds the report back too while another part is chosen in the place of the one that is there, also when LeafPeek knew nothing; kept or drawn anew, it goes", async () => {
    for (const found of [true, false]) {
      next = async () => ({ ...TAKEN, found });
      for (const goOn of [() => feedback.picture.add(false), () => feedback.picture.draw([1, 0], [1, 0])]) {
        asked = [];
        feedback.write("It broke");
        await take();
        feedback.picture.add(true);
        feedback.picture.draw([0, 0], [0, 0]);
        expect(maySend(shown())).toBe(true);
        feedback.picture.add(true);
        expect(maySend(shown())).toBe(false);
        await feedback.send();
        expect(asked).toEqual([]);
        goOn();
        const expected = pixelsOf(feedback.picture.current() as Shown);
        await feedback.send();
        expect(paths()).toEqual(["/feedback", PICTURE]);
        expect(new Uint8ClampedArray(await (asked[1]!.body as Blob).arrayBuffer()).subarray(0, 8)).toEqual(expected);
      }
    }
  });

  it("that is left out is said to be so, with whose details still go", async () => {
    await take();
    feedback.picture.drop();
    expect(shown()).toMatchObject({ leftOut: true, picture: { step: "closed" }, details: { picture: [2, 1] } });
    await feedback.send();
    expect([paths(), shown().leftOut]).toEqual([["/feedback"], false]);
  });

  it("that is too large sends nothing at all, until it is another", async () => {
    await take();
    size = 2_600_000;
    await feedback.send();
    expect([asked, shown()]).toMatchObject([[], { step: "writes", tooLarge: true, words: "It broke", picture: { step: "taken" } }]);
    size = 10;
    feedback.picture.draw([0, 0], [0, 0]);
    expect(shown().tooLarge).toBe(false);
    await feedback.send();
    expect(paths()).toEqual(["/feedback", PICTURE]);
  });

  it("does not go when its report was not saved, and is still there", async () => {
    await take();
    for (const given of [status(503), limit("account")]) {
      site["/feedback"] = given;
      await feedback.send();
      expect(shown()).toMatchObject({ words: "It broke", picture: { step: "taken" }, after: null });
    }
    expect(paths()).toEqual(["/feedback", "/feedback"]);
  });

  it.each<[string, () => Promise<Response>, string]>([
    ["no room", limit("site"), "no room"], ["a refusal", status(422), "not taken"], ["a report that is too old", status(409), "not taken"], ["503", status(503), "failed"], ["the firewall", status(403), "failed"],
    ["no answer", async () => { throw new TypeError("Failed to fetch"); }, "failed"],
  ])("%s: the report is saved, and the page says what became of the picture", async (_, given, after) => {
    site[PICTURE] = given;
    await take();
    await feedback.send();
    expect(shown()).toMatchObject({ step: "sent", words: "", after });
  });

  describe("of which nobody knows whether it was saved", () => {
    beforeEach(async () => {
      site[PICTURE] = status(503);
      await take();
      await feedback.send();
      expect(shown().after).toBe("failed");
      asked.length = 0;
    });

    it("can be sent again for the same report; before that nothing else goes", async () => {
      feedback.write("more");
      await feedback.send();
      expect([shown().words, asked]).toEqual(["", []]);
      await feedback.sendPicture();
      expect(shown().after).toBe("failed");
      site[PICTURE] = status(204);
      await feedback.sendPicture();
      expect([paths(), new Set(asked.map(({ headers }) => headers["leafpeek-report"])).size, shown().after]).toEqual([[PICTURE, PICTURE], 1, null]);
    });

    it("can be left out, and the site is asked to delete it", async () => {
      await feedback.leavePictureOut();
      expect(asked).toEqual([{ path: DELETE, headers: {}, body: { account: "the-account", id: expect.any(String) } }]);
      expect(shown().after).toBe("left out");
      await feedback.sendPicture();
      expect(asked).toHaveLength(1);
    });

    it("is said to be perhaps there when the site does not say that it was deleted", async () => {
      site[DELETE] = status(503);
      await feedback.leavePictureOut();
      expect(shown().after).toBe("unknown");
    });

    it("is forgotten when the player leaves the page, which says so once when they come back", async () => {
      feedback.drop();
      feedback.open(SOURCE);
      expect(shown()).toMatchObject({ step: "sent", after: "unknown" });
      await feedback.sendPicture();
      expect(asked).toEqual([]);
      feedback.drop();
      feedback.open(SOURCE);
      expect(shown()).toMatchObject({ step: "writes", after: null });
    });
  });

  it("is gone when the player leaves the page, with its countdown, and the words stay", async () => {
    await take();
    feedback.drop();
    expect(shown()).toMatchObject({ words: "It broke", picture: { step: "closed" }, leftOut: false });
    let settle: (answer: PictureAnswer) => void = () => undefined;
    next = () => new Promise((go) => { settle = go; });
    const over = take();
    feedback.drop();
    settle(TAKEN);
    await over;
    expect(shown().picture).toEqual({ step: "closed" });
  });

  it("that is on its way when the player leaves the page still arrives, and is not kept for another try when it does not", async () => {
    for (const [code, after] of [[204, null], [503, "unknown"]] as const) {
      const arrives = Promise.withResolvers<Response>();
      site[PICTURE] = () => arrives.promise;
      feedback.open(SOURCE);
      feedback.write("It broke");
      await take();
      const sending = feedback.send();
      await expect.poll(() => shown().after).toBe("sends");
      feedback.drop();
      arrives.resolve(new Response(null, { status: code }));
      await sending;
      expect(shown().after).toBe(after);
      asked.length = 0;
      await feedback.sendPicture();
      expect(asked).toEqual([]);
    }
  });
});
