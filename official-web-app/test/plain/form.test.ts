// Reading a form that does not arrive whole. What else is refused, the routes' own tests show.
import { expect, it } from "vitest";
import { readForm } from "../../app/form.ts";

const sent = (body: BodyInit, length: Record<string, string> = { "content-length": "900" }) => new Request("https://play.example/sign-out", {
  method: "POST", body, duplex: "half", headers: { "content-type": "application/x-www-form-urlencoded", ...length },
} as RequestInit);

it("gives the fields of a form", async () => {
  expect(String(await readForm(sent("account=x&more=y")))).toBe("account=x&more=y");
});

it("a form whose connection is cut off is answered 400, and throws nothing for Next.js to print", async () => {
  const cut = new ReadableStream({ start: (body) => body.error(new Error("aborted")) });
  expect(await readForm(sent(cut))).toMatchObject({ status: 400 });
});

it("a form that does not say how long it is, as Vercel may hand one on, is read up to the longest one of ours", async () => {
  expect(String(await readForm(sent("account=x", {})))).toBe("account=x");
  let given = 0;
  const endless = new ReadableStream({ pull: (body) => { given += 1; body.enqueue(new Uint8Array(400).fill(97)); } });
  expect(await readForm(sent(endless, {}))).toMatchObject({ status: 413 });
  expect(given).toBeLessThan(10);
});

it("a form may be longer where its address allows it, and no longer than that", async () => {
  const text = `words=${"x".repeat(59_994)}`;
  for (const length of [{}, { "content-length": "60000" }] as Record<string, string>[]) {
    expect((await readForm(sent(text, length), 60_000) as URLSearchParams).get("words")!.length).toBe(59_994);
    expect(await readForm(sent(text, length))).toMatchObject({ status: 413 });
  }
  expect(await readForm(sent(`${text}x`, {}), 60_000)).toMatchObject({ status: 413 });
});
