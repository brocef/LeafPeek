// The Progression Tracker in LeafPeek's whole reader, which starts it from its built file. For tests/browser/progression-tracker-in-a-page.test.mjs and built-as-a-strangers.test.mjs, one of the visits below for each. A canvas
// stands in for the game's window (seen.js), so nothing of a screen is taken.
import { copiesOf, wholeOf } from "/lib/reader/store.js";
import { asked, NAME, plugin, Seen as Reader, seenOf, share, show, tell, text } from "/seen.js";

const PART = "a-made-up-part", KEPT = { keep: PART }, FOLDER = `plugin-data/${NAME}/`, CURRENT = `${FOLDER}current.json`, OTHER = "reads_everything";

/** It in this view. One that has a problem would only be waited for in vain. */
function sound(view, name = NAME) {
  const its = plugin(view, name);
  if (its?.problem) throw new Error(`${name}: ${its.problem}`);
  return its;
}

class Seen extends Reader {
  click(id) { return this.send({ type: "click", id }); }
  /** Once its panel has this button. */
  button(id) { return this.until((view) => { const its = sound(view); return its?.on && text(its.panel).includes(`"id":${JSON.stringify(id)}`) && its; }); }
}

/** All that is kept of its files: their texts by name, without the folder. The reader may save between the list and a file, which is then gone or of another size: so the list is asked again. */
async function kept(part = PART) {
  const store = await copiesOf(part)[0].find();
  try {
    for (;;) {
      const { files } = await store.list(), found = {};
      for (const [path, size] of files) if (path.startsWith(FOLDER)) found[path.slice(FOLDER.length)] = await wholeOf(store, path, size);
      if (!Object.values(found).includes(null)) return Object.fromEntries(Object.entries(found).map(([name, its]) => [name, new TextDecoder().decode(its)]));
    }
  } finally {
    store.close();
  }
}
/** Settles once a save has such files, and gives them. */
async function saved({ reader }, fits, part = PART) {
  for (;;) {
    const { savedAt } = reader.current().keeping, files = await kept(part);
    if (fits(files)) return files;
    await new Promise((settle) => {
      const look = () => { if (reader.current().keeping.savedAt !== savedAt) { stop(); settle(); } }, stop = reader.subscribe(look);
      look();
    });
  }
}
/** Lays these files as version 0.4.0 did. */
async function lays(files, part = PART) {
  const [{ Pair }, old] = await Promise.all([import("/old/pair.js"), import("/old/store.js")]), store = await new Pair(old.copiesOf(part)).open(), all = new Map(files);
  await store.save(all, [], { format: 1, savedAt: Date.now() - 60_000, files: new Map([...all].map(([path, { length }]) => [path, length])) });
  store.close();
}
/** What a file is told by: its text, or of a large one its size and its checksum. */
async function toldBy(content) {
  if (content.length <= 100_000) return content;
  const sum = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(content));
  return [content.length, [...new Uint8Array(sum)].map((byte) => byte.toString(16).padStart(2, "0")).join("")];
}
const bytes = (of) => (typeof of === "number" ? new Uint8Array(of).fill(97).fill(10, of - 1) : new TextEncoder().encode(of));

const VISITS = {
  /** The folder of 0.4.0, with what else a player had set: the session goes on and is ended. */
  async from04() {
    await lays(await Promise.all(asked.files.map(async (path) => [path, new Uint8Array(await (await fetch(`/folder/${path}`)).arrayBuffer())])));
    const seen = new Seen(undefined, KEPT), told = {};
    void seen.reader.read(share());
    const { settings, overview } = await seen.button("Resume");
    told.found = { minutes: settings.away_after_minutes, overview: text(overview).includes('"id":"Resume"'), order: seen.view.plugins.map(({ name }) => name) };
    await seen.click("Resume");
    await seen.button("Pause");
    told.data = (await seen.until((view) => plugin(view).data?.status === "running" && plugin(view))).data;
    await seen.click("End");
    told.files = await saved(seen, (files) => !("current.json" in files));
    told.finished = await seen.reader.finish();
    await tell("/told", told);
  },

  /** What is there at the next visit. */
  async later() {
    const seen = new Seen(undefined, KEPT);
    void seen.reader.read(share());
    const { data, settings } = await seen.button(asked.button), files = await kept();
    await tell("/told", { data, minutes: settings.away_after_minutes, files, finished: await seen.reader.finish() });
  },

  /** Each of the cases in a reader of its own. */
  async cases() {
    await tell("/told", await Promise.all(asked.cases.map(async ({ before, after, says = "" }, number) => {
      const part = `case-${number}`;
      await lays(Object.entries(before).map(([name, content]) => [FOLDER + name, bytes(content)]), part);
      const seen = new Seen(undefined, { keep: part });
      void seen.reader.read(share());
      const { panel } = await seen.until((view) => { const its = sound(view); return text(its?.panel).includes('"id":"Start session"') && text(its.panel).includes(says) && its; });
      // The names tell whether it is done. What the files hold is the test's to say
      const names = Object.keys(after).sort().join(), files = await saved(seen, (files) => Object.keys(files).sort().join() === names, part);
      const finished = await seen.reader.finish(), last = await kept(part);
      return { shows: text(panel).includes("Resume"), finished, same: JSON.stringify(files) === JSON.stringify(last), files: Object.fromEntries(await Promise.all(Object.entries(last).map(async ([name, its]) => [name, await toldBy(its)]))) };
    })));
  },

  /** A session that runs as the page is closed, or as the plugin's worker is ended. */
  async runs() {
    const seen = new Seen(undefined, KEPT);
    await show("/before.png");
    void seen.reader.read(share());
    await seen.button("Start session");
    await seen.reads();
    await seen.click("Start session");
    await seen.button("Pause");
    await seen.reads();
    await show("/after.png");
    const { data } = await seen.until((view) => plugin(view).data?.mesos > 0 && plugin(view));
    const files = await saved(seen, (files) => files["current.json"] && JSON.parse(files["current.json"]).mesos === data.mesos);
    if (asked.ends === "page") return void (await tell("/kill", { mesos: data.mesos, kept: JSON.parse(files["current.json"]) }));
    seen.kill();
    await seen.until((view) => plugin(view).started_again === 1 && !plugin(view).problem); // until it is heard again it is said to have stopped
    const { data: again } = await seen.button("Resume");
    await tell("/told", { mesos: data.mesos, kept: JSON.parse(files["current.json"]), again, finished: await seen.reader.finish() });
  },

  /** LeafPeek's own program breaks while a session runs, and is made anew with its plugins. */
  async breaks() {
    const seen = new Seen(undefined, KEPT), channel = new BroadcastChannel("breaks");
    await show("/before.png");
    void seen.reader.read(share());
    await seen.button("Start session");
    await seen.reads();
    await seen.click("Start session");
    await seen.button("Pause");
    await seen.reads();
    await show("/after.png");
    const { mesos } = (await seen.until((view) => plugin(view).data?.mesos > 0 && plugin(view))).data;
    const files = await saved(seen, (files) => files["current.json"] && JSON.parse(files["current.json"]).mesos === mesos);
    channel.postMessage({ inside: "page_picture", at: 1, how: "panic" });
    await seen.until((_, { restarted }) => restarted);
    const { data: again } = await seen.button("Resume");
    await seen.click("Resume");
    await seen.button("Pause");
    await seen.click("End");
    const list = await saved(seen, (files) => !("current.json" in files));
    await tell("/told", { mesos, kept: JSON.parse(files["current.json"]), again, list, finished: await seen.reader.finish() });
  },

  /** A page that was open before an update: its version's files go, it is turned off and on again, and cannot be loaded. */
  async old_page() {
    const seen = new Seen(undefined, KEPT);
    await show("/before.png");
    void seen.reader.read(share());
    await seen.button("Start session");
    await seen.reads();
    await seen.click("Start session");
    await seen.button("Pause");
    await seen.reads();
    await show("/after.png");
    const { mesos } = (await seen.until((view) => plugin(view).data?.mesos > 0 && plugin(view))).data;
    await (await fetch("/new-version")).text();
    await seen.turn(false);
    await seen.until((view) => plugin(view).on === false);
    await seen.turn(true);
    const { problem } = await seen.until((view) => plugin(view).problem && plugin(view));
    const files = await saved(seen, (files) => files["current.json"] && JSON.parse(files["current.json"]).mesos === mesos);
    await tell("/told", { mesos, problem, kept: JSON.parse(files["current.json"]), finished: await seen.reader.finish() });
  },

  /** The same pictures, without and with another plugin that is turned on and off between them. */
  async beside() {
    const all = [];
    for (const turns of asked.turns) {
      const seen = new Seen(), rows = [], unread = new Set();
      await show(asked.pictures[0]);
      void seen.reader.read(share());
      await seen.ready();
      for (const one of [OTHER, "market_analyzer"]) { // this one has a player's shop read too
        await seen.reader.connection.send({ type: "turn", plugin: one, on: false });
        await seen.until((view) => plugin(view, one)?.on === false);
      }
      await seen.button("Start session");
      await seen.reads();
      await seen.click("Start session");
      await seen.button("Pause");
      let on = false;
      for (const [number, address] of asked.pictures.entries()) {
        if (turns.includes(number)) {
          on = !on;
          await seen.reader.connection.send({ type: "turn", plugin: OTHER, on });
          await seen.until((view) => plugin(view, OTHER).on === on);
        }
        await show(address);
        for (let looks = 0; looks < 3; looks += 1) await seen.reads();
        const { mesos, exp, exp_lost: lost, items } = plugin(seen.view).data;
        rows.push({ mesos, exp, lost, items });
        unread.add(seen.view.not_needed?.length ?? 0);
      }
      await seen.reader.finish();
      all.push({ rows, unread: [...unread].sort() });
    }
    await tell("/told", all);
  },

  /** A message that came while it was off is not counted. Without being turned off it is. */
  async was_off() {
    const mesos = [];
    for (const off of [false, true]) {
      const seen = new Seen();
      await show("/before.png");
      void seen.reader.read(share());
      await seen.button("Start session");
      await seen.reads();
      await seen.click("Start session");
      await seen.button("Pause");
      await seen.reads();
      if (off) {
        await seen.turn(false);
        await seen.until((view) => plugin(view).on === false);
      }
      await show("/after.png");
      for (let looks = 0; looks < 3; looks += 1) await seen.reads();
      if (off) {
        await seen.turn(true);
        await seen.button("Resume");
        await seen.click("Resume");
        await seen.button("Pause");
      }
      for (let looks = 0; looks < 3; looks += 1) await seen.reads();
      mesos.push(plugin(seen.view).data.mesos);
      await seen.reader.finish();
    }
    await tell("/told", mesos);
  },

  /** LeafPeek's own beside a copy with another name, which counts as a stranger's: after each thing that happens, both as they are in one and the same view. */
  async copy() {
    const seen = new Seen(), both = [], ones = [NAME, "copy_of_it"];
    // Each begins at a moment of its own. So of what is drawn the numbers are left out, which go by the clock, and what was gained is looked at in the data
    const seenOfIt = ({ data, ...one }) => { const { started, ended, seconds, ...gained } = data ?? {}; return { ...JSON.parse(JSON.stringify(seenOf({ ...one, data: null })).replace(/\d+/g, "0")), gained }; };
    let looks = 0;
    // One can be a picture behind the other. After many looks they are told as they are, so that the test shows what differs
    const keep = async (what, fits) => { looks = 0; both.push([what, await seen.until((view) => { const its = ones.map((name) => sound(view, name)); if (!its.every((one) => one?.on && fits(text(one.panel), one))) return null; const all = its.map(seenOfIt); return (JSON.stringify(all[0]) === JSON.stringify(all[1]) || (looks += 1) > 60) && all; })]); };
    const click = async (id) => { for (const one of ones) await seen.reader.connection.send({ type: "click", plugin: one, id }); };
    await show("/before.png");
    void seen.reader.read(share());
    await keep("the start", (panel) => panel.includes('"id":"Start session"'));
    await seen.reads();
    await click("Start session");
    await keep("a session", (panel) => panel.includes('"id":"Pause"'));
    await seen.reads();
    await show("/after.png");
    await keep("the gains", (_, { data }) => data?.mesos > 0);
    await click("Pause");
    await keep("a pause", (panel) => panel.includes('"id":"Resume"'));
    await click("End");
    await keep("the end", (panel) => panel.includes('"id":"Start session"') && !panel.includes('"id":"Resume"'));
    await tell("/told", { both, from: ones.map((name) => plugin(seen.view, name).from) });
  },
};

try {
  await VISITS[asked.visit]();
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
