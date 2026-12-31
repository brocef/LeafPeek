// The overlay and a page in the browser, together: the program `leafpeek-overlay` with a made-up canvas, which is played line by line (`played_by_lines` in rust/overlay-program/tests/overlay.rs), so no window opens. The browser, the page and
// the library's end (web/library/src/overlay/) are the real ones, and everything stays on 127.0.0.1. A page there is not asked whether it may reach this computer, so nothing here shows the browser's question.
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { createServer } from "node:http";
import { homedir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { program, start } from "../../tools/browser.mjs";
import { TREE } from "../../tools/program-parts.mjs";
import { listening, typeOf } from "../../tools/reader-page.mjs";
import { TESTS, Told, afterwards, answered, bodyOf, closed, filesOf, folderFor, hasEnded, noBrowser, noLibrary, within } from "./page.mjs";

const RUST = join(TREE, "rust");
const LIMIT = 60; // seconds for one word of the overlay or of a page; only a failing test takes that long
const VERSION = /^version = "([^"]+)"/m.exec(readFileSync(join(RUST, "Cargo.toml"), "utf8"))[1];
const PAGE = readFileSync(join(TESTS, "overlay_link", "page.html")), LIBRARY = filesOf("/library/");
const FINISH = "Finish in your browser: press Connect the overlay.", MARK = "a mark on the game";

const own = join(homedir(), ".cargo", "bin", process.platform === "win32" ? "cargo.exe" : "cargo");
const CARGO = existsSync(own) ? own : "cargo";
const skip = noBrowser() || noLibrary() || (spawnSync(CARGO, ["--version"], { cwd: RUST, stdio: "ignore" }).status === 0 ? false : "there is no cargo on this computer, which builds the overlay (CONTRIBUTING.md)");

let made;
/** The test program that holds the made-up canvas, built once. */
function overlayProgram() {
  if (made) return made;
  const words = ["test", "--locked", "--quiet", "-p", "leafpeek-overlay-program", "--test", "overlay", "--no-run", "--message-format=json"];
  const done = spawnSync(CARGO, words, { cwd: RUST, encoding: "utf8", maxBuffer: 2 ** 30, stdio: ["ignore", "pipe", "inherit"] });
  assert.equal(done.status, 0);
  const built = done.stdout.split("\n").filter((line) => line.startsWith("{")).map((line) => JSON.parse(line));
  return (made = built.find(({ target, executable }) => target?.name === "overlay" && executable).executable);
}

/** What a host shows whose one plugin has a card with a button and a mark on the game. */
const VIEW = {
  picture: [2732, 1592], scale: 2, status_bar: null, areas: {}, minimap_right: null, notices: [], text_size: 1, share: { surface: "window" },
  plugins: [{ name: "Tracker", title: "Tracker", on: true, problem: "", web_panel: null, overview: null, data: null, explains: [],
    shapes: [{ shape: "outline", x: 100, y: 156, width: 40, height: 40, tone: "good" }, { shape: "label", x: 100, y: 200, text: MARK, tone: "neutral", mark: "none", size: 12 }],
    panel: [{ type: "row", pieces: [{ text: "some EXP" }], mono: true, mark: "none", tone: "neutral" }, { type: "row", pieces: [{ button: "Reset", id: "reset" }] }] }],
};

/** The page's own server, whose page shows this view. `next` gives what the page told, and `does` has it do something. */
async function aSite(t, view = VIEW) {
  const told = new Told(), todo = new Told(), its = { port: 0 };
  let ended = false;
  const server = createServer(async (asked, answer) => {
    if (asked.method === "POST") {
      const body = await bodyOf(asked);
      if (body !== null) told.put(JSON.parse(body));
      return answered(answer, 200);
    }
    const gives = (body, name) => answered(answer, 200, body, { "Content-Type": typeOf(name), "Cache-Control": "no-store" });
    if (asked.url === "/") return gives(PAGE, "page.html");
    if (asked.url === "/given.json") return gives(JSON.stringify({ port: its.port, view }), "given.json");
    if (asked.url === "/next") {
      const what = await todo.next(3600).catch(() => "");
      return ended ? undefined : gives(what, "next.txt");
    }
    return Object.hasOwn(LIBRARY, asked.url) ? gives(LIBRARY[asked.url], asked.url) : answered(answer, 404);
  });
  its.address = `http://127.0.0.1:${await listening(server)}`;
  its.toldUntil = async (what) => {
    const found = [];
    while (found.at(-1)?.what !== what) found.push(await told.next(LIMIT));
    return found;
  };
  /** The next thing the page tells, which must be this. */
  its.next = async (what) => {
    const { what: which, ...more } = await told.next(LIMIT);
    assert.equal(which, what, JSON.stringify(more));
    return more;
  };
  its.does = (what) => todo.put(what);
  its.ends = async () => {
    ended = true;
    todo.put("");
    await closed(server);
  };
  afterwards(t, its.ends);
  return its;
}

/** Opens an address in a browser with a new profile of its own, which is closed after the test. */
function opens(t, address) {
  const browser = start(program(), join(folderFor(t), "profile"), address);
  afterwards(t, async () => {
    browser.kill();
    assert.ok(await hasEnded(browser));
  });
}

async function freePort() {
  const server = createServer(), port = await listening(server);
  await closed(server);
  return port;
}

/** The overlay for this page's address. */
async function theOverlay(t, page) {
  const file = overlayProgram(), folder = join(folderFor(t), "leafpeek"), port = await freePort(), all = [];
  const said = { drawn: new Told(), opens: new Told(), says: new Told() };
  mkdirSync(folder);
  const overlay = spawn(file, ["--ignored", "--exact", "played_by_lines", "--nocapture"], { stdio: ["pipe", "pipe", "pipe"], env: { ...process.env, LEAFPEEK_PLAYED_FOLDER: folder, LEAFPEEK_PLAYED_PAGE: page, LEAFPEEK_PLAYED_PORT: String(port) } });
  overlay.stdin.on("error", () => {}); // it has ended, which its exit code tells
  const over = new Promise((settle) => { overlay.once("close", (code, signal) => settle(code ?? signal)); });
  let left = "";
  overlay.stderr.setEncoding("utf8").on("data", (text) => all.push(text));
  overlay.stdout.setEncoding("utf8").on("data", (text) => {
    all.push(text);
    const lines = (left + text).split("\n");
    left = lines.pop();
    for (const line of lines) {
      const [, what, more] = /\|(\w+) (.*)$/.exec(line) ?? []; // the first one stands behind the test's name
      if (what) said[what].put(JSON.parse(more));
    }
  });
  void over.then(() => Object.values(said).forEach((one) => one.put(null)));
  afterwards(t, async () => {
    overlay.kill("SIGKILL");
    await within(over, "the overlay's end");
  });
  return {
    port, folder,
    /** The next thing of this kind that fits. What of the kind comes before it is passed over. */
    async until(wanted, fits = () => true) {
      for (;;) {
        const told = await said[wanted].next(LIMIT, () => `the overlay told nothing of the kind ${wanted} that fits: ${all.join("")}`);
        assert.notEqual(told, null, `the overlay ended: ${all.join("")}`);
        if (fits(told)) return told;
      }
    },
    does: (line) => overlay.stdin.write(`${line}\n`),
    async ends() {
      overlay.stdin.write("stop\n");
      assert.equal(await over, 0, all.join(""));
    },
    keys: () => JSON.parse(readFileSync(join(folder, "overlay-page.json"), "utf8")),
  };
}

test("a page joins by the address that the overlay opened", { skip }, async (t) => {
  // The whole way: the file that leads on, the code, the view, a click, the page loaded again, and the overlay's end
  const site = await aSite(t), ours = await theOverlay(t, site.address);
  site.port = ours.port;
  const opened = await ours.until("opens"), address = await ours.until("says", (text) => text.includes("#/overlay/"));
  assert.ok(opened.startsWith("file:"), opened);
  const [, code] = /#\/overlay\/(\S+)/.exec(address);
  await ours.until("drawn", (words) => words.includes(FINISH));
  opens(t, opened);
  const joined = await site.next("joined");
  await ours.until("drawn", (words) => words.includes(MARK));
  ours.does("press Reset");
  assert.equal((await site.next("host")).message.type, "text_size"); // the overlay says its own at the first view
  assert.deepEqual((await site.next("host")).message, { type: "click", plugin: "Tracker", id: "reset" });
  site.does("nothing");
  const without = await ours.until("drawn", (words) => !words.includes(MARK));
  assert.ok(without.includes(`Share the game on ${site.address.replace("http://", "")} to start.`), without);
  site.does("reload");
  const again = (await site.toldUntil("joined")).at(-1);
  await ours.until("drawn", (words) => words.includes(MARK));
  await ours.ends();
  const key = ours.keys()[site.address];
  assert.equal(joined.address, `${site.address}/#/overlay`);
  assert.ok(!JSON.stringify(joined).includes(code));
  assert.deepEqual([joined.permission, joined.reached, joined.kept, joined.overlay], ["prompt", true, key, VERSION]);
  assert.deepEqual([again.stage, again.reached], ["joined", true]);
  // The overlay takes its text size back as it goes, the page does so once more, and then says that it is gone
  const last = await site.toldUntil("apart"), apart = last.pop();
  assert.deepEqual(last.slice(-2).map(({ message }) => message), Array(2).fill({ type: "text_size", size: null }));
  assert.equal(apart.why, "lost");
  const log = readFileSync(join(ours.folder, "logs", "overlay.log"), "utf8");
  assert.ok(!log.includes(code) && !log.includes(key));
  assert.doesNotMatch(log, /refused|failed/);
});

test("a page that is newer than the overlay leaves out what the overlay does not know", { skip }, async (t) => {
  // Version 2 is made up. This page's list ends at version 1 too, so it takes for new what the list does not name. A row with such a field or word goes whole, since the rest of it could say something
  // wrong, and has one notice together with the new part beside it
  const [plugin] = VIEW.plugins, [first, ...rest] = plugin.panel;
  const panel = [first, { type: "row", pieces: [{ text: "Not known" }], indent: 2, tone: "shining" }, { type: "gauge", value: 5, label: "Not known" }, ...rest], shapes = [{ shape: "circle", x: 5, y: 5, text: "Not known" }, ...plugin.shapes];
  const site = await aSite(t, { ...VIEW, elements: 2, plugins: [{ ...plugin, from: "leafpeek", panel, shapes }] }), ours = await theOverlay(t, site.address);
  site.port = ours.port;
  const [address] = /\S+\/#\/overlay\/\S+/.exec(await ours.until("says", (text) => text.includes("#/overlay/")));
  opens(t, address);
  await site.next("joined");
  const drawn = await ours.until("drawn", (words) => words.includes(MARK));
  for (const known of ["some EXP", "Reset", "Needs a newer overlay"]) assert.ok(drawn.includes(known), drawn);
  assert.equal(drawn.split("Needs a newer overlay").length, 2, drawn);
  assert.ok(!drawn.includes("Not known") && !drawn.includes("Needs a newer LeafPeek"), drawn); // the second one is the overlay's own word for a part that reaches it and that it cannot read
  await ours.ends();
});

test("a plugin from a file that stands in for one of LeafPeek's has the sign on the overlay, and the other has none", { skip }, async (t) => {
  const [plugin] = VIEW.plugins, standsIn = { ...plugin, name: "market_analyzer", title: "Market Analyzer", short_title: "Market", from: "file" };
  const site = await aSite(t, { ...VIEW, elements: 1, plugins: [{ ...plugin, name: "tracker", from: "leafpeek" }, standsIn] }), ours = await theOverlay(t, site.address);
  site.port = ours.port;
  const [address] = /\S+\/#\/overlay\/\S+/.exec(await ours.until("says", (text) => text.includes("#/overlay/")));
  opens(t, address);
  await site.next("joined");
  const drawn = await ours.until("drawn", (words) => words.includes(MARK));
  assert.equal(drawn.split("file · Market").length - 1, 2, drawn); // its card and its chip
  assert.ok(drawn.includes("Tracker") && !drawn.includes("file · Tracker"), drawn);
  await ours.ends();
});

test("another site in the same browser gets nothing", { skip }, async (t) => {
  // The browser itself names the page in `Origin`. This one even has the right code, and loses nothing of it: the overlay's own page can still use it
  const [site, other] = [await aSite(t), await aSite(t)], ours = await theOverlay(t, site.address);
  site.port = other.port = ours.port;
  const [address] = /\S+\/#\/overlay\/\S+/.exec(await ours.until("says", (text) => text.includes("#/overlay/")));
  opens(t, address.replace(site.address, other.address));
  const refused = await other.next("apart");
  opens(t, address);
  await site.next("joined");
  await ours.ends();
  assert.deepEqual([refused.kept, refused.overlay, refused.address, refused.reached], [null, null, `${other.address}/#/overlay`, false]);
  assert.ok(["unanswered", "none"].includes(refused.why), refused.why);
  assert.deepEqual(Object.keys(ours.keys()), [site.address]);
});
