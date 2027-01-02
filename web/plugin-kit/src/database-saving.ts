// Hands over to LeafPeek what a plugin changed in its database. The rules, which keep every change or tell the plugin of it:
//
// - **What goes over is of one moment.** All changed parts are found and copied at once, and only then the first piece leaves. What changes meanwhile goes with the next hand-over.
// - **One at a time.** The next look comes once it is certain what became of the hand-over before.
// - **Only a clear yes is a yes.** After everything else LeafPeek is asked how the file stands. Until that is answered nothing is looked at and nothing handed over.
// - **Where somebody else changed the file,** it is not written over: the database is over.
import type { DatabasePlace, PieceCame, Stands } from "./database-place.js";
import { databaseError, isDatabaseError } from "./database-error.js";
import { PART, type Look, type Program } from "./database-program.js";
import type { DatabaseError } from "./own-database.js";

/** Milliseconds from a change, or from the last hand-over, to the next one, where the place says nothing else. */
const EVERY = 1000;
/** Milliseconds until it is tried again after one that was refused. A change that is made meanwhile, and `saved()`, do not wait for it. */
const AGAIN = 10_000;

/** What LeafPeek's side answers once the plugin ends and has handed over as much as LeafPeek takes in a while (shut-in/files.ts). */
const AT_THE_END = "at the end";
/** The words by which LeafPeek says that there is no room. */
const NO_ROOM = ["no room", "too many"];

export interface Saves {
  name: string;
  program: Program;
  /** The place, one thing at a time and in turn with the plugin's files. */
  place: Pick<DatabasePlace, "change" | "stands" | "after" | "every">;
  /** The version of the file that was opened, and null where there is none yet. */
  version: number | null;
  mayBecome: number;
  /** The number of the next hand-over of this run. */
  next(): number;
  log(line: string): void;
  /** LeafPeek has all that was changed by now. */
  allKept(): void;
  /** Nothing can be done with this database any more. */
  over(error: DatabaseError): void;
}

/** A hand-over of which it is not certain yet whether it was taken. */
interface Sent { number: number; rests: number | null; size: number; made: number; noRoom: boolean }

export class Saving {
  readonly #of: Saves;
  #version: number | null;
  #most: number;
  /** How many changes were made, and how many of them LeafPeek has. */
  #made = 0;
  #kept = 0;
  #sent: Sent | null = null;
  #isFull = false;
  /** Who waits until so many changes are kept. `tried`: since then a hand-over has begun, or the question how the file stands. Only what began after a call can fail for it. */
  #waits: { made: number; tried: boolean; kept: () => void; fails: (error: DatabaseError) => void }[] = [];
  #goes = false;
  #asks = false;
  #over = false;
  /** What the time was last set for. Only the newest counts. */
  #timer: { soon: boolean } | null = null;
  /** Whether the log says already that the last changes were not taken. */
  #told = false;
  /** Pages that there were for more when a change failed for want of room. Until there are more than these, there is still none for it. */
  #lacks: number | null = null;
  /** Why the last hand-over was not taken, where that is known and it was not for want of room. */
  #why = "LeafPeek could not take them";

  constructor(of: Saves) {
    this.#of = of;
    this.#version = of.version;
    this.#most = of.mayBecome;
  }

  get most(): number { return this.#most; }
  /** LeafPeek had no room for the last changes. Until it has, or the database is opened again, no other change is taken. */
  get isFull(): boolean { return this.#isFull; }
  get hasUnsaved(): boolean { return this.#made > this.#kept; }
  /** How many changes there were. */
  get made(): number { return this.#made; }
  /** For a log: why the last changes are lost. */
  get why(): string { return this.#isFull ? "there was no room for them" : this.#why; }

  /** Something was changed, and is committed. */
  changed(): void {
    this.#made += 1;
    if (!this.#goes && !this.#timer?.soon) this.#plan(this.#every(), true);
  }

  /** Is kept once LeafPeek has all that was changed so far. */
  saved(): Promise<void> {
    if (!this.hasUnsaved) return Promise.resolve();
    const waits = new Promise<void>((kept, fails) => this.#waits.push({ made: this.#made, tried: false, kept, fails }));
    void this.#go();
    return waits;
  }

  /** A change had no room, and nothing of it is there any more. Perhaps LeafPeek has some by now; if not, it tells the player. */
  async lacksRoom(): Promise<void> {
    this.#does(() => { this.#lacks = this.#pagesLeft(); });
    if (this.#asks) return;
    this.#asks = true;
    await null; // the plugin may delete something at once
    const wants = this.#over ? undefined : this.#stillWants();
    const stands = wants === undefined ? null : await this.#stands(wants);
    this.#asks = false;
    if (stands && !this.#over) this.#mayBecome(stands.mayBecome);
  }

  #pagesLeft(): number {
    const { size, freePages } = this.#of.program;
    return Math.floor((this.#most - size) / PART) + freePages;
  }

  /** Bytes that the file would need for the change that failed, or nothing once there is more room than then. */
  #stillWants(): number | undefined {
    if (this.#lacks === null) return undefined;
    this.#does(() => { if (this.#pagesLeft() > this.#lacks!) this.#lacks = null; });
    return this.#lacks === null ? undefined : this.#most + PART;
  }

  /** Ends all of it at once. Nothing more is handed over, not even the rest of a hand-over that has begun. */
  end(error: DatabaseError): void {
    if (this.#over) return;
    this.#over = true;
    for (const { fails } of this.#waits.splice(0)) fails(error);
  }

  #every(): number {
    return this.#of.place.every?.() ?? EVERY;
  }

  /** @param soon whether this is the usual time. A change does not wait for any other */
  #plan(milliseconds: number, soon: boolean): void {
    const mine = this.#timer = { soon };
    this.#of.place.after(() => { if (this.#timer === mine) void this.#go(); }, milliseconds);
  }

  async #go(): Promise<void> {
    if (this.#goes || this.#over) return;
    this.#goes = true;
    this.#timer = null;
    let well = await this.#once();
    while (!this.#over && this.#waits.length > 0) well = await this.#once();
    this.#goes = false;
    if (!this.#over && this.hasUnsaved) this.#plan(well ? this.#every() : AGAIN, well);
  }

  /** One hand-over, or the question what became of the last. False when LeafPeek did not take it. Whoever waited when it began is told of that. */
  async #once(): Promise<boolean> {
    for (const one of this.#waits) one.tried = true;
    if (this.#sent) {
      const became = await this.#findOut(this.#sent);
      if (became !== "not taken") return became === "taken";
    }
    if (this.#isFull && !(await this.#hasRoomNow())) return false;
    if (this.#over) return false;
    const made = this.#made;
    let look: Look | null;
    try {
      look = this.#of.program.look();
    } catch (error) {
      return this.#fails(error);
    }
    if (!look) return this.#has(made);
    const { size, parts, pieces } = look, wants = this.#stillWants();
    if (this.#over) return false;
    this.#why = "LeafPeek could not take them";
    const sent: Sent = this.#sent = { number: this.#of.next(), rests: this.#version, size, made, noRoom: false };
    for (let before = 0, piece = pieces.shift(); piece; before += piece.parts, piece = pieces.shift()) {
      const came = await this.#hands(sent, parts, before, piece.bytes, wants);
      if (this.#over) return false;
      if (pieces.length === 0 && came?.version !== undefined) return this.#taken(sent, came.version, came.mayBecome);
      if (!came || came.refused !== undefined) {
        sent.noRoom = NO_ROOM.includes(came?.refused ?? "");
        this.#why = came?.refused === AT_THE_END ? "the plugin ended just after it had handed over as much as LeafPeek takes in 10 seconds" : came?.refused ? `LeafPeek refused them ("${came.refused}")` : "LeafPeek gave no answer that could be read";
        break;
      }
    }
    const became = await this.#findOut(sent);
    return became === "not taken" ? this.#fails(null, sent.noRoom) : became === "taken";
  }

  /** null where no answer came, or one that says only that something failed. */
  async #hands({ number, rests: version, size }: Sent, parts: number, before: number, bytes: Uint8Array<ArrayBuffer>, wants?: number): Promise<PieceCame | null> {
    try {
      return await this.#of.place.change({ name: this.#of.name, number, version, size, parts, before, ...(wants !== undefined && { wants }), bytes });
    } catch {
      return null;
    }
  }

  async #stands(wants?: number): Promise<Stands | null> {
    try {
      return await this.#of.place.stands(this.#of.name, wants);
    } catch {
      return null;
    }
  }

  /** What became of a hand-over that did not end with a clear yes. */
  async #findOut(sent: Sent): Promise<"taken" | "not taken" | "unknown"> {
    const stands = await this.#stands(sent.noRoom ? sent.size : undefined);
    if (this.#over) return "unknown";
    if (!stands) { // the same question comes again before anything else
      this.#fails(null);
      return "unknown";
    }
    const { version, mayBecome, taken } = stands;
    if (taken?.number === sent.number && version === taken.version) return this.#taken(sent, version, mayBecome) ? "taken" : "unknown";
    if (taken?.number === sent.number || version !== sent.rests) {
      this.#somebodyElse();
      return "unknown";
    }
    this.#sent = null;
    if (!this.#does(() => this.#of.program.notTaken())) return "unknown";
    this.#mayBecome(mayBecome);
    if (sent.noRoom) this.#isFull = mayBecome < sent.size;
    return this.#over ? "unknown" : "not taken";
  }

  /** After one that had no room: whether the file as it is now would have some. */
  async #hasRoomNow(): Promise<boolean> {
    let size = 0;
    if (!this.#does(() => { size = this.#of.program.size; })) return false;
    const stands = await this.#stands(size);
    if (this.#over) return false;
    if (stands && stands.version !== this.#version) return this.#somebodyElse();
    if (!stands || stands.mayBecome < size) return this.#fails(null, true);
    this.#isFull = false;
    this.#mayBecome(stands.mayBecome);
    return true;
  }

  #taken(sent: Sent, version: number, mayBecome: number | undefined): boolean {
    this.#sent = null;
    this.#version = version;
    if (!this.#does(() => this.#of.program.taken())) return false;
    if (mayBecome !== undefined) this.#mayBecome(mayBecome);
    return this.#has(sent.made);
  }

  #mayBecome(most: number): void {
    this.#most = most;
    this.#does(() => this.#of.program.mayBecome(most));
  }

  /** LeafPeek has so many changes. */
  #has(made: number): boolean {
    this.#kept = made;
    this.#told = false;
    const told = this.#waits.filter((one) => one.made <= made);
    this.#waits = this.#waits.filter((one) => one.made > made);
    for (const { kept } of told) kept();
    if (!this.hasUnsaved) this.#of.allKept();
    return true;
  }

  #somebodyElse(): false {
    this.#ends(databaseError("over", `somebody else changed the file of ${this.#of.name}, so it is not written over${this.hasUnsaved ? ", and the last changes of this plugin are lost" : ""}. leafpeek.database.open opens it as it is now`));
    return false;
  }

  #ends(error: DatabaseError): void {
    this.#of.log(`leafpeek.database: ${error.message}`);
    this.end(error);
    this.#of.over(error);
  }

  /** LeafPeek does not have these changes. They stay in the database, and go with the next hand-over. */
  #fails(error: unknown, noRoom = false): false {
    if (isDatabaseError(error) && error.kind === "over") {
      this.#ends(error);
      return false;
    }
    const said = noRoom
      ? databaseError("full", `${NO_ROOM_LEFT(this.#of.name)}. It is asked again every 10 seconds`)
      : databaseError("not saved", `LeafPeek could not take the last changes of ${this.#of.name}. They stay in the open database, and go with the next ones${isDatabaseError(error) ? `. SQLite says: ${error.message}` : ""}`, error ?? undefined);
    if (!this.#told) this.#of.log(`leafpeek.database: ${said.message}`);
    this.#told = true;
    const told = this.#waits.filter(({ tried }) => tried);
    this.#waits = this.#waits.filter(({ tried }) => !tried);
    for (const { fails } of told) fails(said);
    return false;
  }

  /** Something of the program's that needs no memory. False when the program broke over it. */
  #does(call: () => void): boolean {
    try {
      call();
    } catch (error) {
      if (isDatabaseError(error) && error.kind === "over") this.#ends(error);
    }
    return !this.#over;
  }
}

/** Said for as long as a hand-over waits for room. */
export const NO_ROOM_LEFT = (name: string): string => `LeafPeek had no room for the last changes of ${name}, so they are not kept yet, and it takes no others until there is room`;
