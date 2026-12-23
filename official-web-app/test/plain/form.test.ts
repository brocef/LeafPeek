// Reading a form that does not arrive whole. What else is refused, the routes' own tests show.
import { expect, it } from "vitest";
import { readForm } from "../../app/form.ts";

const sent = (body: BodyInit) => new Request("https://play.example/sign-out", {
  method: "POST", body, duplex: "half", headers: { "content-type": "application/x-www-form-urlencoded", "content-length": "900" },
} as RequestInit);

it("gives the fields of a form", async () => {
  expect(String(await readForm(sent("account=x&more=y")))).toBe("account=x&more=y");
});

it("a form whose connection is cut off is answered 400, and throws nothing for Next.js to print", async () => {
  const cut = new ReadableStream({ start: (body) => body.error(new Error("aborted")) });
  expect(await readForm(sent(cut))).toMatchObject({ status: 400 });
});
