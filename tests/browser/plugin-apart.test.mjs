// What two plugins that run shut in share with each other, in each browser, and what the reader says of it (web/library/src/reader/plugins/keeps-apart.ts).
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { certificate } from "./certificate.mjs";
import { CHROMIUM, OTHERS, without } from "./other-browsers.mjs";
import { folderFor, givenOut, noLibrary, script, scripts } from "./page.mjs";
import { filesWith } from "./plugins.mjs";

/** In WebKit all plugins have the same `caches`. So plugins from files are not loaded there. When this changes in a new WebKit, docs/browser-reader.md and docs/compatibility.md have to say so. */
const SHARED = { Chromium: [], Firefox: [], WebKit: ["caches"] };
/** What not even two ordinary workers of one page share there. */
const ABSENT = { Chromium: [], Firefox: ["storage buckets"], WebKit: ["storage buckets"] };

for (const browser of [CHROMIUM, ...OTHERS]) {
  const { name, program, start } = browser;
  for (const [over, make] of [["http", () => undefined], ["https", certificate]]) {
    test(`what two plugins share in ${name} over ${over}`, { skip: noLibrary() || without(browser, over === "https") }, async (t) => {
      const files = { ...filesWith("plugin-apart.js"), ...scripts("shares.js"), "shares-control.js": `${script("shares.js")}\nonmessage = async ({ data }) => postMessage(data === null ? await leaves() : await finds(data, true));` };
      const secure = make(), page = await givenOut(t, files, { secure });
      const { what: { apart, frames, plugins, control } } = await page.visit(join(folderFor(t), "profile"), () => page.get(), { start: start(program, secure) });
      const got = (found) => Object.keys(found).filter((way) => found[way].startsWith("got"));
      assert.deepEqual(got(plugins), SHARED[name]);
      assert.deepEqual(Object.keys(control).filter((way) => !got(control).includes(way)), ABSENT[name]);
      assert.equal(apart, SHARED[name].length === 0);
      assert.equal(frames, 0); // the one that was made for the question is gone
    });
  }
}
