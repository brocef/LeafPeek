// The page's end of the connection with LeafPeek's overlay on the same computer (docs/displays.md, "The overlay for a page in your browser").
//
// WHERE IT CONNECTS: 127.0.0.1 alone. Only the port can be chosen.
// WHAT IT SENDS BEFORE THE OVERLAY HAS PROVED ITSELF: its greeting, which holds random bytes and nothing else of the page. Another program at that port gets no more than this.
// WHAT IT SENDS AFTERWARDS: what the overlay draws of the view, when that has changed; else that it still holds, once for each new look at the game. Never a picture.
// WHAT IT NEVER DOES: put the code or the key into an error, a log or its state, or stay joined twice: a link that the player connected ends the page's others once it has joined.
import type { Connection } from "../connection/connection.js";
import { LARGEST, passed, viewMessage } from "./less.js";
import { isObject } from "./older.js";
import { onceGranted, permission } from "./permission.js";
import { isWritten, LINK, prove, proved, random, type Round, secretOf } from "./proof.js";

/** Where the overlay listens, unless it was started with another `--port`. */
export const PORT = 8773;
const AGAIN = 5000; // milliseconds between two tries that nobody pressed for
const WITHIN = 5000; // milliseconds that the other end has to join, once the browser asks nobody. The overlay gives a page as long

/** Why there is no connection.
 *
 * - `ask`: the browser has to ask the player first, so it takes a press.
 * - `blocked`: the player answered Block. Only the browser's settings change that.
 * - `unanswered`: the player closed the browser's question, or no overlay runs. The browser tells a page no difference, since it asks only once something answers at the port.
 * - `none`: the browser allows it, and no overlay runs, or it was started for another page.
 * - `stranger`: what answers cannot prove that it knows this page: another program, or an overlay whose code or key is another one.
 * - `not taken`: the overlay proved itself, and did not take this page: the code was used or too old, or the key could not be saved.
 * - `overlay too old`, `page too old`: their connections have different numbers.
 * - `replaced`: another page has the overlay now.
 * - `lost`: the connection was there and has ended, as when the overlay is closed. */
export type Why = "ask" | "blocked" | "unanswered" | "none" | "stranger" | "not taken" | "overlay too old" | "page too old" | "replaced" | "lost";

/** What to tell the player. */
export const SAYS: Readonly<Record<Why, string>> = {
  ask: "Your browser asks first whether this site may reach the overlay. Press Connect the overlay, then Allow.",
  blocked: "Your browser does not let this site reach the overlay. Open the site's settings beside the address, allow access to other apps and services on this device, and press Connect the overlay again.",
  unanswered: "The overlay was not reached. Check that it runs, press Connect the overlay again, and choose Allow if your browser asks.",
  none: "LeafPeek's overlay does not run on this computer, or it was started for another page.",
  stranger: "What answers on this computer does not know this page. Close the overlay and start it with --join. If that does not help, another program uses its port.",
  "not taken": "The overlay did not take this page. Close the overlay and start it with --join.",
  "overlay too old": "This overlay is too old for this page. Update the overlay on this computer.",
  "page too old": "This overlay is newer than the site. Load the page again.",
  replaced: "Another tab or browser has the overlay now.",
  lost: "The overlay was closed. This page looks for it again while it reads the game.",
};

export interface OverlayState {
  /** `apart`: there is no connection, and `why` says why, or is null before the first try. `ended`: by `end()`; make a new link after it. */
  stage: "apart" | "connecting" | "joined" | "ended";
  why: Why | null;
  /** The LeafPeek version of the overlay, while joined. */
  overlay: string | null;
  /** Whether the overlay gets no plugins from files, while joined: it is one of 0.4, which would show them as LeafPeek's own. Give it to `App` as `overlayTooOldForFiles`, which tells the player. */
  leavesOutFiles: boolean;
  /** Whether `permission()` gave "prompt" although the page was connected, as at `http://localhost`: this browser asks nobody here. Keep it beside the key after each change, true or false, and give it
   * as `reached` next time. False where the browser says "granted": if it says "prompt" there later, it would ask the player. */
  reached: boolean;
}

export type OverlayOptions = {
  /** The page's host: views come from it, and what the overlay sends goes to it. */
  connection: Connection;
  /** The one-time code (`takeCodes`) or the lasting key, as it was given to `keep`. */
  secret: string;
  /** What `current().reached` said last in this browser. If true, the link tries by itself although `permission()` gives "prompt". */
  reached?: boolean;
  /** Another port than the usual one, for tests. */
  port?: number;
  /** The page's address as the browser writes it in `Origin`. For tests: without it, it is this page's. */
  page?: string;
  /** Makes the WebSocket. For tests. */
  open?: (address: string) => WebSocket;
} & ({
  by: "code";
  /** Gets the lasting key once, when the page has joined. Keep it in this browser (`localStorage`) and nowhere else: whoever has it can take the page's place. */
  keep: (key: string) => void;
} | { by: "key" });

const links = new Set<OverlayLink>(); // this page's links that have tried to connect and have not ended
let presses = 0; // on all links of this page

function parsed(data: unknown): Record<string, unknown> {
  try {
    const found: unknown = typeof data === "string" ? JSON.parse(data) : null;
    return isObject(found) ? found : {};
  } catch {
    return {};
  }
}

export class OverlayLink {
  private readonly connection: Connection;
  private readonly page: string;
  private readonly port: number;
  private readonly make: (address: string) => WebSocket;
  private keep: ((key: string) => void) | null; // null once this page has the key
  private secret: Promise<CryptoKey>; // the text itself is not held
  private state: OverlayState;
  private readonly listeners = new Set<() => void>();
  private socket: WebSocket | null = null;
  private phase: "opening" | "greeted" | "proving" | "joined" = "opening"; // of `socket`
  private limit: ReturnType<typeof setTimeout> | undefined; // ends a joining that takes too long
  private unwatch: () => void = () => undefined; // stops waiting for the player's Allow
  private known: number | null = null; // the number of the overlay's description of what can be drawn, while joined; null for an overlay of 0.4, which says none
  private shown: string | null = null; // the view that the overlay holds, as it was sent
  private sharing = false; // whether a game is shared, by `look` and `nothing`
  private tried = -Infinity; // when the last try began
  private pressed = 0; // which press on all links of this page was the last on this one; 0 before the first

  /** Connects nowhere yet: `connect()` does so, and `look()` where the player need not be asked. Throws for a secret that has not the form of one, without repeating it. */
  constructor(options: OverlayOptions) {
    const { connection, secret, reached = false, port = PORT, page = location.origin, open = (address) => new WebSocket(address) } = options;
    if (!globalThis.crypto?.subtle) throw new Error("A page can speak with the overlay only at https, or on this computer.");
    if (!isWritten(secret)) throw new Error("This is no code and no key of the overlay's.");
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("The overlay's port is a whole number from 1 to 65535.");
    this.connection = connection;
    this.page = page;
    this.port = port;
    this.make = open;
    this.keep = options.by === "code" ? options.keep : null;
    this.secret = secretOf(secret);
    this.state = { stage: "apart", why: null, overlay: null, leavesOutFiles: false, reached };
  }

  /** The same object until something in it changes. */
  current(): OverlayState {
    return this.state;
  }

  /** Calls `listener` after each change of `current()`; gives back a function that stops it. */
  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  };

  /** Connects now. Call it in the player's press, since the browser may ask them. Does nothing while there is a connection.
   * A link of this page that was connected before works on meanwhile, and is ended once this one has joined: with a wrong code the player still has the other. */
  connect(): void {
    if (this.state.stage === "ended" || this.socket) return;
    this.pressed = presses += 1;
    this.set({ stage: "connecting", why: null });
    if (this.state.stage === "connecting" && !this.socket) this.open(); // else a listener has ended the link, or connected it, as it heard that
  }

  /** Call it once for each **new** look at the shared window, and for nothing else: the overlay takes it as the sign that the view holds. Sends the view when it is another one than last, else that it still
   * holds. Without a connection it tries for one, at most every 5 seconds and only with a key, where the browser need not ask, and not after another page has taken the overlay.
   * It never takes the overlay from another link of this page: only a press does. */
  look(): void {
    if (this.state.stage === "ended") return;
    this.sharing = true;
    if (this.state.stage === "joined") this.show();
    else void this.again();
  }

  /** No game is shared any more: the overlay takes its drawings away, and hears nothing until the next `look()`. The connection stays. */
  nothing(): void {
    this.sharing = false;
    if (this.shown !== null) this.say({ type: "nothing" });
    this.shown = null;
  }

  /** Ends the connection for good, as when the player says so. The drawings go at once. */
  end(): void {
    if (this.state.stage === "ended") return;
    links.delete(this);
    this.nothing();
    this.leave({ stage: "ended", why: null });
  }

  private async again(): Promise<void> {
    if (this.socket || this.keep || this.state.why === "replaced" || performance.now() - this.tried < AGAIN) return;
    if ([...links].some(({ state: { stage } }) => stage === "connecting" || stage === "joined")) return; // another link of this page has the overlay, or the player pressed for it
    this.tried = performance.now();
    const allowed = await permission();
    if (this.socket || !this.sharing) return; // meanwhile somebody pressed, or the share or this link has ended
    if (allowed === "granted" || (allowed === "prompt" && this.state.reached)) this.open();
    else if (allowed === "denied") this.set({ why: "blocked" });
    else if (this.state.why !== "unanswered") this.set({ why: "ask" });
  }

  private open(): void {
    links.add(this);
    this.tried = performance.now();
    this.phase = "opening";
    let socket: WebSocket;
    try {
      socket = this.make(`ws://127.0.0.1:${this.port}/`);
    } catch { // a browser that allows no such address from here
      this.set({ stage: "apart", why: "none" });
      return;
    }
    this.socket = socket;
    globalThis.addEventListener?.("pagehide", this.hidden);
    // One step after another, in the order in which the browser tells them, since a proof takes a moment. What a connection says that was given up is not heard.
    let steps = Promise.resolve();
    const then = (step: () => void | Promise<void>): void => {
      steps = steps.then(() => (this.socket === socket ? step() : undefined)).catch((error: unknown) => reportError(error)); // an error of the page's own, in `keep` or a listener
    };
    const round: Round = { address: this.page, port: this.port, n: random(), m: "" };
    // A program can take a connection and never answer the browser. The limit begins here where the browser asks nobody, else at the player's Allow: they may read its question as long as they like.
    this.unwatch = onceGranted(() => this.limited());
    socket.onopen = () => {
      then(() => this.greet(round));
      then(() => this.sees(socket));
    };
    socket.onmessage = ({ data }: MessageEvent<unknown>) => then(() => this.hear(socket, round, parsed(data)));
    socket.onclose = () => then(() => this.closed(socket));
  }

  private limited(): void {
    this.limit ??= setTimeout(() => this.leave({ why: this.phase === "proving" ? "not taken" : "stranger" }), WITHIN);
  }

  private greet({ n }: Round): void {
    this.phase = "greeted";
    this.limited();
    this.say({ type: "hello", link: LINK, by: this.keep ? "code" : "key", n });
  }

  /** What the browser says of the permission while it lets this page through, before anything of the other end is heard. */
  private async sees(socket: WebSocket): Promise<void> {
    const allowed = await permission();
    if (this.socket === socket) this.set({ reached: allowed === "prompt" });
  }

  private async hear(socket: WebSocket, round: Round, message: Record<string, unknown>): Promise<void> {
    if (this.phase === "joined") return this.obey(message);
    if (this.phase === "proving") return message.type === "joined" ? this.join(socket, round, message) : this.leave({ why: "stranger" });
    const { type, link, m, proof } = message, secret = await this.secret;
    if (type !== "hello" || !Number.isInteger(link) || !isWritten(m)) return this.leave({ why: "stranger" });
    round.m = m;
    const right = await proved(secret, round, proof), own = right ? await prove(secret, "page", round) : "";
    if (this.socket !== socket) return;
    if (!right) return this.leave({ why: "stranger" });
    this.phase = "proving";
    this.say({ type: "proof", proof: own }); // also to an overlay with another number, which then tells the player as well
    if (link !== LINK) this.leave({ why: (link as number) < LINK ? "overlay too old" : "page too old" });
  }

  private async join(socket: WebSocket, round: Round, { leafpeek: version, elements }: Record<string, unknown>): Promise<void> {
    clearTimeout(this.limit);
    const keep = this.keep;
    if (keep) { // the overlay has saved the key before it said that the page has joined, and the code is used up
      const key = await prove(await this.secret, "key", round);
      if (this.socket !== socket) return;
      this.secret = secretOf(key);
      this.keep = null;
      try {
        keep(key);
      } catch (error) {
        reportError(error); // this link has the key all the same
      }
    }
    for (const other of links) {
      if (other.pressed >= this.pressed) continue; // this one, or one for which the player pressed later
      try {
        other.end(); // before anything of this overlay reaches the host: an ending link takes the text size back
      } catch (error) {
        reportError(error); // a listener of that link
      }
    }
    if (this.socket !== socket) return; // `keep` or a listener can have ended it
    this.phase = "joined";
    this.known = Number.isInteger(elements) && (elements as number) >= 1 ? (elements as number) : null;
    if (!this.sharing) this.say({ type: "nothing" });
    this.set({ stage: "joined", why: null, overlay: typeof version === "string" ? version.slice(0, 100) : null, leavesOutFiles: this.known === null });
  }

  /** What the overlay says once both have proved themselves. What this page does not know is passed over. */
  private obey(message: Record<string, unknown>): void {
    if (message.type === "replaced") this.leave({ why: "replaced" });
    else if (message.type === "send") {
      const allowed = passed(message.message);
      if (allowed) this.tellHost(allowed);
    }
  }

  private async closed(socket: WebSocket): Promise<void> {
    if (this.phase !== "opening") return this.leave({ why: { greeted: "stranger", proving: "not taken", joined: "lost" }[this.phase] as Why });
    const allowed = await permission(); // Block, a closed question, a closed program: the browser gives the same code 1006 for all, and no reason
    if (this.socket === socket) this.leave({ why: allowed === "denied" ? "blocked" : allowed === "granted" || this.state.reached ? "none" : "unanswered" });
  }

  /** The page goes, or the browser puts it away. */
  private readonly hidden = (): void => this.leave({ why: "lost" });

  /** Gives the connection up. */
  private leave(change: Partial<OverlayState>): void {
    const { socket } = this, joined = this.phase === "joined" && socket !== null;
    this.unwatch();
    clearTimeout(this.limit);
    this.limit = undefined;
    globalThis.removeEventListener?.("pagehide", this.hidden);
    this.socket = null;
    this.shown = null;
    socket?.close();
    if (joined) this.tellHost({ type: "text_size", size: null }); // an overlay that is stopped by force cannot say that it goes
    this.set({ stage: "apart", overlay: null, leavesOutFiles: false, ...change });
  }

  private show(): void {
    const { view, state } = this.connection.current();
    if (state !== "connected" || this.socket!.bufferedAmount > LARGEST) return; // an overlay that takes nothing any more gets no more
    const message = viewMessage(view, this.known);
    if (message === null) return; // the overlay would pass over it and hold the one before, so nothing is said of that one either
    if (message === this.shown) this.say({ type: "same" });
    else this.socket!.send(message);
    this.shown = message;
  }

  private say(message: object): void {
    this.socket?.send(JSON.stringify(message));
  }

  /** The host's answer interests nobody here: it refuses what it does not take. */
  private tellHost(message: object): void {
    void (async () => this.connection.send(message))().catch((error: unknown) => reportError(error));
  }

  private set(change: Partial<OverlayState>): void {
    if (Object.entries(change).every(([name, value]) => this.state[name as keyof OverlayState] === value)) return;
    this.state = { ...this.state, ...change };
    for (const listener of [...this.listeners]) listener();
  }
}
