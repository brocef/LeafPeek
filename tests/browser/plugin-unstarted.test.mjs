// A frame that the browser refuses, in each browser: the reader says after a few looks that it does not seem to start, and takes that back when the very same frame may start after all. What the player reads then, in LeafPeek's whole
// reader, stands in party-quester-in-a-page.test.mjs. tests/reader_page/plugin-unstarted.js plays the page.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { FRAME, pluginFiles } from "../../tools/plugin-files.mjs";
import { policyOf } from "../../tools/reader-page.mjs";
import { CHROMIUM, OTHERS, without } from "./other-browsers.mjs";
import { folderFor, givenOut, noLibrary, pageWith } from "./page.mjs";
import { filesWith, READER } from "./plugins.mjs";

const ALLOWED = `reader/allowed/${FRAME}`;

for (const browser of [CHROMIUM, ...OTHERS]) {
  test(`a frame that the page's policy refuses is told of within seconds, and no more once it may start, in ${browser.name}`, { skip: noLibrary() || without(browser) }, async (t) => {
    // Without tells.js, which fails a test over anything that could not be loaded: Firefox says so of the frame that is refused here on purpose
    const files = { ...filesWith("plugin-unstarted.js"), "index.html": pageWith("/plugin-unstarted.js", "<body>"), [ALLOWED]: pluginFiles()[FRAME] };
    const policies = (address, host) => policyOf(address, host, files)?.replace(address.endsWith("index.html") ? `; frame-src ${host}/${READER}${FRAME}` : /$^/, "") ?? null;
    const page = await givenOut(t, files, { policies });
    const { where, what: { seconds, looks, ...told } } = await page.visit(join(folderFor(t), "profile"), () => page.get(), { start: browser.start(browser.program) });
    assert.equal(where, "/told");
    t.diagnostic(`told after ${seconds.toFixed(1)} s and ${looks} looks`);
    // Fifteen looks where the browser says nothing of the frame, so this shows as well that each browser says something when a policy refuses it
    assert.equal(looks, 5);
    assert.deepEqual(told, { said: [true, false], refused: true, runs: true });
  });
}
