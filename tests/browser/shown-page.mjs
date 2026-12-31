// LeafPeek's built web app in a browser, for the tests that measure where things stand in it. The files are those that LeafPeek gives out (leafpeek/host/web/app/), with its policy but for one word. A stand-in for the host
// shows what a test wants, and a page of the test's own holds the app in frames, measures it, and tells.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { program, start } from "../../tools/browser.mjs";
import { TREE } from "../../tools/program-parts.mjs";
import { filesIn, listening, typeOf } from "../../tools/reader-page.mjs";
import { TESTS, Told, afterwards, answered, bodyOf, closed, folderFor, killed } from "./page.mjs";

const LIMIT = 60; // seconds for one word of the browser; the first waits for it to start
const APP = filesIn(join(TREE, "leafpeek", "host", "web", "app")), LOOK = filesIn(join(TREE, "leafpeek", "look"));
/** What LeafPeek lets the page do, from its own server. */
const POLICY = /^const CSP: &str = "([^"]+)"/m.exec(readFileSync(join(TREE, "rust", "server", "src", "web_page.rs"), "utf8"))[1].replace(/\\\r?\n\s*/g, "");
assert.ok(POLICY.includes("frame-ancestors 'none'"));

export const plugin = (name, title, on = true, more = {}) => ({ name, title, short_title: title, on, problem: "", started: on, settings: { started: on }, own_page: false, groups: [], shapes: [], panel: [], web_panel: null,
  overview: null, data: null, explains: [], ...more });
const row = (text) => ({ type: "row", pieces: [{ text }] });
export const TITLES = ["Market Analyzer", "Progression Tracker"];
const WARNING = "No picture of the game for 5 seconds. Is its window minimised?";

/** The whole view: both cards, "What is read" with a fault or without, and the Debugger and one more plugin, on or off. The state's number stands in the Debugger's title.
 * @param short the short words of the fault, or nothing for none */
export function view(number, market, tracker, { short = "", others = true, warning = false, problems = ["", ""] } = {}) {
  const fault = short ? [{ text: "Row 5 from the top does not read, though nothing covers it.", do: "", short, told_by: [] }] : null;
  const read = { level: 41, exp: 244913, exp_percent: 75.53, hp: 1381, hp_max: 1381, mp: 985, mp_max: 1140, job: "Hunter", character_name: "Madeup" };
  return {
    picture: [1366, 768], scale: 1, status_bar: null, areas: { hp_text: [0, 0, 1, 1], minimap: [0, 0, 1, 1], player_shop: [0, 0, 1, 1] }, minimap_right: null,
    notices: warning ? [{ text: WARNING, tone: "warning" }] : [], notice: "", settings: {}, declarations: { core: [] }, reading: { state: "reading", reason: null, per_second: 4 }, icons: {},
    now: [{ panel: "player_shop", title: "Player shop", reads: fault ? null : "The seller's name and every row in sight are read.", unread: fault ?? [] }],
    values: Object.fromEntries(Object.entries(read).map(([name, value]) => [name, { value, age: null }])),
    plugins: [plugin("debugger", `Debugger ${number}`, others, { panel: others ? ["Stint 1, 24 min", "level_up 12 min ago", "mesos_gained 8 s ago"].map(row) : [] }),
      plugin("development", "Development", others, { panel: others ? ["No collection task waits", "0 reports today"].map(row) : [] }),
      plugin("market_analyzer", TITLES[0], true, { overview: market, problem: problems[0] }), plugin("progression_tracker", TITLES[1], true, { overview: tracker, problem: problems[1] })],
  };
}

/** Opens the test's own page, which measures the app. `next(shown)` shows a view once the page asks for the state with its number, or the one that is shown already; it gives what each frame measured, by its width.
 * @param own the folder of the test's page
 * @param how what the page is told at its start
 * @param more further words for the browser's start */
export async function measuring(t, own, how, first, more = []) {
  const measure = filesIn(join(TESTS, own)), told = new Told(), states = new Told(), asked = new Map();
  let shown = first, ended = false;
  const server = createServer(async (request, answer) => {
    const { url, method } = request, json = (what) => answered(answer, 200, JSON.stringify(what), { "Content-Type": "application/json" });
    asked.set(url, performance.now());
    if (method === "POST") {
      const body = await bodyOf(request);
      if (body !== null && url.startsWith("/measure/")) told.put({ well: url === "/measure/told", said: body.toString("utf8") });
      return answered(answer, 204);
    }
    if (url === "/view") return json(shown);
    if (url === "/measure/how") return json(how);
    if (url === "/measure/next") {
      const number = await states.next(3600).catch(() => null);
      return ended ? undefined : json(number);
    }
    const name = url === "/" ? "index.html" : url.slice(1), its = name.startsWith("measure/");
    const file = its ? measure[name.slice("measure/".length)] : Object.hasOwn(APP, name) ? APP[name] : ["look.css", "look.json", "mark.svg"].includes(name) ? LOOK[name] : undefined;
    if (file === undefined) return answered(answer, 404);
    // Only so that the test's own page can hold the app
    answered(answer, 200, file, { "Content-Type": typeOf(name), "Cache-Control": "no-store", ...(!its && Object.hasOwn(APP, name) && { "Content-Security-Policy": POLICY.replace("frame-ancestors 'none'", "frame-ancestors 'self'") }) });
  });
  const port = await listening(server), browser = start(program(), join(folderFor(t), "profile"), `http://127.0.0.1:${port}/measure/measure.html`, { more });
  void browser.ended.then((code) => told.put({ well: false, said: `the browser ended with ${code}` }));
  afterwards(t, () => closed(server)); // after the browser's end, also when that does not come
  afterwards(t, async () => {
    ended = true;
    states.put(null);
    await killed(browser);
  });
  const next = async (state) => {
    if (state) {
      shown = state.view;
      states.put(state.number);
    }
    const { well, said } = await told.next(LIMIT, () => {
      const last = [...asked].sort(([, one], [, other]) => one - other).slice(-6).map(([url, at]) => `${url} ${((performance.now() - at) / 1000).toFixed(1)} s ago`);
      return `The browser did not say within ${LIMIT} seconds how it looks. Last it asked for ${last.join(", ") || "nothing"}`;
    });
    assert.ok(well, said);
    return new Map(JSON.parse(said).map((frame) => [frame.width, frame]));
  };
  return { next };
}
