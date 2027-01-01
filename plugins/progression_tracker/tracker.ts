// The course of a session: the clicks, what of a state changes it, and when it is saved. After rust/tracker/src/tracker.rs. What it draws is in panel.ts and card.ts.
import type { Event, LeafPeek, Reading, State } from "@leafpeek/plugin-kit";
import type { KeptSession } from "./kept.js";
import { type Ends, bagOf, ends } from "./looks.js";
import { Saving, isAboutSaving } from "./saving.js";
import { Session, type Used } from "./session.js";

/** Seconds, also until what was refused is tried again. */
const SAVE_EVERY = 10;
/** Seconds for which events from before the click on End may still arrive. */
const LATE = 2;
/** Seconds after End in which the inventory can be shown once more. */
const WAIT_FOR = 60;
/** Seconds after which the player is told that a click waits for the files. */
const PATIENCE = 2;
/** Seconds: of the pictures that came while a click waited no two are further apart. After a gap of 5 the kit's `Presence` takes it that nothing is known of the time between. */
const APART = 4;

export type Status = "ended" | "waits" | "running" | "paused";

/** The functions behind the buttons. Each is made once, since the same button stands on the panel and on the card. */
export type Press = Readonly<Record<"start" | "clear" | "pause" | "resume" | "end" | "finish" | "notNow", () => void>>;

/** A click on "Start session" or "Clear", with what was known then. */
interface Click {
  readonly does: "start" | "clear";
  /** The date, for the file. */
  readonly date: string;
  readonly now: number;
  readonly oldExp: Reading<number> | null;
  readonly pictures: boolean;
  /** How much of `#later` had come before it. */
  readonly after: number;
}

/** An event or a state that came while an ended session was put away. */
interface Later {
  readonly takeIn: () => void;
  /** Of a state: when its picture was taken. */
  readonly time?: number;
  /** Whether it is a state that shows the same as the one before it. */
  readonly repeats?: boolean;
}

/** The values that a session looks at, most of them through the kit's `Presence`: a change of one can be a sign of the player. Others change with every picture, such as the lines of messages, which fade. */
const LOOKED_AT = ["exp", "hp", "mp", "map", "descriptions"] as const;

/** All that a session looks at in this state, but for the times. null for one with the inventory: there the counting rule needs each picture, since it goes by what two of them in a row show, and when. */
function shownBy({ picture_time: picture, areas, values }: State): string | null {
  if (values.inventory?.visible) return null;
  return JSON.stringify([picture === null, Object.entries(areas).map(([name, { reason }]) => [name, reason === "not_needed"]), LOOKED_AT.map((name) => [values[name]?.value, values[name]?.visible])]);
}

export class Tracker {
  session: Session | null = null;
  /** Counts the sessions, so that one is told from the next. */
  sessionNumber = 0;
  ended = true;
  /** The time of the last state. */
  now = 0;
  /** What the player has to know of the files. */
  notice = "";
  /** When the panel began to ask for the inventory. */
  asksSince: number | null = null;
  /** Whether some of it had been shown by then. */
  asksAgain = false;

  readonly press: Press = {
    start: () => this.#leaves("start"),
    clear: () => this.#leaves("clear"),
    pause: () => { this.#clicked(); this.#pause(); },
    resume: () => { this.notice = ""; this.#goOn(); },
    end: () => this.#end(),
    finish: () => this.#finish(),
    notNow: () => { this.#clicked(); [this.asksSince, this.#notNow] = [null, true]; },
  };

  readonly #leafpeek: Used & Pick<LeafPeek, "clock" | "settings">;
  readonly #saving: Saving;
  /** The accepted EXP at the last drawing, if it was not up to date. */
  #oldExp: Reading<number> | null = null;
  /** Whether pictures of the game arrived at the last drawing. The events do not tell it to a plugin that started later than they came. */
  #pictures = true;
  #savedAt = 0;
  /** When an ended session is added to the list, or null. */
  #writeAt: number | null = null;
  /** Is kept once the ended session is put away or that was refused. null while nothing of it goes on. */
  #putting: Promise<void> | null = null;
  /** The events and states that came meanwhile, in their order. Which session they belong to is known only then. */
  #later: Later[] = [];
  /** What the last of them shows, if it is a state that may be left out. */
  #laterShows: string | null = null;
  /** The last click that waits for it. */
  #click: Click | null = null;
  /** When the copy of a session that is in the list is tried to be removed again. */
  #cleanAt = -Infinity;
  /** The click on End. */
  #endedAt = 0;
  /** The same as a date, for the file. */
  #endedDate = "";
  /** After End: the tabs to be shown once more, with their ends that were seen before. */
  #waitsFor: readonly (readonly [tab: string, before: Ends])[] = [];
  /** After End: whether what is shown of the inventory still counts. */
  #looksOn = false;
  /** Whether the player clicked "Not now" in this session. */
  #notNow = false;

  constructor(leafpeek: Used & Pick<LeafPeek, "clock" | "settings" | "files">) {
    this.#leafpeek = leafpeek;
    this.#saving = new Saving(leafpeek.files, (notice) => { if (notice !== "" || isAboutSaving(this.notice)) this.notice = notice; });
  }

  /** A session that was kept goes on, paused. */
  async open(): Promise<void> {
    const kept = await this.#saving.open();
    if (!kept) return;
    this.#beginWith(Session.ofKept(this.#leafpeek, kept));
    if (!kept.ended) return;
    // LeafPeek stopped after the click on End and before the session was in the list, or before its kept copy was gone
    [this.ended, this.#endedDate, this.#writeAt] = [true, kept.ended, 0];
    this.#leaves("clear");
    await this.#isOver();
  }

  #beginWith(session: Session): void {
    this.sessionNumber += 1;
    [this.session, this.ended] = [session, false];
  }

  /** The end of the plugin. Puts an ended session away, and keeps another for the next time, paused. One that is paused already was kept then, unless that was refused. */
  async close(): Promise<void> {
    this.#click = null; // its session had not begun
    await this.#isOver();
    this.#write();
    if (!this.ended && this.session?.runningSince != null) this.#pause();
    await this.#isOver();
    await this.#saving.done();
    if (!this.ended && this.#saving.owes) this.#keep(); // perhaps it can be written now
    if (this.ended) this.#clean();
    await this.#saving.done();
  }

  // Clicks

  #clicked(): void {
    this.session?.clicked(this.now);
  }

  /** "Start session" or "Clear": the ended session leaves the screen once it is put away. Until then it stays, so that it cannot be lost. */
  #leaves(does: Click["does"]): void {
    // The button was drawn before a click that waited has begun another session
    if (!this.ended) return;
    const click: Click = { does, date: this.#leafpeek.clock.date(), now: this.now, oldExp: this.#oldExp, pictures: this.#pictures, after: this.#later.length };
    this.#write();
    if (this.#putting) {
      this.#click = click;
      return;
    }
    this.#clean();
    this.#does(click);
  }

  #does({ does, date, now, oldExp, pictures }: Click): void {
    if (does === "clear") {
      this.session = null; // it stays in the list
      return;
    }
    [this.now, this.#oldExp, this.#pictures, this.#notNow] = [now, oldExp, pictures, false];
    this.#beginWith(new Session(this.#leafpeek, date));
    this.#goOn();
    // Written over the copy at once: if LeafPeek stopped before, the next start would find the copy alone
    if (this.#saving.copyIsLeft) this.#keep();
  }

  /** The session runs from now on. */
  #goOn(): void {
    this.session?.resume(this.now, this.#oldExp, this.#pictures);
    this.#ask();
  }

  #pause(): void {
    if (!this.session) return;
    this.session.pause(this.now);
    this.session.forget(false);
    this.#keep();
  }

  /** Not again in this session once the player said "Not now" and never showed a tab: they do not want to. */
  #ask(): void {
    this.asksAgain = this.session?.things.looked() ?? false;
    this.asksSince = this.#notNow && !this.asksAgain ? null : this.now;
  }

  #end(): void {
    const { session } = this;
    if (!session || this.ended) return;
    session.clicked(this.now);
    session.pause(this.now);
    // A tab that was not seen since comparing last began anew has nothing that a look at it could be compared with
    this.#waitsFor = session.things.bags.map((bag) => [bag.tab, ends(bag, -Infinity)] as const).filter(([, before]) => before.includes(true));
    for (const bag of session.things.bags) bag.ending = true;
    [this.ended, this.notice] = [true, ""];
    [this.#endedAt, this.#endedDate] = [this.now, this.#leafpeek.clock.date()];
    this.#looksOn = this.#waitsFor.length > 0;
    this.#writeAt = this.now + (this.#looksOn ? WAIT_FOR : LATE);
    this.#keep();
  }

  /** Ends the wait for the inventory after End. */
  #finish(): void {
    if (this.#waitsFor.length === 0) return;
    this.#waitsFor = [];
    this.#writeAt = Math.max(this.#endedAt + LATE, this.now);
  }

  /** The tabs whose ends were not all seen once more. A tab that then fitted the window can need scrolling now, and the other way round. null when it does not wait for any. */
  stillWaitsFor(): string[] | null {
    if (this.#waitsFor.length === 0) return null;
    const isDone = (tab: string, before: Ends): boolean => {
      const bag = this.session && bagOf(this.session.things.bags, tab);
      if (!bag) return false;
      const now = ends(bag, this.#endedAt), [whole, top, end] = now;
      return whole || (top && end) || before.every((was, at) => !was || now[at]);
    };
    return this.#waitsFor.filter(([tab, before]) => !isDone(tab, before)).map(([tab]) => tab);
  }

  // Saving

  /** Begins to put an ended session away, unless that goes on already. */
  #write(): void {
    const ended = this.#writeAt === null ? null : this.#keptNow();
    if (!ended) return;
    [this.#waitsFor, this.#looksOn, this.#writeAt] = [[], false, null];
    this.#putting = this.#saving.putAway(ended).then((isPutAway) => this.#wasPut(isPutAway));
  }

  /** The ended session is in the list, or that was refused. Then it stays, and a click that waited is forgotten. */
  #wasPut(isPutAway: boolean): void {
    const click = this.#click;
    [this.#putting, this.#click, this.#cleanAt] = [null, null, this.now + SAVE_EVERY];
    if (!isPutAway) this.#writeAt = this.now + SAVE_EVERY;
    else if (click) {
      this.#later.splice(0, click.after); // from before the click, so not of a new session
      this.#does(click);
    }
    // One of them can begin the next try, which the others then wait for
    while (!this.#putting) {
      const next = this.#later.shift();
      if (!next) return;
      try {
        next.takeIn();
      } catch (error) {
        this.#leafpeek.log(`what came while a session was saved could not be taken in: ${String(error)}`); // nobody else would tell of it here
      }
    }
  }

  /** Is kept once no ended session is being put away. */
  async #isOver(): Promise<void> {
    while (this.#putting) await this.#putting;
  }

  /** Tries once more to get the copy of a session out of the way that is in the list already. Not once another has ended: that one is written over it. */
  #clean(): void {
    if (!this.#saving.copyIsLeft || this.#writeAt !== null) return;
    this.#cleanAt = this.now + SAVE_EVERY;
    void this.#saving.clean();
  }

  #keptNow(): KeptSession | null {
    const kept = this.session?.asKept(this.now);
    return kept ? { ...kept, ...(this.ended && { ended: this.#endedDate }) } : null;
  }

  /** So that a crash does not lose the session. */
  #keep(): void {
    this.#savedAt = this.now;
    const kept = this.#keptNow();
    if (kept) this.#saving.keep(kept);
  }

  // What LeafPeek tells

  add(event: Event): void {
    if (this.#putting) {
      this.#later.push({ takeIn: () => this.add(event) });
      this.#laterShows = null;
      return;
    }
    const { session } = this;
    if (!session || (this.ended && this.#writeAt === null)) return;
    if (event.kind === "stint_started") {
      // Another character's inventory, or perhaps one that was changed meanwhile
      session.forget(true);
      this.#looksOn = false;
      this.#ask();
      this.#finish();
    }
    session.add(event);
  }

  /**
   * Keeps a state until it is known which session it belongs to. A file can take long, and several states come in a second. So of those in a row that show the same only the first and the last stay, and one every few seconds
   * between them: a session counts the same from these as from all of them.
   */
  #keepForLater(state: State): void {
    const later = this.#later, { values } = state, time = state.picture_time ?? state.time, shows = shownBy(state);
    const repeats = shows !== null && shows === this.#laterShows && later.length > (this.#click?.after ?? 0); // the one before a click belongs to another session
    if (repeats && later.at(-1)!.repeats && time - later.at(-2)!.time! < APART) later.pop();
    // The rest is not kept, above all an inventory that is closed by now, for it is most of a state
    const its: State = shows === null ? state : { ...state, values: Object.fromEntries(LOOKED_AT.flatMap((name) => (values[name] ? [[name, values[name]]] : []))) };
    later.push({ takeIn: () => this.takeIn(its), time, repeats });
    this.#laterShows = shows;
  }

  /** What of a state changes the session, before anything is drawn of it. */
  takeIn(state: State): void {
    const { time, picture_time: picture, values } = state, { exp } = values, { settings } = this.#leafpeek;
    this.now = time;
    const awayAfter = settings.pause_when_away ? Number(settings.away_after_minutes) * 60 : null;
    this.#pictures = picture !== null || Object.values(values).some(({ visible }) => visible); // an older LeafPeek sends no `picture_time`
    // `visible` says only that it was read, also when the reading was not accepted (docs/design.md, section 7.3). It is what is left without `picture_time`: when no picture arrives, where nothing is visible, or with an
    // older LeafPeek. No EXP at all is not an old one, since the first one accepted is no gain
    this.#oldExp = exp && !(picture === null ? exp.visible : exp.read_at >= picture) ? exp : null;
    if (this.#putting) {
      this.#keepForLater(state);
      return;
    }
    if (this.ended && time >= this.#cleanAt) this.#clean();
    const { session } = this;
    if (!session) return;
    if (this.#pictures) session.picture(picture ?? time);
    else session.noPicture(time);
    if (exp) session.expRead(exp);
    const isRunning = session.runningSince !== null;
    if (session.watch(state, awayAfter)) this.#keep(); // so that a crash loses nothing of what was just taken off
    if (session.waits() && this.asksSince !== null) this.asksSince = time; // the player shall have the whole time to see it once they are back
    session.things.see(state, isRunning || this.#looksOn);
    if (session.things.looks.shopOpen(time)) {
      this.#finish();
      this.#ask(); // shown once it is closed
    }
    if (this.stillWaitsFor()?.length === 0) this.#finish();
    if (((!this.ended && (isRunning || this.#saving.owes)) || this.#waitsFor.length > 0) && time - this.#savedAt >= SAVE_EVERY) this.#keep();
    if (this.#writeAt !== null && time >= this.#writeAt) this.#write();
  }

  /** The session for programs and web pages. */
  data(): unknown {
    return this.session && { ...this.session.asKept(this.now), status: this.status() };
  }

  /** Whether a click on "Start session" or "Clear" has waited for so long that the player has to know why nothing happens. */
  isSlow(): boolean {
    return this.#click !== null && this.now - this.#click.now > PATIENCE;
  }

  status(): Status {
    if (this.ended) return "ended";
    if (this.session?.runningSince == null) return "paused";
    return this.session.waits() ? "waits" : "running";
  }
}
