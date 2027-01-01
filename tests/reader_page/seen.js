// What the visits of a page with LeafPeek's whole reader share, of which each looks at one of LeafPeek's own plugins: its name stands in visit.json, with what else the visit is asked for. For party-quester.js and debugger.js.
import { BrowserReader } from "/lib/reader/index.js";

export const asked = await (await fetch("/visit.json")).json();
export const NAME = asked.plugin ?? "party_quester";
export const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
export const plugin = (view, name = NAME) => view?.plugins.find((one) => one.name === name);
export const text = (parts) => JSON.stringify(parts ?? []);

/** What the game's window shows now: a picture, and what lies over it, as `[x, y, width, height]`. */
let shown;
export async function show(address, covers = []) {
  const picture = new Image();
  picture.src = address;
  await picture.decode();
  shown = { picture, covers };
}
await show("/picture.png");
const canvas = Object.assign(document.createElement("canvas"), { width: shown.picture.width, height: shown.picture.height }), pen = canvas.getContext("2d", { colorSpace: "srgb" });

/** The game's window, shared until it is stopped. */
export function share() {
  const draw = () => {
    pen.drawImage(shown.picture, 0, 0);
    pen.fillStyle = "#a85aa8";
    for (const cover of shown.covers) pen.fillRect(...cover);
  };
  draw();
  const drawing = setInterval(draw, 100), track = canvas.captureStream().getVideoTracks()[0];
  let end;
  const ended = new Promise((settle) => (end = settle)), stop = () => { clearInterval(drawing); track.stop(); end("page"); };
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended, stop, source: () => ({ surface: "window", scale: 2 }) };
}

/** A reader with what the visits ask of it. */
export class Seen {
  /** The frames of its plugins, by the plugin's name. */
  frames = [];

  constructor(version = asked.versions?.[0] ?? "1-0", options = {}) {
    this.reader = new BrowserReader(`/reader/${version}/${asked.file ?? "worker.js"}`, options, (address) => {
      const made = this.worker = new Worker(address, { type: "module" });
      made.addEventListener("message", ({ data }) => {
        if (data.type === "start_plugin") this.frames.push({ id: data.id, name: data.handed.plugin?.given.name, at: performance.now() });
        if (data.type === "end_plugin") this.frames = this.frames.filter(({ id }) => id !== data.id);
      });
      return made;
    });
  }

  get view() { return this.reader.connection.current().view; }

  /** Settles once `found` gives something of the newest view, and fails with what it throws. The test has a limit of time for all of it (tests/browser/page.mjs). */
  until(found) {
    void step(`waits for ${found}`);
    return new Promise((done, fails) => {
      const look = () => {
        let what, settle = done;
        try {
          what = found(this.view, this.reader.current());
        } catch (error) {
          [what, settle] = [error, fails];
        }
        if (!what) return;
        stop.forEach((one) => one());
        settle(what);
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
  /** As if the browser had ended its process: nobody is told. */
  kill() { document.querySelectorAll("iframe")[this.frames.findIndex(({ name }) => name === NAME)].remove(); this.frames = this.frames.filter(({ name }) => name !== NAME); }
}

/** What a player sees of it, and what a page gets. Without what must differ between a plugin and its copy. */
export const seenOf = (one) => Object.fromEntries(["shapes", "panel", "web_panel", "overview", "data", "problem", "on"].map((part) => [part, one[part] ?? null]));
