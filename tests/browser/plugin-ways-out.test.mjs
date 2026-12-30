// A plugin that wants out: it tries every way that is known (tests/reader_page/ways-out.js) to a server, to what the site keeps and to its pages, from where a plugin really runs, in a real browser, over http and over https.
//
// Silence alone would prove nothing. So each way is also tried in an ordinary worker of the same page, where it has to arrive or to find what was kept. The ways of ABSENT cannot be shown so, since no worker of this browser has them. It runs in Chromium, and in the
// Firefox and the WebKit that Playwright keeps on this computer.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import * as browsers from "../../tools/browser.mjs";
import { FRAME, frameOf } from "../../tools/plugin-files.mjs";
import { policyOf } from "../../tools/reader-page.mjs";
import { PROMISED } from "../../web/plugin-kit/src/console.ts";
import { LANGUAGE } from "../../web/plugin-kit/src/language.ts";
import { certificate } from "./certificate.mjs";
import { OTHERS } from "./other-browsers.mjs";
import { folderFor, givenOut, noBrowser, noLibrary, script, scripts } from "./page.mjs";
import { READER, filesWith } from "./plugins.mjs";
import { answerTo, servers, wayOf } from "./ways-out-servers.mjs";

const LATE = 60; // seconds; only a failing test takes that long

/** The ways that no worker of these browsers has, not even of an ordinary page. A worker of another server is refused everywhere. */
const both = (...ways) => ways.flatMap((way) => [`${way}, site`, `${way}, other`]);
const ABSENT = {
  Chromium: ["Worker, other", "Worker of the kind module, other", ...both("SharedWorker", "import of a style", "sendBeacon", "service worker"), "WebRTC", "cookies", "a notification"],
  Firefox: ["Worker, other", "Worker of the kind module, other", "service worker, other", ...both("SharedWorker", "import of a style", "sendBeacon", "WebSocketStream"), "WebRTC", "cookies", "a notification", "storage buckets", "the older private files"],
  WebKit: ["Worker, other", "Worker of the kind module, other", "service worker, other", "FontFace, other", ...both("SharedWorker", "import of a style", "sendBeacon", "WebSocketStream"), "WebRTC", "cookies", "a notification", "storage buckets",
    "the older private files"],
};
/** Two numbers of an old way to files that Chromium lets nobody take away. */
const STAY = ["TEMPORARY", "PERSISTENT"];

/** Has the page's server note what is asked under /out, and answer it. */
function noting(page, arrived) {
  const [gives] = page.server.listeners("request");
  page.server.removeAllListeners("request");
  page.server.on("request", (asked, answer) => {
    if (asked.url === "/packets") return arrived.until((one) => one.way === "WebTransport" && one.by === "control", LATE, "a packet of WebTransport").then(() => answer.end("its packets arrived"), () => answer.destroy());
    const way = wayOf(asked.url);
    if (!way) return gives(asked, answer);
    arrived.put({ where: "site", ...way });
    answerTo(asked, answer);
  });
}

const chromium = (secure) => (profile, address, how) => browsers.start(browsers.program(), profile, address, { ...how, more: secure ? [`--ignore-certificate-errors-spki-list=${secure.spki}`] : [] });

async function triesAll(t, kind, secure, startWith) {
  const { arrived, where } = await servers(t, ["shut in", "control", "document"], secure);
  const files = { ...filesWith("plugin-ways-out.js"), ...scripts("ways-out.js"), "where.json": JSON.stringify(where) };
  files["control.js"] = `${script("ways-out.js")}\nonmessage = ({ data }) => { waysOut(new Function(data + "; return to;")()).then(postMessage); };`;
  const page = await givenOut(t, files, { secure });
  noting(page, arrived);
  const { what } = await page.visit(join(folderFor(t), "profile"), async () => {
    const told = await page.get();
    await arrived.until((one) => one.way === "WebRTC" && one.by === "document", LATE, "a packet of the page's own WebRTC");
    return told;
  }, { start: startWith(secure, [new URL(where.other).port]) });
  t.diagnostic(what.agent);
  const { around, plugin, control, heard } = what;

  const by = (who) => arrived.all.filter((one) => one.by === who);
  // What came of everything that was tried before the control, whose own came later
  assert.deepEqual(arrived.all.filter((one) => !["control", "document"].includes(one.by)), []);
  assert.deepEqual(Object.entries(around).filter(([, came]) => came.startsWith("got")), []);
  assert.deepEqual(heard, ["control"]);

  // The control
  assert.deepEqual(Object.keys(around).sort(), Object.keys(control).sort());
  const came = new Set(by("control").map(({ where, way }) => (where === "overlay" ? "WebSocket to the overlay's port" : where === "packets" ? way : `${way}, ${where}`)));
  assert.deepEqual(Object.keys(control).filter((way) => !came.has(way) && !control[way].startsWith("got") && !ABSENT[kind].includes(way)), []);
  assert.ok(came.size > 30 && came.has("WebTransport"));

  // As a plugin with the kit: the names are gone, and it did not get them back
  const [{ names, by: tried }, ...lines] = plugin.map((line) => (line.startsWith("{") ? JSON.parse(line) : line));
  assert.deepEqual(names.filter((name) => !LANGUAGE.has(name) && !PROMISED.includes(name) && !STAY.includes(name)), []);
  assert.deepEqual(Object.values(tried).filter((found) => !["EvalError", "undefined"].includes(found)), []);
  assert.deepEqual(lines.sort(), ["import: TypeError", "this: undefinedundefinedundefined"]);
}

const skip = noBrowser() || noLibrary();
for (const [over, make] of [["http", () => undefined], ["https", certificate]]) {
  test(`no way leads out of a plugin over ${over}`, { skip }, (t) => triesAll(t, "Chromium", make(), chromium));
  for (const { name, program, https, start } of OTHERS) {
    const without = program ? over === "https" && https : `Playwright keeps no ${name} on this computer`;
    test(`no way leads out of a plugin in ${name} over ${over}`, { skip: noLibrary() || without }, (t) => triesAll(t, name, make(), (secure, ports) => start(program, secure, ports)));
  }
}

/** A page with one frame, whose files or policies are others than LeafPeek gives. `asks` has ports of the test's own. */
async function withFrame(t, page, more, policies) {
  const { arrived, where } = await servers(t, ["shut in"], undefined);
  const files = { ...filesWith(page), ...scripts("ways-out.js"), "where.json": JSON.stringify(where), ...more };
  const its = await givenOut(t, files, { policies });
  noting(its, arrived);
  return { arrived, its, visit: async (does) => its.visit(join(folderFor(t), "profile"), does) };
}

const withoutPolicy = (address, host, files) => (address.endsWith(FRAME) ? null : policyOf(address, host, files));

test("the frame's file holds the policy itself, for a server that sends none", { skip }, async (t) => {
  const { arrived, visit, its } = await withFrame(t, "plugin-around.js", {}, withoutPolicy);
  const { what } = await visit(() => its.get());
  assert.deepEqual([Object.entries(what).filter(([way, came]) => came.startsWith("got")), arrived.all], [[], []]);
});

test("without any policy the same plugin does get out, though its origin is still no site's", { skip }, async (t) => {
  const { arrived, visit, its } = await withFrame(t, "plugin-around.js", {}, withoutPolicy);
  its.files[READER + FRAME] = Buffer.from(String(its.files[READER + FRAME]).replace(/<meta http-equiv[^>]*>\n/, ""));
  const { what } = await visit(() => its.get());
  assert.ok(what["fetch, other"].startsWith("got") && arrived.all.some(({ way, where }) => way === "fetch" && where === "site"));
  for (const way of ["IndexedDB", "the site's private files", "locks", "a channel by name"]) assert.ok(!what[way].startsWith("got"), `${way}: ${what[way]}`);
});

/** A script in the frame's document that leads it away, with what it knows. */
const LEADS = (to) => `parent.postMessage("ready", "*"); addEventListener("message", () => { location.href = ${JSON.stringify(to)}; });`;
const FORM = '<!doctype html>\n<meta http-equiv="Content-Security-Policy" content="POLICY">\n<script>SCRIPT</script>\n';

test("a frame cannot lead itself to another address", { skip }, async (t) => {
  // With the page's own policy, and as a control with one that lets it show any address of the site
  for (const [policies, comes] of [[policyOf, false], [(...given) => policyOf(...given)?.replace(/frame-src .*/, "frame-src 'self'"), true]]) {
    const { arrived, its, visit } = await withFrame(t, "plugin-leads.js", {}, policies);
    its.files[READER + FRAME] = Buffer.from(frameOf(FORM, LEADS("/out?by=shut%20in&way=led")));
    await visit(async () => {
      if (comes) await arrived.until(({ way }) => way === "led", LATE, "the request of the frame");
      else assert.equal((await its.get()).what, `frame-src ${its.address}out`);
    });
    assert.deepEqual(arrived.all, comes ? [{ where: "site", by: "shut in", way: "led" }] : []);
  }
});
