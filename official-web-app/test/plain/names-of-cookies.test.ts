// Which of a browser's cookies count (shared/names-of-cookies.ts). The names stand here in full: a browser that is signed in must still be so after an update.
import { describe, expect, it } from "vitest";
import { isWhole, outward, readCookies } from "../../shared/names-of-cookies.ts";

const [ANN, BOB] = ["a".repeat(32), "0123456789abcdef".repeat(2)];
const ATTEMPTS = { "__Host-leafpeek-code-verifier": "v", "__Host-leafpeek-flows-code-verifier": "w", "__Host-leafpeek-flow-0a1b2c3d-code-verifier": "x" };
function read(cookies: Record<string, string>) {
  const { text, library, left } = readCookies(Object.entries(cookies).map(([name, value]) => ({ name, value })));
  return { text, library: Object.fromEntries(library), left };
}

describe("what counts", () => {
  it("is the sign-in that -now names, whole or in pieces, under the library's names; the others are left over", () => {
    expect(read({ "__Host-leafpeek-now1": BOB, [`__Host-leafpeek-in1-${ANN}`]: "ann", [`__Host-leafpeek-in1-${BOB}`]: "bob", "__Host-leafpeek.0": "old" }))
      .toEqual({ text: BOB, library: { "__Host-leafpeek": "bob" }, left: [`__Host-leafpeek-in1-${ANN}`, "__Host-leafpeek.0"] });
    expect(read({ [`__Host-leafpeek-in1-${BOB}.0`]: "b", [`__Host-leafpeek-in1-${BOB}.1`]: "ob", [`__Host-leafpeek-in1-${ANN}.0`]: "ann", "__Host-leafpeek-now1": BOB }))
      .toEqual({ text: BOB, library: { "__Host-leafpeek.0": "b", "__Host-leafpeek.1": "ob" }, left: [`__Host-leafpeek-in1-${ANN}.0`] });
  });

  it("is nothing when -now names a sign-in that is gone", () => {
    expect(read({ "__Host-leafpeek-now1": BOB, "__Host-leafpeek": "old" })).toEqual({ text: BOB, library: {}, left: ["__Host-leafpeek"] });
  });

  it.each<Record<string, string>>([{ "__Host-leafpeek": "old" }, { "__Host-leafpeek.0": "o", "__Host-leafpeek.1": "ld" }])("without -now is a sign-in from before there were such names: %o", (old) => {
    expect(read({ ...old, [`__Host-leafpeek-in1-${ANN}`]: "ann" })).toEqual({ text: null, library: old, left: [`__Host-leafpeek-in1-${ANN}`] });
  });

  it.each(["", "a", `${BOB}0`, BOB.toUpperCase(), `${BOB.slice(1)}.`, `${BOB.slice(1)}\n`])("with a -now that is no such text (%j) is as without one, which is not cleared", (text) => {
    expect(read({ "__Host-leafpeek-now1": text, "__Host-leafpeek": "old" })).toEqual({ text: null, library: { "__Host-leafpeek": "old" }, left: [] });
  });

  it("is nothing with another number, as after the site went back and forward again", () => {
    expect(read({ "__Host-leafpeek-now2": ANN, [`__Host-leafpeek-in2-${ANN}`]: "ann", [`__Host-leafpeek-in2-${ANN}.0`]: "ann", "__Host-leafpeek": "bob" }))
      .toEqual({ text: null, library: { "__Host-leafpeek": "bob" }, left: ["__Host-leafpeek-now2", `__Host-leafpeek-in2-${ANN}`, `__Host-leafpeek-in2-${ANN}.0`] });
  });

  it("are the attempts too, in each of the library's three names, and nothing else that only looks like ours", () => {
    expect(read({ ...ATTEMPTS, "__Host-leafpeek-user": "u", "__Host-leafpeeks": "s", "__host-leafpeek": "l", "__Host-leafpeek.x": "x", leafpeek: "n" })).toEqual({ text: null, library: ATTEMPTS, left: [] });
  });

  it.each(["-a b-code-verifier", "-é-code-verifier", "-user-code-verifier", "-flow-short-code-verifier", `-flow-${"a".repeat(65)}-code-verifier`, "-flow-0a1b 2c3d-code-verifier", "-xcode-verifier"])(
    "is no attempt that is called %j", (name) => { expect(read({ [`__Host-leafpeek${name}`]: "v" })).toEqual({ text: null, library: {}, left: [] }); });
});

it("the browser's names are the library's with the text of the sign-in, and those of an attempt stay as they are", () => {
  expect(["__Host-leafpeek", "__Host-leafpeek.0", "__Host-leafpeek.12"].map((name) => outward(name, BOB))).toEqual(["", ".0", ".12"].map((piece) => `__Host-leafpeek-in1-${BOB}${piece}`));
  for (const name of ["__Host-leafpeek", "__Host-leafpeek.0"]) expect(outward(name, null)).toBe(name);
  for (const name of Object.keys(ATTEMPTS)) expect(outward(name, BOB)).toBe(name);
});

it("a sign-in is whole with all its pieces, and not with some of them", () => {
  const value = `base64-${Buffer.from(JSON.stringify({ access_token: "a", user: { name: "Zoë" } })).toString("base64url")}`;
  const pieces = [value.slice(0, 20), value.slice(20, 40), value.slice(40)];
  const of = (cookies: string[]) => isWhole(new Map(cookies.map((piece, place) => [`__Host-leafpeek.${place}`, piece])));
  expect([isWhole(new Map([["__Host-leafpeek", value]])), of(pieces)]).toEqual([true, true]);
  expect([isWhole(new Map()), of(pieces.slice(0, 1)), of(pieces.slice(0, 2)), isWhole(new Map([["__Host-leafpeek.1", pieces[1]!], ["__Host-leafpeek.2", pieces[2]!]]))]).toEqual([false, false, false, false]);
});
