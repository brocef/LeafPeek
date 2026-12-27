// This page and LeafPeek's overlay on the same computer, as a state without React. The connection itself is the library's (`@leafpeek/web/overlay`). Here stands when it is made: at the player's press, and by itself
// while this page reads the game. What the overlay draws goes to 127.0.0.1 alone, and never to the site.
import type { OverlayLink, OverlayOptions, OverlayState, Why } from "@leafpeek/web/overlay";
import type { Kept } from "./overlay-key.ts";
import type { Sharing } from "./sharing.ts";

export type Link = Pick<OverlayLink, "current" | "subscribe" | "connect" | "look" | "nothing" | "end">;

/** After these only a new code brings the two together. */
export const JOINS_ANEW: readonly Why[] = ["stranger", "not taken"];

/** Why nothing was done with a text that the player pasted. */
export type Refusal = "no address" | "another site";

/** An address as the overlay prints it: a site's, and the code. */
const PRINTED = /^(https?:\/\/[^/]+)\/#\/overlay\/([A-Za-z0-9_-]{43})$/;

export type OverlayNow = {
  /** Whether this browser and an overlay know each other; null until it was looked for, and where no game can be shared. */
  known: boolean | null;
  /** Whether the overlay has refused this browser's key since it last took it. It stays when the overlay is closed, which `link` then says in its place. */
  refused: boolean;
  /** The connection by the key; null without one. */
  link: OverlayState | null;
  /** The one by a code, which waits for the player's press. Until the overlay has taken it, `link` works on. */
  fresh: OverlayState | null;
};

type Given = {
  sharing: Pick<Sharing, "connection" | "current" | "subscribe" | "lastLook">;
  codes: { current(): string | null; put(code: string): void; drop(): void; subscribe(listener: () => void): () => void };
  key: { kept(): Kept | null; keep(kept: Kept): void; forget(): void; onChanged(listener: () => void): () => void };
  make: (options: OverlayOptions) => Link;
};

export class Overlay {
  readonly #given: Given;
  readonly #listeners = new Set<() => void>();
  #now: OverlayNow = { known: null, refused: false, link: null, fresh: null };
  #kept: Kept | null = null; // also when the browser refuses to keep it
  #link: Link | null = null;
  #fresh: Link | null = null;
  #refused = false;
  #look: object | null = null;
  #reading = false;

  constructor(given: Given) {
    this.#given = given;
  }

  /** The same object until something in it changes. */
  readonly current = (): OverlayNow => this.#now;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** Begins; gives back what ends it. Only in the browser: the server draws this page too. */
  watch(): () => void {
    const { sharing, codes, key } = this.#given;
    if (sharing.current().cannot) { // nothing could be drawn. The overlay's own code is not used up, so its address still works in another browser
      codes.drop();
      return codes.subscribe(codes.drop);
    }
    this.#byKey(key.kept());
    const stops = [codes.subscribe(() => this.#byCode()), sharing.subscribe(() => this.#hear()), key.onChanged(() => {
      const kept = key.kept();
      if (kept?.key !== this.#kept?.key) this.#byKey(kept); // another tab has joined, or the player has deleted what is kept
    })];
    this.#hear();
    this.#byCode();
    return () => {
      for (const stop of stops) stop();
      for (const link of [this.#link, this.#fresh]) link?.end();
      this.#link = this.#fresh = null;
    };
  }

  /** The player's press, in which the browser may ask them. By the key only while this page reads: the overlay goes to whoever connected last, and the tab that reads would not get it back. */
  connect(): void {
    if (this.#fresh) this.#fresh.connect();
    else if (this.#reading) this.#link?.connect();
  }

  /** Connects with the address that the overlay printed and the player pasted, in their press. Spaces and line breaks are left out, since a narrow window can break the line. Gives back why nothing was done, or null. */
  connectWith(pasted: string): Refusal | null {
    const [, site, code] = PRINTED.exec(pasted.replace(/\s/g, "")) ?? [];
    if (code === undefined) return "no address";
    if (site !== location.origin) return "another site";
    this.#given.codes.put(code); // `#byCode` hears of it at once
    this.connect();
    return null;
  }

  /** Puts the code away, used or not. What the key says stands there again. */
  dropCode(): void {
    this.#fresh?.end();
    this.#fresh = null;
    this.#given.codes.drop();
    this.#update();
  }

  /** The player wants no overlay any more: the key goes from this browser, and with it the connection, in the other tabs too. The overlay keeps its own, so the two have to be joined anew. */
  forget(): void {
    if (this.#fresh?.current().stage === "connecting") this.dropCode(); // or it would bring a new key
    this.#given.key.forget();
    this.#byKey(null);
  }

  #byKey(kept: Kept | null): void {
    const before = this.#link;
    this.#kept = kept;
    this.#refused = false;
    this.#link = kept && this.#follow(this.#given.make({ connection: this.#given.sharing.connection, by: "key", secret: kept.key, reached: !kept.asks }));
    before?.end();
    this.#update();
  }

  #byCode(): void {
    const code = this.#given.codes.current();
    if (code === null) return; // it was used, and what became of it still stands in `fresh` or `link`
    this.#fresh?.end();
    const made: Link = this.#follow(this.#given.make({ connection: this.#given.sharing.connection, by: "code", secret: code, reached: this.#kept?.asks === false, keep: (key) => {
      // The overlay knows only this key from now on, so this link takes the place of the one before.
      const before = this.#link;
      [this.#link, this.#fresh, this.#refused] = [made, null, false];
      this.#keep({ key, asks: !made.current().reached });
      before?.end();
      this.#given.codes.drop();
      this.#update();
    } }));
    this.#fresh = made;
    this.#update();
  }

  #follow(link: Link): Link {
    link.subscribe(() => {
      const { stage, why, reached } = link.current();
      if (link === this.#link && this.#kept && this.#kept.asks === reached) this.#keep({ key: this.#kept.key, asks: !reached });
      if (link === this.#link && stage === "joined") this.#refused = false;
      else if (link === this.#link && why !== null && JOINS_ANEW.includes(why)) this.#refused = true;
      this.#update();
    });
    return link;
  }

  #keep(kept: Kept): void {
    this.#kept = kept;
    this.#given.key.keep(kept);
  }

  /** Something in `sharing` has changed. Only a new look at the game is passed on: the overlay takes it as the sign that its drawings hold. */
  #hear(): void {
    const { sharing } = this.#given, reading = sharing.current().stage === "reading", look = sharing.lastLook();
    const [begins, isNew] = [reading && !this.#reading, look !== null && look !== this.#look];
    [this.#reading, this.#look] = [reading, look];
    // Another page had the overlay. The player has shared the game here since, so it comes back.
    if (begins && this.#link?.current().why === "replaced") this.#byKey(this.#kept);
    for (const link of [this.#link, this.#fresh]) {
      if (!reading) link?.nothing(); // it says so once
      else if (isNew) link?.look();
    }
  }

  #update(): void {
    const next: OverlayNow = { known: this.#kept !== null, refused: this.#refused, link: this.#link?.current() ?? null, fresh: this.#fresh?.current() ?? null };
    if (next.known === this.#now.known && next.refused === this.#now.refused && next.link === this.#now.link && next.fresh === this.#now.fresh) return;
    this.#now = next;
    for (const listener of [...this.#listeners]) listener();
  }
}
