// Party Quester in LeafPeek's whole reader, which starts it from its built file. For tests/browser/built-as-a-strangers.test.mjs and party-quester-in-a-page.test.mjs, one of the visits below for each. A canvas stands in for
// the game's window, so nothing of a screen is taken.
import { passed, viewMessage } from "/lib/overlay/less.js";
import { BrowserReader } from "/lib/reader/index.js";

const NAME = "party_quester", DUST = 4001024, COUPON = 4001001, PASS = 4001002;
const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const { visit, versions = ["1-0"], names = [], file = "worker.js", does } = await (await fetch("/visit.json")).json();
const plugin = (view, name = NAME) => view?.plugins.find((one) => one.name === name);
const text = (parts) => JSON.stringify(parts ?? []);

const picture = new Image();
picture.src = "/picture.png";
await picture.decode();
const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d", { colorSpace: "srgb" });

/** The game's window, shared until it is stopped. */
function share() {
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  const drawing = setInterval(draw, 100), track = canvas.captureStream().getVideoTracks()[0];
  let end;
  const ended = new Promise((settle) => (end = settle)), stop = () => { clearInterval(drawing); track.stop(); end("page"); };
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended, stop, source: () => ({ surface: "window", scale: 2 }) };
}

/** What a page has of a party of these players, as a site hands it over. */
const party = (...names) => ({ party: { ends_in: 3600, members: names.map((name, at) => ({ name, you: at === 0, counts: [{ item: DUST, count: 7 + at, age: 1, how: "read" }, { item: COUPON, count: 2, age: 5, how: "typed" }] })) }, note: "A made-up note" });

/** A reader with what the visits ask of it. */
class Seen {
  /** The frames of its plugins, by the plugin's name. */
  frames = [];

  constructor(version = versions[0], options = {}) {
    this.reader = new BrowserReader(`/reader/${version}/${file}`, options, (address) => {
      const made = this.worker = new Worker(address, { type: "module" });
      made.addEventListener("message", ({ data }) => {
        if (data.type === "start_plugin") this.frames.push({ id: data.id, name: data.handed.plugin?.given.name, at: performance.now() });
        if (data.type === "end_plugin") this.frames = this.frames.filter(({ id }) => id !== data.id);
      });
      return made;
    });
  }

  get view() { return this.reader.connection.current().view; }

  /** Settles once `found` gives something of the newest view. The test has a limit of time for all of it (tests/browser/page.mjs). */
  until(found) {
    void step(`waits for ${found}`);
    return new Promise((done) => {
      const look = () => {
        const what = found(this.view, this.reader.current());
        if (!what) return;
        stop.forEach((one) => one());
        done(what);
      };
      const stop = [this.reader.subscribe(look), this.reader.connection.subscribe(look)];
      look();
    });
  }

  /** Asks the worker about plugins from files by its messages, as the library's functions will. */
  asks(asks) {
    const ask = (this.asked = (this.asked ?? 0) + 1);
    void step(`asks for ${asks.does}`);
    return new Promise((settle) => {
      const hears = ({ data }) => { if (data.type === "plugins" && data.ask === ask) { this.worker.removeEventListener("message", hears); settle(data.answer); } };
      this.worker.addEventListener("message", hears);
      this.worker.postMessage({ type: "plugins", ask, asks });
    });
  }

  ready() { return this.until((_, { stage }) => stage === "ready"); }
  draws(name = NAME) { return this.until((view) => plugin(view, name)?.web_panel?.length > 0 && plugin(view, name)); }
  shows(what) { return this.until((view) => text(plugin(view)?.web_panel).includes(what) && plugin(view)); }
  /** Settles at the next look at a new picture that really read. A look also comes after a picture that failed. */
  reads() {
    const last = this.reader.current().look;
    return this.until((_, { look }) => look !== last && look.problem === null && look.again === false);
  }
  send(message) { return this.reader.connection.send({ plugin: NAME, ...message }); }
  turn(on) { return this.send({ type: "turn", on }); }
  /** The number that Party Quester tells of an item. */
  count(item, wanted) { return this.until((view) => plugin(view)?.data?.party_quest.counts.find((one) => one.item === item && one.count === wanted)); }
  /** As if the browser had ended its process: nobody is told. */
  kill() { document.querySelectorAll("iframe")[this.frames.findIndex(({ name }) => name === NAME)].remove(); this.frames = this.frames.filter(({ name }) => name !== NAME); }
}

/** What a player sees of it, and what a page gets. Without what must differ between a plugin and its copy. */
const seenOf = (one) => Object.fromEntries(["shapes", "panel", "web_panel", "overview", "data", "problem", "on"].map((part) => [part, one[part] ?? null]));

/** Whether it is on and draws, and its problem. */
const stateOf = (one) => [one.on, one.problem, one.web_panel?.length > 0];

/** A stranger's plugin with the name of LeafPeek's own. It counts its starts. */
const STAND_IN = (more, version = "1.0.0") => `/* leafpeek-plugin\nname: ${NAME}\ntitle: Mine\nversion: ${version}\nkit: 1\nreads: [${more}]\n*/
export default async ({ data, draw, files }) => { const starts = Number(await files.read("starts.txt") ?? 0) + 1; await files.write("starts.txt", String(starts)); draw(() => [{ type: "notice", text: "mine" }]); data(() => ({ starts })); };`;

const VISITS = {
  /** A player's file in the place of LeafPeek's own: looked at, loaded, gone back from, loaded again and replaced. */
  async stands_in() {
    const seen = new Seen(versions[0], { keep: "a-made-up-part" }), told = {}, { reader } = seen;
    void reader.read(share());
    await seen.draws();
    const bytes = (more) => new TextEncoder().encode(STAND_IN(more)).buffer, from = (wanted) => seen.until((view) => plugin(view)?.from === wanted && plugin(view));
    const loads = async (more, look) => seen.asks({ does: "load", file: bytes(more), checksum: look.checksum, agreed: look.new, copy: false });
    const starts = async (count) => (await seen.until((view) => plugin(view)?.data?.starts === count && plugin(view))).title;
    const { answer: look } = await seen.asks({ does: "look", file: bytes("") });
    told.look = [look.name, look.title, look.stands_in_for, look.new, look.before, look.copy];
    told.loaded = await loads("", look);
    told.title = await starts(1);
    const hands = (name) => new Promise((settle) => { if (!reader.hand(name, party(...names), settle)) settle("refused at once"); });
    told.handed = [await hands(NAME), await hands("nobody")];
    told.back = await seen.asks({ does: "go_back", name: NAME });
    await from("leafpeek");
    await seen.draws();
    told.handed.push(await hands(NAME));
    await loads("", look);
    await starts(2);
    told.unsaid = (await seen.asks({ does: "load", file: bytes("shop"), checksum: (await seen.asks({ does: "look", file: bytes("shop") })).answer.checksum, agreed: [], copy: false })).why;
    told.finished = await reader.finish();
    await tell("/told", told);
  },

  /** The next visit: it is there by itself, and goes with all that it had when it is removed. */
  async stood_in() {
    const seen = new Seen(versions[0], { keep: "a-made-up-part" }), told = {}, { reader } = seen;
    void reader.read(share());
    await seen.until((view) => plugin(view)?.data?.starts === 3);
    told.apart = (await seen.asks({ does: "list" })).answer.apart;
    await seen.asks({ does: "remove", name: NAME, data: true });
    await seen.until((view) => plugin(view)?.from === "leafpeek");
    told.left = (await seen.asks({ does: "list" })).answer.plugins;
    told.finished = await reader.finish();
    await tell("/told", told);
  },

  /** LeafPeek's own beside a copy with another name, which counts as a stranger's: after each thing that happens, both as they are in one and the same view. */
  async copy() {
    const seen = new Seen(), both = [], ones = [NAME, "copy_of_it"];
    const keep = async (what, fits) => both.push([what, await seen.until((view) => { const its = ones.map((name) => plugin(view, name)); return its.every((one) => one?.web_panel?.length > 0 && fits(one)) && its.map(seenOf); })]);
    const each = async (message) => { for (const one of ones) await seen.reader.connection.send({ plugin: one, ...message }); };
    const counted = (item, wanted) => ({ data }) => data?.party_quest.counts.some((one) => one.item === item && one.count === wanted);
    void seen.reader.read(share());
    await keep("the start", ({ data }) => data?.party_quest.asked !== undefined);
    await each({ type: "input", id: `typed ${DUST}`, text: "12" });
    await keep("a typed number", counted(DUST, 12));
    await each({ type: "input", id: `typed ${PASS}`, text: "many" });
    await keep("no number", ({ web_panel: page }) => text(page).includes("Type a whole number"));
    await each({ type: "click", id: `no ${COUPON}` });
    await keep("a click", counted(COUPON, 0));
    for (const one of ones) seen.reader.hand(one, party(...names));
    // Other players' names reach LeafPeek's own alone
    const withParty = await seen.until((view) => { const [its, copied] = ones.map((name) => plugin(view, name)); return names.slice(1).every((name) => text(its.web_panel).includes(name)) && [its, copied].map(seenOf); });
    for (const one of ones) seen.reader.hand(one, { party: null, note: "" });
    await keep("no party", ({ web_panel: page }) => !text(page).includes(names[1]));
    await tell("/told", { both, withParty, from: ones.map((name) => plugin(seen.view, name).from), frames: document.querySelectorAll("iframe").length });
  },

  /** All that reaches it in a page, one after the other. */
  async ways() {
    const seen = new Seen(versions[0], { keep: "a-made-up-part", checking: true }), told = {}, { reader } = seen;
    void reader.read(share());
    await seen.ready();
    const checked = await seen.until((view) => plugin(view));
    told.checking = [checked.on, checked.panel?.length ?? 0, seen.frames.length];
    reader.begin();
    reader.hand(NAME, party(...names)); // before it can have started
    const first = await seen.shows(names[1]);
    told.entry = [first.title, first.short_title, first.from, first.problem];
    told.order = seen.view.plugins.map(({ name }) => name);
    told.asked = first.data.party_quest.asked;

    await seen.send({ type: "input", id: `typed ${DUST}`, text: "12" });
    told.typed = await seen.count(DUST, 12);
    await seen.send({ type: "click", id: `no ${COUPON}` });
    told.clicked = await seen.count(COUPON, 0);

    // An overlay that is joined, of this version and of 0.4, and what comes back from it
    const overlay = (known) => JSON.parse(viewMessage(seen.view, known)).view.plugins.filter(({ name }) => name === NAME).map(({ on, title }) => [on, title]);
    told.overlay = [overlay(1), overlay(null)];
    const click = { type: "click", plugin: NAME, id: `no ${PASS}` };
    await reader.connection.send(passed(click));
    told.fromTheOverlay = await seen.count(PASS, 0);
    await reader.connection.send(passed({ type: "setting", owner: NAME, name: "started", value: false }));
    await seen.until((view) => plugin(view).on === false);
    await seen.turn(true);
    await seen.draws();
    told.turnedOnAgain = text(plugin(seen.view).web_panel).includes(names[1]);
    reader.hand(NAME, party(...names));
    await seen.shows(names[1]);

    // Its process ends: it comes back, and the party with it
    seen.kill();
    await seen.until((view) => plugin(view).started_again === 1);
    told.cameBack = (await seen.shows(names[1])).problem;

    await seen.turn(false);
    await seen.until((view) => plugin(view).on === false);
    told.lines = reader.lines();
    told.finished = await reader.finish();
    await tell("/told", told);
  },

  /** LeafPeek breaks off while the browser is given what came of `does`: a player's file loaded, replaced by a newer one, or removed with its data. Without it, only what the visits before left. */
  async breaks_over_a_file() {
    const seen = new Seen(versions[0], { keep: "a-made-up-part" }), told = {}, { reader } = seen;
    void reader.read(share());
    const running = async () => { const { from, data } = await seen.until((view) => { const its = plugin(view); return (its?.data?.starts || (its?.from === "leafpeek" && its.web_panel?.length > 0)) && its; }); return [from, data?.starts ?? null]; };
    told.found = await running();
    if (does) {
      const file = new TextEncoder().encode(STAND_IN("", does)).buffer, look = does === "remove" ? null : (await seen.asks({ does: "look", file })).answer;
      const channel = new BroadcastChannel("breaks"), heard = new Promise((settle) => channel.addEventListener("message", settle, { once: true }));
      channel.postMessage({ inside: "page_piece", at: 0, times: 1, how: "stack" });
      await heard;
      told.answer = await seen.asks(look ? { does: "load", file, checksum: look.checksum, agreed: look.new, copy: false } : { does: "remove", name: NAME, data: true });
      await seen.until((view, { restarted }) => restarted && plugin(view));
      told.faults = reader.lines().filter((line) => line.includes("LeafPeek broke")).length;
    }
    told.from = plugin(seen.view).from;
    told.kept = (await seen.asks({ does: "list" })).answer.plugins.map(({ version, there, aside, why }) => [version, there, aside, why]);
    told.finished = await reader.finish();
    await tell("/told", told);
  },

  /** The next visit, with what the one before kept. */
  async later() {
    const seen = new Seen(versions[0], { keep: "a-made-up-part" }), told = {};
    void seen.reader.read(share());
    await seen.draws("market_analyzer");
    const { on, problem } = plugin(seen.view);
    [told.on, told.problem, told.frames] = [on, problem, seen.frames.length];
    if (!on) await seen.turn(true);
    told.again = (await seen.draws()).problem;
    told.finished = await seen.reader.finish();
    await tell("/told", told);
  },

  /** LeafPeek breaks off at a picture. */
  async fault() {
    const seen = new Seen(), channel = new BroadcastChannel("breaks"), told = {};
    void seen.reader.read(share());
    await seen.draws();
    seen.reader.hand(NAME, party(...names));
    await seen.shows(names[1]);
    const heard = new Promise((settle) => channel.addEventListener("message", settle, { once: true }));
    channel.postMessage({ inside: "page_picture", at: 1, how: "panic" });
    await heard;
    await seen.until((_, { restarted }) => restarted);
    const after = await seen.shows(names[1]);
    [told.on, told.problem, told.frames] = [after.on, after.problem, document.querySelectorAll("iframe").length];
    await tell("/told", told);
  },

  /** The site gets a new version while the page is open: the files of the old one are gone. */
  async deployed() {
    const told = {}, old = new Seen(versions[0], { keep: "a-made-up-part" }), other = () => stateOf(plugin(old.view, "market_analyzer"));
    void old.reader.read(share());
    await old.draws();
    told.gone = await (await fetch("/new-version")).text();
    told.oldFrame = (await fetch(`/reader/${versions[0]}/plugin-frame.html`)).status;
    // It goes on, and answers
    await old.send({ type: "input", id: `typed ${DUST}`, text: "12" });
    told.goesOn = (await old.count(DUST, 12)).count;
    // Only a new start fails, and it is said why
    await old.turn(false);
    await old.until((view) => plugin(view).on === false);
    await old.turn(true);
    told.why = (await old.until((view) => plugin(view).problem && plugin(view))).problem;
    told.readsOn = await old.reads();
    told.others = other();
    told.finished = await old.reader.finish();
    await tell("/told", told);
  },

  /** Another plugin, which is busy for a while: much is handed over, and an answer about a file comes meanwhile. */
  async busy() {
    const seen = new Seen(), its = () => plugin(seen.view, "busy")?.data;
    void seen.reader.read(share());
    await seen.until(its);
    for (let number = 0; number < 30; number += 1) seen.reader.hand("busy", { number });
    const { got, ...told } = await seen.until(() => its().last === 29 && its().read !== null && its());
    await tell("/told", { ...told, all: got === 30 });
  },

  /** The web server gives out a page in the place of the plugin's file. */
  async foreign() {
    const seen = new Seen();
    void seen.reader.read(share());
    const { why } = await seen.until((_, state) => state.stage === "failed" && state);
    await tell("/told", { why });
  },

  /** The browser shows no frame, as where an extension or the page's own policy forbids it. */
  async blocked() {
    const seen = new Seen(), told = {}, itsFrame = () => seen.frames.find(({ name }) => name === NAME);
    void seen.reader.read(share());
    await seen.draws("market_analyzer");
    const first = await seen.until((view) => plugin(view).problem && plugin(view)), { at, id } = itsFrame(), since = () => (performance.now() - at) / 1000;
    told.first = [first.on, first.problem, JSON.parse(viewMessage(seen.view, 1)).view.plugins.find(({ name }) => name === NAME).problem]; // the last is what an overlay gets
    told.soon = since();
    const its = await seen.until((view) => plugin(view).problem !== first.problem && plugin(view));
    [told.on, told.why, told.seconds, told.sameRun] = [its.on, its.problem, since(), itsFrame() === undefined && id === 1];
    told.readsOn = await seen.reads();
    told.others = stateOf(plugin(seen.view, "market_analyzer")); // after the failure, and not only before it
    told.sharing = seen.reader.current().sharing;
    await tell("/told", told);
  },
};

try {
  await VISITS[visit]();
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
