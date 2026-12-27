// The player's party on this page, as a state without React (docs/design.md, "Parties"): when the page asks the site, what it sends, and what it hands Party Quester to draw. Nothing of it is kept but in this
// page's memory, and before the player presses a button nothing that was read is sent.
import { ITEMS, noCount, PARTY, PLUGIN, readCode, readCounts, readName, type Count, type Party, type PartyAnswer } from "../../shared/party.ts";
import { SHORT } from "./party-words.ts";
import type { Sharing } from "./sharing.ts";

/** What the page has to say of the party, until the player presses a button. */
export type PartyNews = "over" | "silent" | "elsewhere" | "unshared" | "no answer" | "account" | "site" | "agree" | "failed" | "not left";
/** Why a press did nothing. */
export type PartyRefusal = "name" | "code" | "unknown" | "full";

export type PartyState = {
  party: { members: number; minutes: number; open: boolean; maker: boolean } | null;
  /** Whether the player was in a party when this page was loaded, of which the page knows nothing more until Start. */
  was: boolean;
  /** As far as this page knows it: it was made or joined here. */
  code: string | null;
  /** What stands in the field: the character's name, until the player writes another. */
  name: string;
  doing: "makes" | "joins" | "closes" | "leaves" | null;
  refused: PartyRefusal | null;
  news: PartyNews | null;
  /** Whether the game is read, so that a party can be made or joined. */
  reads: boolean;
  /** Whether Party Quester runs. */
  counts: boolean;
};

/** An answer of the site: its status and what it holds; undefined for none. */
export type Answer = { status: number; body: unknown } | undefined;
type Path = "" | "/make" | "/join" | "/leave" | "/close";
type Given = {
  sharing: Pick<Sharing, "subscribe" | "current" | "connection" | "lastLook" | "hand">;
  account: string;
  /** In how many seconds the party is over in which the player was when the site drew this page; null for none, or when the site could not say. */
  endsIn?: number | null;
  post?: (path: string, fields: Record<string, string>, signal: AbortSignal) => Promise<Answer>;
  /** Milliseconds since 1970. */
  now?: () => number;
};

const SECOND = 1000, MINUTE = 60 * SECOND;
/** Between two questions: in the quest's stages, and outside of them, where it is enough to stay in the party. */
const EVERY = 15 * SECOND, SELDOM = MINUTE;
/** After each failure in a row. */
const PATIENCE = [15 * SECOND, 30 * SECOND, MINUTE];
const LIMIT = 10 * SECOND; // for an answer
const NO_ANSWER = 45 * SECOND;
const NOTE = 5 * MINUTE; // for how long the news stands on the game, where nobody can press "OK"
const SILENT = PARTY.silent * MINUTE;
const LOOKS = 5 * SECOND; // between two looks at the clock, for what is said while no picture comes

async function postForm(path: string, fields: Record<string, string>, signal: AbortSignal): Promise<Answer> {
  try {
    const answer = await fetch(path, { method: "POST", body: new URLSearchParams(fields), signal });
    return { status: answer.status, body: answer.headers.get("content-type")?.includes("json") ? await answer.json() : null };
  } catch {
    return undefined;
  }
}

type Own = { counts: Count[]; seldom: boolean; runs: boolean; name: string };

/** What the view holds for this: Party Quester's numbers, whether it runs, whether the player is outside the stages that ask for items, and the character's name. */
export function ownIn(view: unknown): Own {
  const { plugins, values } = (view ?? {}) as { plugins?: unknown; values?: Record<string, { value?: unknown } | undefined> };
  const plugin = Array.isArray(plugins) ? plugins.find((one) => one?.name === PLUGIN) : undefined;
  const runs = plugin?.on === true, data = runs ? plugin.data?.party_quest : undefined;
  const counts = Array.isArray(data?.counts) ? readCounts(data.counts.map(({ item, count, age, how, at_least }: Count) => ({ item, count, age: age === null ? null : Math.min(age, PARTY.oldest), how, at_least }))) : undefined;
  const name = values?.character_name?.value;
  return { counts: counts ?? ITEMS.map(noCount), seldom: Array.isArray(data?.asked) && data.asked.length === 0, runs, name: typeof name === "string" ? name : "" };
}

export class PartySharing {
  readonly #given: Required<Omit<Given, "endsIn">>;
  #wasUntil: number;
  readonly #listeners = new Set<() => void>();
  #state: PartyState;
  #party: Party | null = null;
  #code: string | null = null;
  #answeredAt = 0; // when the party's newest answer came
  #sentAt = 0; // when the page last sent anything of the party. The site has heard nothing later
  #endsAt = 0;
  /** Whether the page knows if there is a party. A page that was just loaded does not, and asks once at Start. */
  #known = false;
  #next = 0; // when it asks again
  #failures = 0;
  #stopped = false; // it asks nothing more until a press
  #question: AbortController | null = null; // the one that is under way
  #doing: PartyState["doing"] = null;
  #quietly = false; // it leaves a party of which the player was never told, and perhaps there is none
  #leavesAfter = false; // the player stopped sharing while a party was being made or joined
  #refused: PartyRefusal | null = null;
  #news: PartyNews | null = null;
  #newsAt = 0;
  #written: string | null = null;
  #look: object | null = null;
  #reads = false;
  #own: Own = ownIn(null);
  #handed = "";

  constructor({ endsIn, ...given }: Given) {
    this.#given = { post: postForm, now: Date.now, ...given };
    this.#wasUntil = endsIn == null ? 0 : this.#given.now() + endsIn * SECOND;
    this.#state = this.#now();
  }

  readonly current = (): PartyState => this.#state;
  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** Begins to follow the game that is read; gives back what stops it. */
  watch(): () => void {
    const stop = this.#given.sharing.subscribe(() => this.#hear());
    const looks = setInterval(() => this.#update(), LOOKS);
    this.#hear();
    return () => {
      stop();
      clearInterval(looks);
      this.#question?.abort();
      this.#question = null;
    };
  }

  /** The player writes another name than the character's. */
  write(name: string): void {
    this.#written = name;
    this.#update();
  }

  make(): Promise<void> {
    return this.#enter("makes", "/make", {});
  }

  join(typed: string): Promise<void> {
    const code = readCode(typed);
    return this.#enter("joins", "/join", code === undefined ? undefined : { code });
  }

  /** Whoever made the party lets nobody else in. */
  async close(): Promise<void> {
    if (this.#doing || !this.#party) return;
    this.#take(await this.#press("closes", "/close", {}));
  }

  /** The player's press of "Leave", and what "Stop sharing" does too, also before Start: then the page does not know whether there is a party, and says nothing of it. At once nothing of the party is shown any
   * more. */
  async leave(): Promise<void> {
    if (this.#doing) return void (this.#leavesAfter = this.#doing !== "leaves");
    if (!this.#party && this.#known && this.#news !== "not left") return;
    const quietly = this.#quietly = !this.#isTold && this.#news !== "not left";
    this.#forget();
    this.#known = true;
    const answer = await this.#press("leaves", "/leave", {});
    this.#quietly = false;
    if (answer === "dropped") return;
    this.#doing = null;
    if (answer?.status !== 204) {
      if (quietly) this.#known = false; // the next press tries again
      else this.#say("not left");
    }
    this.#update();
  }

  /** "Try again", after the news that the site did not answer or has no room. */
  again(): void {
    if (this.#doing) return;
    if (this.#news === "not left") return void this.leave();
    this.#news = this.#refused = null;
    [this.#stopped, this.#failures, this.#next, this.#known] = [false, 0, 0, this.#known && this.#party === null];
    if (this.#reads && (this.#party || !this.#known)) void this.#ask();
    this.#update();
  }

  /** The player has read the news. */
  seen(): void {
    this.#news = this.#refused = null;
    this.#update();
  }

  // From here on nothing is called from outside.

  async #enter(doing: "makes" | "joins", path: Path, fields: Record<string, string> | undefined): Promise<void> {
    if (this.#doing || !this.#reads) return;
    this.#own = ownIn(this.#given.sharing.connection.current().view); // a number that was typed since the last look at the game goes along
    const name = readName(this.#name);
    this.#refused = fields === undefined ? "code" : name === undefined ? "name" : null;
    if (this.#refused) return this.#update();
    const answer = await this.#press(doing, path, { ...fields, name: name!, counts: JSON.stringify(this.#own.counts) });
    this.#take(answer, fields!.code);
  }

  /** What a press asks for. A question that is under way is given up for it. */
  #press(doing: NonNullable<PartyState["doing"]>, path: Path, fields: Record<string, string>): Promise<Answer | "dropped"> {
    [this.#doing, this.#refused, this.#news, this.#stopped, this.#failures] = [doing, null, null, false, 0];
    this.#update();
    return this.#send(path, fields);
  }

  /** Sends this, and gives the answer, or that nobody waits for it any more. */
  async #send(path: Path, fields: Record<string, string>): Promise<Answer | "dropped"> {
    this.#question?.abort();
    const ours = this.#question = new AbortController();
    const late = setTimeout(() => ours.abort(), LIMIT);
    const answer = await this.#given.post(`/party${path}`, { account: this.#given.account, ...fields }, ours.signal);
    clearTimeout(late);
    this.#sentAt = this.#given.now();
    if (this.#question !== ours) return "dropped";
    this.#question = null;
    return answer;
  }

  /** Brings the own numbers and gets the party's. A page that does not know of a party yet sends no number: the player has pressed nothing here. */
  async #ask(): Promise<void> {
    this.#next = this.#given.now() + this.#every;
    this.#take(await this.#send("", this.#party ? { counts: JSON.stringify(this.#own.counts) } : {}));
  }

  /** @param code with which this page has just joined */
  #take(answer: Answer | "dropped", code?: string): void {
    if (answer === "dropped") return;
    const doing = this.#doing, told = doing !== null || this.#isTold;
    this.#doing = null;
    const { status, body } = answer ?? { status: 0, body: null };
    if (status === 200) this.#answered(body as PartyAnswer, code, doing !== null);
    else if (status === 429 && (body as { limit?: unknown } | null)?.limit === "account") this.#stop("account"); // which only somebody reads who has used it
    else if (status === 429) this.#stop(told ? "site" : null); // whoever was in no party and pressed nothing need not know
    else if (status === 403) this.#stop(told ? "agree" : null);
    else if (status === 401 || status === 409) this.#stop(null); // the news say so, and the page leaves (follow-news.ts)
    else if (status === 422 && doing) this.#refused = "name";
    else {
      this.#next = this.#given.now() + PATIENCE[Math.min(this.#failures, PATIENCE.length - 1)]!;
      this.#failures += 1;
      if (doing) {
        this.#say("failed");
        this.#known = this.#party !== null; // it can have been done all the same, and then the next question finds it
      }
    }
    this.#update();
    if (!this.#leavesAfter) return;
    this.#leavesAfter = false;
    void this.leave();
  }

  #answered(answer: PartyAnswer, code: string | undefined, pressed: boolean): void {
    const now = this.#given.now(), before = this.#party;
    [this.#failures, this.#known] = [0, true];
    this.#next = Math.max(this.#next, now + (pressed ? this.#every : 0));
    if (answer.party) {
      if (this.#news === "failed") this.#news = null; // it was done all the same
      this.#code = ("code" in answer ? answer.code : code) ?? this.#code;
      [this.#party, this.#answeredAt, this.#endsAt] = [answer.party, now, now + answer.party.ends_in * SECOND];
    } else if ("refused" in answer && answer.refused) this.#refused = answer.refused; // and whoever was in a party still is
    else if (before) {
      const news = now >= this.#endsAt - 2 * SECOND ? "over" : now - this.#answeredAt >= PARTY.silent * MINUTE ? "silent" : "elsewhere";
      this.#forget();
      this.#say(news);
    }
  }

  /** Nothing is asked any more until a press. */
  #stop(news: PartyNews | null): void {
    this.#stopped = true;
    if (news) this.#say(news);
  }

  #say(news: PartyNews): void {
    [this.#news, this.#newsAt] = [news, this.#given.now()];
  }

  #forget(): void {
    [this.#party, this.#code, this.#wasUntil] = [null, null, 0];
  }

  /** Whether the player was told of a party on this page. */
  get #isTold(): boolean {
    return this.#party !== null || this.#was;
  }

  get #was(): boolean {
    return !this.#party && !this.#known && this.#given.now() < this.#wasUntil;
  }

  get #every(): number {
    return this.#own.seldom ? SELDOM : EVERY;
  }

  get #name(): string {
    return this.#written ?? this.#own.name;
  }

  /** Something of the sharing has changed: at the latest a second after the last look at the game. Those looks are the page's clock for asking, since a browser slows its timers behind the game. */
  #hear(): void {
    const { sharing } = this.#given, { stage, handsOver, tookOver } = sharing.current();
    const reads = stage === "reading", look = sharing.lastLook(), looked = reads && look !== null && look !== this.#look;
    if (handsOver || tookOver) { // LeafPeek goes on in another tab, and the party with it
      if (this.#party || this.#known) this.#question?.abort();
      [this.#known, this.#stopped, this.#failures, this.#next, this.#news] = [false, false, 0, 0, null];
      this.#question = null;
      this.#doing = null;
      this.#forget();
    }
    if (looked) this.#look = look;
    if (reads && !this.#reads) this.#next = Math.min(this.#next, this.#given.now()); // Start, or shared again
    this.#reads = reads;
    if (looked || !reads) this.#own = ownIn(sharing.connection.current().view);
    if (looked && this.#answeredAt > 0 && this.#party && this.#failures === 0) this.#next = Math.min(this.#next, this.#answeredAt + this.#every); // into a stage: no minute's wait
    const now = this.#given.now();
    if (looked && !this.#question && !this.#stopped && (this.#party || !this.#known) && now >= this.#next && !(this.#party && now >= this.#endsAt)) void this.#ask();
    this.#update();
  }

  /** What is told now. What the player has to know at once goes before what was said. */
  #tells(): PartyNews | null {
    if (this.#news) return this.#news;
    if (!this.#party) return null;
    if (!this.#reads) return "unshared";
    return this.#failures > 0 && this.#given.now() - this.#answeredAt >= NO_ANSWER ? "no answer" : null;
  }

  /** The party as old as it is now. */
  #aged(): Party | null {
    if (!this.#party) return null;
    const old = Math.floor((this.#given.now() - this.#answeredAt) / SECOND);
    return {
      ...this.#party, ends_in: Math.max(0, Math.floor((this.#endsAt - this.#given.now()) / SECOND)),
      members: this.#party.members.map((member) => ({ ...member, counts: member.counts.map((one) => (one.age === null ? one : { ...one, age: Math.min(PARTY.oldest, one.age + old) })) })),
    };
  }

  /** Hands Party Quester the party when there is something new, or when it has just been started and so has nothing. It lets the numbers grow old by itself. */
  #hand(): void {
    const news = this.#tells(), note = news && !(this.#news && this.#given.now() - this.#newsAt >= NOTE) ? SHORT[news] : null;
    if (!this.#own.runs) return void (this.#handed = "");
    const what = JSON.stringify([this.#party && this.#answeredAt, note]);
    if (what === this.#handed || (this.#handed === "" && !this.#party && note === null)) return;
    const party = this.#aged();
    if (this.#given.sharing.hand(PLUGIN, { party: party && { members: party.members, ends_in: party.ends_in }, note })) this.#handed = what;
  }

  #now(): PartyState {
    const party = this.#party;
    return {
      party: party && { members: party.members.length, open: party.open, maker: party.maker, minutes: Math.max(1, Math.ceil((this.#endsAt - this.#given.now()) / MINUTE)) },
      was: this.#was, code: this.#code, name: this.#name, doing: this.#quietly ? null : this.#doing, refused: this.#refused, news: this.#tells(), reads: this.#reads, counts: this.#own.runs,
    };
  }

  #update(): void {
    if (this.#party && this.#given.now() >= this.#endsAt) {
      this.#forget();
      this.#say("over");
    }
    const silence = this.#given.now() - Math.max(this.#sentAt, this.#answeredAt);
    if (this.#party && !this.#question && (this.#stopped || !this.#reads) && silence >= SILENT) { // the site has heard nothing for so long, and has taken the player out
      this.#forget();
      this.#known = false; // of a party that was joined elsewhere meanwhile the page hears at the next Start
      this.#say("silent");
    }
    if (this.#news === "not left" && this.#given.now() - this.#newsAt >= SILENT) this.#news = null; // out by now, whatever became of the press
    this.#hand();
    const state = this.#now();
    if (JSON.stringify(state) === JSON.stringify(this.#state)) return;
    this.#state = state;
    for (const listener of [...this.#listeners]) listener();
  }
}
